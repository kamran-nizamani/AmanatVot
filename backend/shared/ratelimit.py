"""In-process sliding-window rate limiting.

* Per-client-IP limits by route class, plus a per-account login limit (stops password guessing
  that rotates IP addresses).
* Counters live only in this process's memory: nothing is logged or written to the database, so no
  IP-to-activity record is created. Consequently limits are per instance; running several instances
  multiplies the effective limit and a shared store (e.g. Redis) would be needed.
* Behind a reverse proxy set TRUST_PROXY=1 so the client address is taken from the last
  X-Forwarded-For entry (the one the trusted proxy appended). Without it the socket peer is used.
"""
from __future__ import annotations

import os
import threading
import time
from collections import deque
from typing import Deque, Dict, List, Optional, Tuple

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from shared.secrets_config import is_dev

# (method, path, bucket, limit, window_seconds)
ROUTE_RULES: List[Tuple[str, str, str, int, int]] = [
    ("POST", "/api/v1/identity/login", "login", 10, 60),
    ("POST", "/api/v1/identity/register", "register", 5, 60),
    ("POST", "/api/v1/identity/enroll-face", "face", 10, 60),
    ("POST", "/api/v1/identity/verify-face", "face", 10, 60),
    ("POST", "/api/v1/credentials/issue-blind", "issue", 10, 60),
    ("POST", "/api/v1/ballots/submit", "ballot", 20, 60),
]
GLOBAL_LIMIT = (300, 60)
ACCOUNT_LOGIN_LIMIT = (5, 300)


class SlidingWindowLimiter:
    def __init__(self, max_keys: int = 50_000) -> None:
        self._hits: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()
        self._max_keys = max_keys

    def check(self, key: str, limit: int, window: int, now: Optional[float] = None) -> Tuple[bool, int]:
        """Record an attempt. Returns (allowed, retry_after_seconds)."""
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= limit:
                return False, max(1, int(q[0] + window - now) + 1)
            q.append(now)
            if len(self._hits) > self._max_keys:
                self._evict(now, window)
            return True, 0

    def _evict(self, now: float, window: int) -> None:
        for k in [k for k, q in self._hits.items() if not q or q[-1] <= now - window]:
            del self._hits[k]
        if len(self._hits) > self._max_keys:                      # still too many: drop the oldest half
            for k in sorted(self._hits, key=lambda k: self._hits[k][-1])[: len(self._hits) // 2]:
                del self._hits[k]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


LIMITER = SlidingWindowLimiter()


def enabled() -> bool:
    # The off-switch exists for tests/development only and is ignored in production.
    return not (is_dev() and os.environ.get("AMANATVOTE_RATE_LIMIT", "").lower() == "off")


def client_ip(request: Request) -> str:
    if os.environ.get("TRUST_PROXY", "").lower() in {"1", "true", "yes"}:
        fwd = request.headers.get("x-forwarded-for", "")
        if fwd:
            return fwd.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def account_login_allowed(email: str) -> Tuple[bool, int]:
    if not enabled():
        return True, 0
    return LIMITER.check(f"acct-login:{email.lower().strip()}", *ACCOUNT_LOGIN_LIMIT)


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS" or not enabled():
            return await call_next(request)
        ip = client_ip(request)
        checks = [(f"global:{ip}", *GLOBAL_LIMIT)]
        for method, path, bucket, limit, window in ROUTE_RULES:
            if request.method == method and request.url.path == path:
                checks.append((f"{bucket}:{ip}", limit, window))
        for key, limit, window in checks:
            ok, retry = LIMITER.check(key, limit, window)
            if not ok:
                return JSONResponse({"detail": "Too many requests. Please slow down."}, status_code=429, headers={"Retry-After": str(retry)})
        return await call_next(request)


def install_rate_limit(app: FastAPI) -> None:
    app.add_middleware(RateLimitMiddleware)
