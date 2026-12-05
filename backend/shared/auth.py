"""Authentication utilities for AmanatVote (Argon2id primary / scrypt fallback, PyJWT HS256 tokens)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import time
from typing import Any, Dict, Optional

import jwt

from shared.secrets_config import require_secret

try:
    from argon2 import PasswordHasher as _Argon2Hasher
    _ARGON2 = _Argon2Hasher(time_cost=2, memory_cost=65536, parallelism=2)
except ImportError:
    _ARGON2 = None

JWT_SECRET = require_secret("JWT_SECRET")


def hash_password(password: str) -> str:
    if _ARGON2 is not None:
        return f"argon2id${_ARGON2.hash(password)}"
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt${base64.b64encode(salt).decode('ascii')}${base64.b64encode(dk).decode('ascii')}"


def verify_password(password: str, stored_hash: str) -> bool:
    if stored_hash.startswith("argon2id$") and _ARGON2 is not None:
        try:
            return _ARGON2.verify(stored_hash[len("argon2id$"):], password)
        except Exception:
            return False
    if stored_hash.startswith("scrypt$"):
        parts = stored_hash.split("$")
        if len(parts) != 3:
            return False
        salt = base64.b64decode(parts[1])
        expected = base64.b64decode(parts[2])
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
        return hmac.compare_digest(actual, expected)
    return False


def create_access_token(user_id: str, role: str, ttl_seconds: int = 1800, extra: Optional[Dict[str, Any]] = None) -> str:
    now = int(time.time())
    payload: Dict[str, Any] = {"sub": user_id, "role": role, "iat": now, "exp": now + ttl_seconds, "jti": secrets.token_hex(16)}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def decode_access_token(token: str) -> Dict[str, Any]:
    """Verify signature, algorithm (HS256 only, so `alg: none` and key-confusion tokens fail) and expiry."""
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"require": ["exp", "iat", "sub", "jti"]})
    except jwt.PyJWTError as exc:
        raise ValueError(f"Invalid token: {exc}") from exc
