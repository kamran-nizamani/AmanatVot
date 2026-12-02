from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
import uuid

from app.core.config import settings


class InvalidTokenError(Exception):
    pass


def create_access_token(user_id: UUID, role: str) -> tuple[str, UUID]:
    now = datetime.now(timezone.utc)
    session_id = uuid.uuid4()
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "type": "access",
        "jti": str(session_id),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256"), session_id


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={"require": ["sub", "exp", "iat", "iss", "aud", "type", "jti"]},
        )
        if payload.get("type") != "access":
            raise InvalidTokenError("Wrong token type")
        UUID(payload["sub"])
        UUID(payload["jti"])
        return payload
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise InvalidTokenError("Invalid or expired access token") from exc
