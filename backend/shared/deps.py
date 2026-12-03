"""Shared FastAPI dependencies for RBAC, CORS, and isolated DB access."""
from __future__ import annotations

import os
from typing import Dict, Optional
from fastapi import Header, HTTPException
from shared.auth import decode_access_token
from shared.db import IsolatedDBManager

_DB_MGR: Optional[IsolatedDBManager] = None


def get_db() -> IsolatedDBManager:
    global _DB_MGR
    if _DB_MGR is None or str(_DB_MGR.db_dir) != os.environ.get("AMANATVOTE_DB_DIR", str(_DB_MGR.db_dir)):
        _DB_MGR = IsolatedDBManager()
    return _DB_MGR


def reset_db_singleton(db_dir: str) -> IsolatedDBManager:
    global _DB_MGR
    os.environ["AMANATVOTE_DB_DIR"] = db_dir
    _DB_MGR = IsolatedDBManager(db_dir)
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
