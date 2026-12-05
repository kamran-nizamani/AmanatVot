"""Module 2: Anonymous Blind-Signed Credential Issuer (FastAPI microservice)."""
from __future__ import annotations

import hashlib
import uuid

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from pydantic import BaseModel

from shared.crypto import load_rsa_private_numbers, load_rsa_public_numbers, sign_blinded
from shared.db import utc_bucket_iso
from shared.ratelimit import install_rate_limit
from shared.deps import get_db, require_role, require_user
from shared.keyvault import BLIND, KeyVaultError, unseal_pem
from shared.secrets_config import require_secret

BLIND_KEK = require_secret("BLIND_KEY_KEK")

router = APIRouter(prefix="/api/v1/credentials", tags=["credentials"])


class BlindIssueRequest(BaseModel):
    election_id: str
    blinded_message_hex: str


@router.get("/public-key/{election_id}")
def get_public_key(election_id: str):
    db = get_db()
    with db.connect("tally") as conn:
        row = conn.execute("SELECT id, status, blind_public_key_pem, tally_public_key_pem FROM elections WHERE id = ?", (election_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Election not found")
    n, e = load_rsa_public_numbers(row["blind_public_key_pem"])
    return {
        "election_id": election_id,
        "status": row["status"],
        "n_hex": format(n, "x"),
        "e": e,
        "tally_public_key_pem": row["tally_public_key_pem"],
    }


@router.post("/issue-blind")
def issue_blind_credential(req: BlindIssueRequest, claims=Depends(require_user)):
    require_role(claims, ("voter",))
    voter_id = claims.get("voter_id")
    if not voter_id:
        raise HTTPException(status_code=400, detail="Voter ID missing")

    db = get_db()
    # 1. Check biometric or fallback clearance in identity_schema
    with db.connect("identity") as conn:
        voter = conn.execute("SELECT biometric_verified_at, fallback_approved FROM voters WHERE id = ?", (voter_id,)).fetchone()
    if not voter or (not voter["biometric_verified_at"] and not voter["fallback_approved"]):
        raise HTTPException(status_code=403, detail="Voter has not completed biometric verification or approved fallback")

    # 2. Check election is open & fetch blind signing key
    with db.connect("tally") as conn:
        election = conn.execute("SELECT status, blind_private_key_pem FROM elections WHERE id = ?", (req.election_id,)).fetchone()
    if not election:
        raise HTTPException(status_code=404, detail="Election not found")
    if election["status"] != "open":
        raise HTTPException(status_code=400, detail="Election is not open for credential issuance")

    # 3. Check eligibility and atomically record one-time issuance (NEVER stores unblinded serial)
    blinded_int = int(req.blinded_message_hex, 16)
    blinded_req_hash = hashlib.sha256(req.blinded_message_hex.encode("ascii")).hexdigest()
    bucket = utc_bucket_iso()

    duplicate = False
    with db.connect("credential") as conn:
        elig = conn.execute(
            "SELECT is_eligible FROM election_eligibility WHERE election_id = ? AND voter_id = ?",
            (req.election_id, voter_id),
        ).fetchone()
        if not elig or not elig["is_eligible"]:
            raise HTTPException(status_code=403, detail="Voter is not eligible for this election")
        # One credential per (election, voter) is enforced by the UNIQUE constraint.
        claimed = conn.execute(
            """INSERT INTO credential_issuance (id, election_id, voter_id, blinded_request_hash, status, issued_at_bucket)
               VALUES (?, ?, ?, ?, 'issued', ?) ON CONFLICT (election_id, voter_id) DO NOTHING""",
            (str(uuid.uuid4()), req.election_id, voter_id, blinded_req_hash, bucket),
        )
        duplicate = claimed.rowcount == 0
        conn.execute(
            """INSERT INTO credential_audit (id, election_id, event_type, blinded_request_hash, outcome, created_at_bucket)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), req.election_id,
             "duplicate_request" if duplicate else "blind_issue", blinded_req_hash,
             "rejected" if duplicate else "issued", bucket),
        )

    # The audit row above is committed even when the request is rejected.
    if duplicate:
        raise HTTPException(status_code=409, detail="Credential already issued for this voter in this election")

    try:
        blind_pem = unseal_pem(election["blind_private_key_pem"], BLIND_KEK, BLIND, req.election_id)
    except KeyVaultError as exc:
        raise HTTPException(status_code=500, detail=f"Signing key unavailable: {exc}")
    n, _e, d = load_rsa_private_numbers(blind_pem)
    blind_sig = sign_blinded(blinded_int, d, n)

    return {
        "election_id": req.election_id,
        "blind_signature_hex": format(blind_sig, "x"),
        "issued_at_bucket": bucket,
    }


app = FastAPI(title="AmanatVote Credential Service")
install_rate_limit(app)
app.include_router(router)
