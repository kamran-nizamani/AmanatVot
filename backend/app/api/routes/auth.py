from datetime import datetime, timedelta, timezone
from uuid import UUID
import hashlib
import hmac

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    ACCESS_COOKIE,
    clear_auth_cookies,
    get_current_user,
    issue_csrf_token,
    require_csrf,
    set_auth_cookies,
    set_csrf_cookie,
)
from app.database.session import get_db
from app.models.audit import AuditLog
from app.models.auth_session import AuthSession
from app.models.login_attempt import LoginAttempt
from app.models.user import User
from app.models.voter import Voter
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.passwords import hash_password, password_needs_rehash, verify_password
from app.services.tokens import InvalidTokenError, create_access_token, decode_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
LOGIN_WINDOW_MINUTES = 15
MAX_FAILED_LOGINS = 5
# A dummy Argon2 hash reduces the timing difference for unknown accounts.
_DUMMY_PASSWORD_HASH = hash_password("AmanatVote-dummy-password-not-a-real-user")


def _email_key(email: str) -> str:
    return hmac.new(settings.jwt_secret.encode(), email.encode(), hashlib.sha256).hexdigest()


def user_payload(user: User) -> dict[str, str]:
    return {"id": str(user.id), "full_name": user.full_name, "email": user.email, "role": user.role}


@router.get("/csrf")
def get_csrf(response: Response) -> dict[str, str]:
    token = issue_csrf_token()
    set_csrf_cookie(response, token)
    response.headers["Cache-Control"] = "no-store"
    return {"csrf_token": token}


@router.post("/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)) -> dict:
    if not payload.privacy_policy_accepted:
        raise HTTPException(status_code=400, detail="You must accept the privacy policy to create an account")

    email_exists = db.scalar(select(User.id).where(func.lower(User.email) == payload.email))
    identifier_exists = db.scalar(select(Voter.id).where(Voter.voter_identifier == payload.voter_identifier))
    if email_exists:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    if identifier_exists:
        raise HTTPException(status_code=409, detail="This voter identifier is already registered")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="voter",  # Public registration can never assign privileged roles.
    )
    voter = Voter(user=user, voter_identifier=payload.voter_identifier, status="pending")
    db.add_all([user, voter])
    try:
        db.flush()
        db.add(AuditLog(
            actor_user_id=user.id,
            action="voter.registration_submitted",
            entity_type="voter",
            entity_id=str(voter.id),
            event_data={"status": "pending"},
        ))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account or voter identifier is already registered")

    csrf_token = issue_csrf_token()
    # Rotate the CSRF value after a state-changing operation.
    set_csrf_cookie(response, csrf_token)
    response.headers["Cache-Control"] = "no-store"
    return {"message": "Registration submitted. An administrator must review your eligibility.", "user": user_payload(user), "csrf_token": csrf_token}


@router.post("/login", dependencies=[Depends(require_csrf)])
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict:
    key = _email_key(payload.email)
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=LOGIN_WINDOW_MINUTES)
    retention_cutoff = now - timedelta(days=1)
    # Keep only a short rolling window of pseudonymous failure records.
    db.execute(delete(LoginAttempt).where(LoginAttempt.attempted_at < retention_cutoff))
    recent_failures = db.scalar(
        select(func.count(LoginAttempt.id)).where(
            LoginAttempt.email_key == key,
            LoginAttempt.succeeded.is_(False),
            LoginAttempt.attempted_at >= cutoff,
        )
    ) or 0
    if recent_failures >= MAX_FAILED_LOGINS:
        db.commit()
        raise HTTPException(status_code=429, detail="Too many sign-in attempts. Try again later.")

    user = db.scalar(select(User).where(func.lower(User.email) == payload.email))
    candidate_hash = user.password_hash if user is not None else _DUMMY_PASSWORD_HASH
    password_valid = verify_password(payload.password, candidate_hash)
    # Keep the external failure response identical for missing users and incorrect passwords.
    if user is None or not user.is_active or not password_valid:
        db.add(LoginAttempt(email_key=key, succeeded=False))
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password")

    db.execute(delete(LoginAttempt).where(LoginAttempt.email_key == key, LoginAttempt.succeeded.is_(False)))
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
    user.last_login_at = datetime.now(timezone.utc)
    access_token, session_id = create_access_token(user.id, user.role)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    db.add(AuthSession(id=session_id, user_id=user.id, expires_at=expires_at))
    db.add(AuditLog(
        actor_user_id=user.id,
        action="auth.login_succeeded",
        entity_type="user",
        entity_id=str(user.id),
        event_data={"role": user.role},
    ))
    db.commit()
    csrf_token = issue_csrf_token()
    set_auth_cookies(response, access_token, csrf_token)
    response.headers["Cache-Control"] = "no-store"
    return {"message": "Signed in successfully", "user": user_payload(user), "csrf_token": csrf_token}


@router.post("/logout", dependencies=[Depends(require_csrf)])
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    token = request.cookies.get(ACCESS_COOKIE)
    if token:
        try:
            claims = decode_access_token(token)
            session = db.get(AuthSession, UUID(claims["jti"]))
            if session is not None and session.revoked_at is None:
                session.revoked_at = datetime.now(timezone.utc)
                db.commit()
        except InvalidTokenError:
            db.rollback()
    clear_auth_cookies(response)
    response.headers["Cache-Control"] = "no-store"
    return {"message": "Signed out"}


@router.get("/me")
def me(user: User = Depends(get_current_user)) -> dict:
    return {"user": user_payload(user)}
