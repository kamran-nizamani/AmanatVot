"""Single code path for creating accounts, so role rules cannot diverge between callers."""
from __future__ import annotations

import uuid
from typing import Optional

from shared.auth import hash_password
from shared.db import IntegrityError, PgDBManager, utc_now_iso

PRIVILEGED_ROLES = ("admin", "auditor", "researcher")
ALL_ROLES = ("voter",) + PRIVILEGED_ROLES
MIN_PASSWORD_LENGTH = 12


class AccountExists(Exception):
    pass


def create_account(db: PgDBManager, *, email: str, password: str, role: str, full_name: str = "", code: str = "") -> dict:
    if role not in ALL_ROLES:
        raise ValueError("Invalid role")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
    if role == "voter" and not (full_name.strip() and code.strip()):
        raise ValueError("Voters need a full name and student/voter code")
    user_id, voter_id, now = str(uuid.uuid4()), str(uuid.uuid4()), utc_now_iso()
    try:
        with db.connect("identity") as conn:
            conn.execute(
                "INSERT INTO users (id, email, password_hash, role, is_active, created_at) VALUES (?, ?, ?, ?, TRUE, ?)",
                (user_id, email.lower().strip(), hash_password(password), role, now),
            )
            if role == "voter":
                conn.execute(
                    "INSERT INTO voters (id, user_id, student_or_voter_code, full_name, enrollment_status, created_at) VALUES (?, ?, ?, ?, 'pending', ?)",
                    (voter_id, user_id, code.strip(), full_name.strip(), now),
                )
    except IntegrityError as exc:
        raise AccountExists("Email or voter code already registered") from exc
    return {"user_id": user_id, "voter_id": voter_id if role == "voter" else None, "role": role}
