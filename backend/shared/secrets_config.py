"""Fail-closed secret loading.

Outside explicit development mode a missing or weak secret stops the process at start-up;
there are no published default keys to fall back on. Set AMANATVOTE_ENV=development (or test)
only for local development and tests.
"""
from __future__ import annotations

import hashlib
import os

DEV_ENVS = {"development", "test"}
MIN_SECRET_LEN = 32


def app_env() -> str:
    return os.environ.get("AMANATVOTE_ENV", "production").strip().lower()


def is_dev() -> bool:
    return app_env() in DEV_ENVS


def require_secret(name: str, min_len: int = MIN_SECRET_LEN) -> bytes:
    value = os.environ.get(name, "")
    if value:
        if len(value) < min_len and not is_dev():
            raise RuntimeError(f"{name} must be at least {min_len} characters (generate one with scripts/generate_keys.py)")
        return value.encode("utf-8")
    if is_dev():
        # Deterministic, clearly-insecure per-name key so local runs and tests need no setup.
        return hashlib.sha256(f"amanatvote-INSECURE-development-key::{name}".encode()).hexdigest().encode("ascii")
    raise RuntimeError(
        f"{name} is not set and AMANATVOTE_ENV is '{app_env()}'. Refusing to start without it. "
        "Run scripts/generate_keys.py, or set AMANATVOTE_ENV=development for local development only."
    )
