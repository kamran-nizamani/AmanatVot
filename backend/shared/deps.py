"""Shared FastAPI dependencies for RBAC, CORS, and isolated DB access."""
from __future__ import annotations

import os
from typing import Dict, Optional
from fastapi import Header, HTTPException
from shared.auth import decode_access_token
from shared.db import PgDBManager, apply_schema

_DB_MGR: Optional[PgDBManager] = None


def get_db() -> PgDBManager:
    global _DB_MGR
    if _DB_MGR is None:
        _DB_MGR = PgDBManager()
    return _DB_MGR


def reset_db_singleton(dsn: Optional[str] = None) -> PgDBManager:
    """Drop and recreate all schemas (tests / experiments only)."""
    global _DB_MGR
    if _DB_MGR is not None:
        _DB_MGR.dispose()
    dsn = dsn or os.environ["DATABASE_URL"]
    apply_schema(dsn, drop_first=True)
    _DB_MGR = PgDBManager(dsn)
    return _DB_MGR


def require_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, str]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        return decode_access_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))


def require_role(claims: Dict[str, str], allowed: tuple[str, ...]) -> None:
    if claims.get("role") not in allowed:
        raise HTTPException(status_code=403, detail="Insufficient role privileges")
