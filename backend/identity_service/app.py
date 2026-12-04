"""Module 1: Biometric Identity Gateway (FastAPI microservice)."""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import numpy as np
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from pydantic import BaseModel

from shared.auth import create_access_token, hash_password, verify_password
from shared.biometrics import assess_biometric, cosine_similarity, decode_image_b64
from shared.crypto import decrypt_template, encrypt_template
from shared.db import IntegrityError, utc_now_iso
from shared.deps import get_db, require_role, require_user

TEMPLATE_MASTER_KEY = os.environ.get("TEMPLATE_ENC_KEY", "amanatvote-template-master-key-dev").encode("utf-8")
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
MATCH_THRESHOLD = float(os.environ.get("BIOMETRIC_MATCH_THRESHOLD", "0.78"))
PAD_THRESHOLD = float(os.environ.get("BIOMETRIC_PAD_THRESHOLD", "0.52"))

router = APIRouter(prefix="/api/v1/identity", tags=["identity"])


class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    student_or_voter_code: str
    role: str = "voter"


class LoginRequest(BaseModel):
    email: str
    password: str


class FacePayload(BaseModel):
    image_b64: str
    second_frame_b64: Optional[str] = None


class FallbackRequest(BaseModel):
    reason: str


class FallbackApproveRequest(BaseModel):
    voter_id: str
    reason: str = "Admin verified campus ID in person"


@router.post("/register")
def register(req: RegisterRequest):
    if req.role not in ("voter", "admin", "auditor", "researcher"):
        raise HTTPException(status_code=400, detail="Invalid role")
    db = get_db()
    user_id = str(uuid.uuid4())
    voter_id = str(uuid.uuid4())
    now = utc_now_iso()
    pw_hash = hash_password(req.password)
    try:
        with db.connect("identity", immediate=True) as conn:
            conn.execute(
                "INSERT INTO users (id, email, password_hash, role, is_active, created_at) VALUES (?, ?, ?, ?, TRUE, ?)",
                (user_id, req.email.lower().strip(), pw_hash, req.role, now),
            )
            if req.role == "voter":
                conn.execute(
                    "INSERT INTO voters (id, user_id, student_or_voter_code, full_name, enrollment_status, created_at) VALUES (?, ?, ?, ?, 'pending', ?)",
                    (voter_id, user_id, req.student_or_voter_code.strip(), req.full_name.strip(), now),
                )
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Email or voter code already registered")
    return {"user_id": user_id, "voter_id": voter_id if req.role == "voter" else None, "role": req.role}


@router.post("/login")
def login(req: LoginRequest):
    db = get_db()
    with db.connect("identity") as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (req.email.lower().strip(),)).fetchone()
        if not user or not verify_password(req.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        voter = conn.execute("SELECT id FROM voters WHERE user_id = ?", (user["id"],)).fetchone()
    voter_id = voter["id"] if voter else None
    token = create_access_token(user["id"], user["role"], extra={"voter_id": voter_id})
    return {"access_token": token, "token_type": "bearer", "role": user["role"], "voter_id": voter_id}


@router.post("/enroll-face")
def enroll_face(req: FacePayload, claims=Depends(require_user)):
    require_role(claims, ("voter",))
    voter_id = claims.get("voter_id")
    if not voter_id:
        raise HTTPException(status_code=400, detail="Voter profile not found")

    img = decode_image_b64(req.image_b64)
    img2 = decode_image_b64(req.second_frame_b64) if req.second_frame_b64 else None
    assessment = assess_biometric(img, second_frame=img2, pad_threshold=PAD_THRESHOLD)
    if not assessment.quality_passed:
        raise HTTPException(status_code=422, detail={"error": "Face quality check failed", "metrics": assessment.metrics})
    if not assessment.pad_passed:
        raise HTTPException(status_code=422, detail={"error": "Presentation attack detected during enrollment", "flags": assessment.pad_flags, "pad_score": assessment.pad_score})

    ct_b64, nonce_b64 = encrypt_template(assessment.embedding.tobytes(), voter_id, TEMPLATE_MASTER_KEY)
    now = utc_now_iso()
    db = get_db()
    with db.connect("identity", immediate=True) as conn:
        conn.execute(
            """INSERT INTO face_templates (id, voter_id, encrypted_embedding, nonce_b64, embedding_backend, quality_score, pad_score, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(voter_id) DO UPDATE SET
               encrypted_embedding=excluded.encrypted_embedding, nonce_b64=excluded.nonce_b64,
               embedding_backend=excluded.embedding_backend, quality_score=excluded.quality_score,
               pad_score=excluded.pad_score, created_at=excluded.created_at""",
            (str(uuid.uuid4()), voter_id, ct_b64, nonce_b64, assessment.embedding_backend, assessment.quality_score, assessment.pad_score, now),
        )
        conn.execute("UPDATE voters SET enrollment_status = 'enrolled' WHERE id = ?", (voter_id,))
    return {
        "status": "enrolled",
        "quality_score": assessment.quality_score,
        "pad_score": assessment.pad_score,
        "embedding_backend": assessment.embedding_backend,
        "raw_image_retained": False,
    }


@router.post("/verify-face")
def verify_face(req: FacePayload, claims=Depends(require_user)):
    require_role(claims, ("voter",))
    voter_id = claims.get("voter_id")
    db = get_db()
    now_dt = datetime.now(timezone.utc)
    now = now_dt.isoformat()

    with db.connect("identity") as conn:
        voter = conn.execute("SELECT * FROM voters WHERE id = ?", (voter_id,)).fetchone()
        if not voter:
            raise HTTPException(status_code=404, detail="Voter not found")
        if voter["locked_until"] and voter["locked_until"] > now_dt:
            raise HTTPException(status_code=429, detail="Too many failed biometric attempts. Use accessible manual review fallback.")
        tmpl = conn.execute("SELECT * FROM face_templates WHERE voter_id = ?", (voter_id,)).fetchone()
        if not tmpl:
            raise HTTPException(status_code=400, detail="Face template not enrolled")

    img = decode_image_b64(req.image_b64)
    img2 = decode_image_b64(req.second_frame_b64) if req.second_frame_b64 else None
    assessment = assess_biometric(img, second_frame=img2, pad_threshold=PAD_THRESHOLD)

    stored_bytes = decrypt_template(tmpl["encrypted_embedding"], tmpl["nonce_b64"], voter_id, TEMPLATE_MASTER_KEY)
    stored_emb = np.frombuffer(stored_bytes, dtype=np.float32)
    sim = cosine_similarity(stored_emb, assessment.embedding)

    if not assessment.quality_passed:
        decision = "rejected_quality"
    elif not assessment.pad_passed:
        decision = "rejected_pad"
    elif sim < MATCH_THRESHOLD:
        decision = "rejected_match"
    else:
        decision = "accepted"

    with db.connect("identity", immediate=True) as conn:
        conn.execute(
            """INSERT INTO verification_logs (id, voter_id, method, similarity_score, quality_score, pad_score, pad_passed, decision, created_at)
               VALUES (?, ?, 'biometric', ?, ?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), voter_id, round(sim, 4), assessment.quality_score, assessment.pad_score, bool(assessment.pad_passed), decision, now),
        )
        if decision == "accepted":
            conn.execute("UPDATE voters SET biometric_verified_at = ?, failed_attempts = 0, locked_until = NULL WHERE id = ?", (now, voter_id))
        else:
            new_fails = int(voter["failed_attempts"]) + 1
            locked_until = (now_dt + timedelta(minutes=LOCKOUT_MINUTES)).isoformat() if new_fails >= MAX_FAILED_ATTEMPTS else None
            conn.execute("UPDATE voters SET failed_attempts = ?, locked_until = ? WHERE id = ?", (new_fails, locked_until, voter_id))

    if decision != "accepted":
        raise HTTPException(
            status_code=403,
            detail={
                "decision": decision,
                "similarity_score": round(sim, 4),
                "pad_score": assessment.pad_score,
                "pad_flags": assessment.pad_flags,
                "fallback_available": True,
            },
        )
    return {"decision": "accepted", "similarity_score": round(sim, 4), "pad_score": assessment.pad_score, "quality_score": assessment.quality_score}


@router.post("/fallback/request")
def request_fallback(req: FallbackRequest, claims=Depends(require_user)):
    require_role(claims, ("voter",))
    voter_id = claims.get("voter_id")
    db = get_db()
    with db.connect("identity", immediate=True) as conn:
        conn.execute("UPDATE voters SET fallback_reason = ? WHERE id = ?", (req.reason.strip(), voter_id))
    return {"status": "fallback_requested", "voter_id": voter_id}


@router.post("/fallback/approve")
def approve_fallback(req: FallbackApproveRequest, claims=Depends(require_user)):
    require_role(claims, ("admin",))
    db = get_db()
    now = utc_now_iso()
    with db.connect("identity", immediate=True) as conn:
        cur = conn.execute(
            "UPDATE voters SET fallback_approved = TRUE, fallback_reason = ?, failed_attempts = 0, locked_until = NULL WHERE id = ?",
            (req.reason, req.voter_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Voter not found")
        conn.execute(
            """INSERT INTO verification_logs (id, voter_id, method, similarity_score, quality_score, pad_score, pad_passed, decision, created_at)
               VALUES (?, ?, 'manual_fallback', NULL, NULL, NULL, TRUE, 'fallback_approved', ?)""",
            (str(uuid.uuid4()), req.voter_id, now),
        )
    return {"status": "fallback_approved", "voter_id": req.voter_id}


@router.get("/me")
def me(claims=Depends(require_user)):
    """Current user's own verification status (no biometric data is returned)."""
    voter_id = claims.get("voter_id")
    if not voter_id:
        return {"role": claims.get("role"), "voter_id": None}
    db = get_db()
    with db.connect("identity") as conn:
        v = conn.execute(
            """SELECT id, full_name, enrollment_status, biometric_verified_at, fallback_approved,
                      fallback_reason, failed_attempts, locked_until FROM voters WHERE id = ?""",
            (voter_id,),
        ).fetchone()
    if not v:
        raise HTTPException(status_code=404, detail="Voter profile not found")
    return {
        "role": claims.get("role"),
        "voter_id": v["id"],
        "full_name": v["full_name"],
        "enrollment_status": v["enrollment_status"],
        "biometric_verified": v["biometric_verified_at"] is not None,
        "fallback_requested": bool(v["fallback_reason"]) and not v["fallback_approved"],
        "fallback_approved": v["fallback_approved"],
        "failed_attempts": v["failed_attempts"],
        "locked_until": v["locked_until"],
    }


@router.get("/voters")
def list_voters(claims=Depends(require_user)):
    """Admin roster used to grant election eligibility. Contains no biometric or ballot data."""
    require_role(claims, ("admin",))
    db = get_db()
    with db.connect("identity") as conn:
        rows = conn.execute(
            """SELECT id, student_or_voter_code, full_name, enrollment_status,
                      (biometric_verified_at IS NOT NULL) AS biometric_verified,
                      fallback_approved, (fallback_reason IS NOT NULL AND NOT fallback_approved) AS fallback_requested
               FROM voters ORDER BY created_at DESC"""
        ).fetchall()
    return {"voters": [dict(r) for r in rows]}


@router.get("/stats")
def biometric_stats(claims=Depends(require_user)):
    require_role(claims, ("admin", "auditor", "researcher"))
    db = get_db()
    with db.connect("identity") as conn:
        rows = conn.execute("SELECT decision, COUNT(*) AS cnt FROM verification_logs GROUP BY decision").fetchall()
    return {"decisions": {r["decision"]: r["cnt"] for r in rows}}


app = FastAPI(title="AmanatVote Identity Service")
app.include_router(router)
