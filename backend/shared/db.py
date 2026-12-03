"""Isolated 5-Schema Database Manager for AmanatVote."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

DEFAULT_DB_DIR = Path(os.environ.get("AMANATVOTE_DB_DIR", "/tmp/amanatvote_db"))


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def utc_bucket_iso(bucket_seconds: int = 300) -> str:
    """Coarsens timestamp to a privacy-preserving time bucket (default 5-minute granularity)."""
    now = datetime.now(timezone.utc)
    epoch = int(now.timestamp())
    floored = epoch - (epoch % bucket_seconds)
    return datetime.fromtimestamp(floored, tz=timezone.utc).isoformat()


SCHEMAS = {
    "identity": """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('voter', 'admin', 'auditor', 'researcher')),
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS voters (
            id TEXT PRIMARY KEY,
            user_id TEXT UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            student_or_voter_code TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            enrollment_status TEXT NOT NULL DEFAULT 'pending',
            biometric_verified_at TEXT,
            fallback_approved INTEGER NOT NULL DEFAULT 0,
            fallback_reason TEXT,
            failed_attempts INTEGER NOT NULL DEFAULT 0,
            locked_until TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS face_templates (
            id TEXT PRIMARY KEY,
            voter_id TEXT UNIQUE NOT NULL REFERENCES voters(id) ON DELETE CASCADE,
            encrypted_embedding TEXT NOT NULL,
            nonce_b64 TEXT NOT NULL,
            embedding_backend TEXT NOT NULL,
            quality_score REAL NOT NULL,
            pad_score REAL NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS verification_logs (
            id TEXT PRIMARY KEY,
            voter_id TEXT NOT NULL REFERENCES voters(id) ON DELETE CASCADE,
            method TEXT NOT NULL,
            similarity_score REAL,
            quality_score REAL,
            pad_score REAL,
            pad_passed INTEGER NOT NULL,
            decision TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
    """,
    "tally": """
        CREATE TABLE IF NOT EXISTS elections (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'draft',
            batch_size INTEGER NOT NULL DEFAULT 5,
            batch_window_sec INTEGER NOT NULL DEFAULT 30,
            blind_public_key_pem TEXT NOT NULL,
            blind_private_key_pem TEXT NOT NULL,
            tally_public_key_pem TEXT NOT NULL,
            tally_private_key_pem TEXT NOT NULL,
            created_at TEXT NOT NULL,
            opened_at TEXT,
            closed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS candidates (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL REFERENCES elections(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            manifesto TEXT NOT NULL DEFAULT '',
            ballot_order INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS election_results (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL REFERENCES elections(id) ON DELETE CASCADE,
            candidate_id TEXT NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
            vote_count INTEGER NOT NULL DEFAULT 0,
            tallied_at TEXT NOT NULL,
            UNIQUE (election_id, candidate_id)
        );
    """,
    "credential": """
        CREATE TABLE IF NOT EXISTS election_eligibility (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL,
            voter_id TEXT NOT NULL,
            is_eligible INTEGER NOT NULL DEFAULT 1,
            granted_by TEXT,
            created_at TEXT NOT NULL,
            UNIQUE (election_id, voter_id)
        );
        CREATE TABLE IF NOT EXISTS credential_issuance (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL,
            voter_id TEXT NOT NULL,
            blinded_request_hash TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'issued',
            issued_at_bucket TEXT NOT NULL,
            UNIQUE (election_id, voter_id)
        );
        CREATE TABLE IF NOT EXISTS credential_audit (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            blinded_request_hash TEXT,
            outcome TEXT NOT NULL,
            created_at_bucket TEXT NOT NULL
        );
    """,
    "ballot": """
        CREATE TABLE IF NOT EXISTS ballot_batches (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL,
            batch_sequence INTEGER NOT NULL,
            ballot_count INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'pending',
            window_start_bucket TEXT NOT NULL,
            flushed_at_bucket TEXT,
            UNIQUE (election_id, batch_sequence)
        );
        CREATE TABLE IF NOT EXISTS spent_nullifiers (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL,
            nullifier_hash TEXT NOT NULL,
            spent_at_bucket TEXT NOT NULL,
            UNIQUE (election_id, nullifier_hash)
        );
        CREATE TABLE IF NOT EXISTS anonymous_ballots (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL,
            batch_id TEXT REFERENCES ballot_batches(id),
            nullifier_hash TEXT NOT NULL UNIQUE,
            encrypted_ballot TEXT NOT NULL,
            commitment_hash TEXT NOT NULL UNIQUE,
            submitted_at_bucket TEXT NOT NULL
        );
    """,
    "audit": """
        CREATE TABLE IF NOT EXISTS merkle_checkpoints (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL,
            batch_id TEXT NOT NULL UNIQUE,
            merkle_root TEXT NOT NULL,
            leaf_count INTEGER NOT NULL,
            signature_b64 TEXT NOT NULL,
            auditor_public_key_pem TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS merkle_commitments (
            id TEXT PRIMARY KEY,
            election_id TEXT NOT NULL,
            batch_id TEXT NOT NULL,
            leaf_index INTEGER NOT NULL,
            commitment_hash TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            UNIQUE (batch_id, leaf_index)
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id TEXT PRIMARY KEY,
            service_name TEXT NOT NULL,
            action TEXT NOT NULL,
            resource_id TEXT,
            actor_role TEXT NOT NULL,
            details_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
    """,
}


class IsolatedDBManager:
    def __init__(self, db_dir: Path | str | None = None) -> None:
        self.db_dir = Path(db_dir) if db_dir else Path(os.environ.get("AMANATVOTE_DB_DIR", str(DEFAULT_DB_DIR)))
        self.db_dir.mkdir(parents=True, exist_ok=True)
        self.init_all()

    def _path(self, schema: str) -> Path:
        if schema not in SCHEMAS:
            raise ValueError(f"Unknown schema: {schema}")
        return self.db_dir / f"{schema}_schema.db"

    def init_all(self) -> None:
        for schema, ddl in SCHEMAS.items():
            conn = sqlite3.connect(self._path(schema), timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            conn.executescript(ddl)
            conn.commit()
            conn.close()

    @contextmanager
    def connect(self, schema: str, immediate: bool = False) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self._path(schema), timeout=30.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA busy_timeout=10000;")
        try:
            conn.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
            yield conn
            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()
