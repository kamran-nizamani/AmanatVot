"""PostgreSQL (Neon) database manager for AmanatVote.

* One logical schema per service (identity_schema, credential_schema, ballot_schema,
  tally_schema, audit_schema), created from ``database/schema.sql``.
* Each service connects with its own restricted role. Two modes:
    - per-schema DSNs: ``DATABASE_URL_IDENTITY`` / ``_CREDENTIAL`` / ``_BALLOT`` /
      ``_TALLY`` / ``_AUDIT`` (login roles that only hold that schema's grants), or
    - a single owner DSN (``DATABASE_URL``) where every transaction runs
      ``SET LOCAL ROLE <schema>_role`` so the GRANTs in schema.sql still apply.
* Pooling is done by SQLAlchemy's QueuePool (pre-ping, for Neon idle disconnects).
"""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, Optional

import psycopg
from psycopg.rows import dict_row
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

IntegrityError = psycopg.IntegrityError
UniqueViolation = psycopg.errors.UniqueViolation

SCHEMA_SQL = Path(__file__).resolve().parents[2] / "database" / "schema.sql"
SCHEMA_NAMES = ("identity", "credential", "ballot", "tally", "audit")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def utc_bucket_iso(bucket_seconds: int = 300) -> str:
    """Coarsens timestamp to a privacy-preserving time bucket (default 5-minute granularity)."""
    epoch = int(datetime.now(timezone.utc).timestamp())
    floored = epoch - (epoch % bucket_seconds)
    return datetime.fromtimestamp(floored, tz=timezone.utc).isoformat()


def sqlalchemy_url(dsn: str) -> str:
    """Normalise postgres:// / postgresql:// URLs to the SQLAlchemy psycopg3 dialect."""
    return re.sub(r"^postgres(ql)?(\+\w+)?://", "postgresql+psycopg://", dsn)


def _qmark_to_format(sql: str) -> str:
    return sql.replace("%", "%%").replace("?", "%s")


class _Conn:
    """Thin wrapper so services can keep writing ``conn.execute("... ? ...", params)``."""

    def __init__(self, raw: psycopg.Connection) -> None:
        self._raw = raw

    def execute(self, sql: str, params: tuple = ()):
        return self._raw.execute(_qmark_to_format(sql), params)

    def advisory_lock(self, key: str) -> None:
        """Transaction-scoped lock; serialises writers that share ``key`` (e.g. an election id)."""
        self._raw.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (key,))


class PgDBManager:
    def __init__(self, dsn: Optional[str] = None) -> None:
        self.default_dsn = dsn or os.environ.get("DATABASE_URL") or os.environ.get("AMANATVOTE_DATABASE_URL")
        self._engines: Dict[str, Engine] = {}
        if not self.default_dsn and not any(os.environ.get(f"DATABASE_URL_{s.upper()}") for s in SCHEMA_NAMES):
            raise RuntimeError("DATABASE_URL (Neon/PostgreSQL connection string) is not set")

    def _dsn_for(self, schema: str) -> tuple[str, bool]:
        """Returns (dsn, uses_dedicated_login_role)."""
        specific = os.environ.get(f"DATABASE_URL_{schema.upper()}")
        if specific:
            return specific, True
        if not self.default_dsn:
            raise RuntimeError(f"No DSN configured for schema {schema}")
        return self.default_dsn, False

    def _engine(self, dsn: str) -> Engine:
        eng = self._engines.get(dsn)
        if eng is None:
            eng = create_engine(sqlalchemy_url(dsn), pool_size=5, max_overflow=10, pool_pre_ping=True)
            self._engines[dsn] = eng
        return eng

    @contextmanager
    def connect(self, schema: str, immediate: bool = False) -> Iterator[_Conn]:
        """One transaction against ``<schema>_schema``. ``immediate`` is accepted for
        API compatibility; use ``conn.advisory_lock`` where writers must be serialised."""
        if schema not in SCHEMA_NAMES:
            raise ValueError(f"Unknown schema: {schema}")
        dsn, dedicated = self._dsn_for(schema)
        raw = self._engine(dsn).raw_connection()
        dbapi: psycopg.Connection = raw.driver_connection  # type: ignore[assignment]
        dbapi.row_factory = dict_row
        try:
            if not dedicated:
                dbapi.execute(f"SET LOCAL ROLE {schema}_role")
            dbapi.execute(f"SET LOCAL search_path TO {schema}_schema")
            yield _Conn(dbapi)
            dbapi.commit()
        except BaseException:
            dbapi.rollback()
            raise
        finally:
            raw.close()

    def dispose(self) -> None:
        for eng in self._engines.values():
            eng.dispose()
        self._engines.clear()


def apply_schema(dsn: str, drop_first: bool = False) -> None:
    """Apply database/schema.sql (what the Alembic migration also runs)."""
    with psycopg.connect(dsn, autocommit=True) as conn:
        if drop_first:
            for s in SCHEMA_NAMES:
                conn.execute(f"DROP SCHEMA IF EXISTS {s}_schema CASCADE")
        conn.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
