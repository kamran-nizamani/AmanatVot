import secrets
from hmac import compare_digest
from uuid import UUID
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.user import User
from app.models.auth_session import AuthSession
from app.services.tokens import InvalidTokenError, decode_access_token

ACCESS_COOKIE = "amanat_access"
CSRF_COOKIE = "amanat_csrf"
CSRF_HEADER = "X-CSRF-Token"


def issue_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def require_csrf(request: Request) -> None:
    cookie_token = request.cookies.get(CSRF_COOKIE, "")
    header_token = request.headers.get(CSRF_HEADER, "")
    if not cookie_token or not header_token or not compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        claims = decode_access_token(token)
        user_id = UUID(claims["sub"])
    except (InvalidTokenError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please sign in again.")
    session_id = UUID(claims["jti"])
    active_session = db.scalar(
        select(AuthSession).where(
            AuthSession.id == session_id,
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(timezone.utc),
        )
    )
    if active_session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session is no longer active")
    user = db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is unavailable")
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to access this resource")
        return user
    return dependency


def cookie_options() -> dict:
    secure = settings.cookie_secure or settings.environment == "production"
    same_site = "none" if settings.environment == "production" and settings.cookie_samesite == "lax" else settings.cookie_samesite
    if same_site == "none":
        secure = True
    return {"secure": secure, "samesite": same_site, "path": "/"}


def set_csrf_cookie(response, csrf_token: str) -> None:
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        max_age=settings.csrf_token_minutes * 60,
        httponly=False,
        **cookie_options(),
    )


def set_auth_cookies(response, access_token: str, csrf_token: str) -> None:
    response.set_cookie(
        ACCESS_COOKIE,
        access_token,
        max_age=settings.access_token_minutes * 60,
        httponly=True,
        **cookie_options(),
    )
    set_csrf_cookie(response, csrf_token)


def clear_auth_cookies(response) -> None:
    options = cookie_options()
    response.delete_cookie(ACCESS_COOKIE, httponly=True, **options)
    response.delete_cookie(CSRF_COOKIE, httponly=False, **options)
