"""Module 3: Metadata-Aware Anonymous Ballot Box (FastAPI microservice).
Enforces ZERO voter_id, strips/rejects identity headers, validates unblinded RSA signatures,
enforces atomic one-time nullifiers, and processes ballots in shuffled batches.
"""
from __future__ import annotations

import secrets
import uuid
from typing import Optional

from fastapi import APIRouter, FastAPI, Header, HTTPException
from pydantic import BaseModel

from audit_service.app import commit_batch_internal
from shared.crypto import (
    compute_ballot_commitment,
    compute_nullifier,
    encrypt_ballot_payload,
    load_rsa_public_numbers,
    verify_unblinded_signature,
)
from shared.db import utc_bucket_iso
from shared.ratelimit import install_rate_limit
from shared.deps import get_db

router = APIRouter(prefix="/api/v1/ballots", tags=["ballots"])


class SubmitBallotRequest(BaseModel):
    election_id: str
    token_serial: str
    unblinded_signature_hex: str
    candidate_id: Optional[str] = None
    encrypted_ballot: Optional[str] = None


def _flush_pending_batch(election_id: str) -> Optional[dict]:
    db = get_db()
    bucket = utc_bucket_iso()
    with db.connect("ballot") as conn:
        # Same lock as ballot insertion: no ballot can join a batch while it is being sealed.
        conn.advisory_lock(election_id)
        batch = conn.execute(
            "SELECT * FROM ballot_batches WHERE election_id = ? AND status = 'pending' ORDER BY batch_sequence ASC LIMIT 1",
            (election_id,),
        ).fetchone()
        if not batch:
            return None
        rows = conn.execute(
            "SELECT id, commitment_hash FROM anonymous_ballots WHERE batch_id = ?",
            (batch["id"],),
        ).fetchall()
        if not rows:
            return None
        commitments = [r["commitment_hash"] for r in rows]
        # Cryptographic Fisher-Yates shuffle to break arrival-order linkage within batch
        rng = secrets.SystemRandom()
        rng.shuffle(commitments)
        conn.execute(
            "UPDATE ballot_batches SET status = 'flushed', ballot_count = ?, flushed_at_bucket = ? WHERE id = ?",
            (len(commitments), bucket, batch["id"]),
        )
        batch_id = batch["id"]

    cp = commit_batch_internal(election_id, batch_id, commitments)
    with db.connect("ballot") as conn:
        conn.execute("UPDATE ballot_batches SET status = 'committed' WHERE id = ?", (batch_id,))
    return {"batch_id": batch_id, "ballot_count": len(commitments), "checkpoint": cp}


@router.post("/submit")
def submit_anonymous_ballot(
    req: SubmitBallotRequest,
    authorization: Optional[str] = Header(default=None),
    x_voter_id: Optional[str] = Header(default=None),
):
    # Strictly reject identity-bearing headers to prevent accidental correlation
    if authorization or x_voter_id:
        raise HTTPException(
            status_code=400,
            detail="Identity headers (Authorization / X-Voter-Id) are forbidden on anonymous ballot submission",
        )

    db = get_db()
    with db.connect("tally") as conn:
        election = conn.execute(
            "SELECT status, batch_size, blind_public_key_pem, tally_public_key_pem FROM elections WHERE id = ?",
            (req.election_id,),
        ).fetchone()
        if not election:
            raise HTTPException(status_code=404, detail="Election not found")
        if election["status"] != "open":
            raise HTTPException(status_code=400, detail="Election is not open for voting")
        if req.candidate_id:
            cand = conn.execute(
                "SELECT id FROM candidates WHERE id = ? AND election_id = ?",
                (req.candidate_id, req.election_id),
            ).fetchone()
            if not cand:
                raise HTTPException(status_code=400, detail="Invalid candidate for this election")

    # 1. Verify unblinded Blind RSA signature
    n, e = load_rsa_public_numbers(election["blind_public_key_pem"])
    try:
        sig_int = int(req.unblinded_signature_hex, 16)
    except ValueError:
        raise HTTPException(status_code=400, detail="Malformed signature hex")

    if not verify_unblinded_signature(req.election_id, req.token_serial, sig_int, e, n):
        raise HTTPException(status_code=403, detail="Invalid anonymous voting credential")

    # 2. Encrypt ballot payload (if client sent plaintext candidate_id, encrypt immediately with Tally public key)
    if req.encrypted_ballot:
        enc_ballot = req.encrypted_ballot
    elif req.candidate_id:
        enc_ballot = encrypt_ballot_payload(req.election_id, req.candidate_id, election["tally_public_key_pem"])
    else:
        raise HTTPException(status_code=400, detail="Either candidate_id or encrypted_ballot is required")

    nullifier = compute_nullifier(req.election_id, req.token_serial)
    ballot_id = str(uuid.uuid4())
    commitment = compute_ballot_commitment(ballot_id, req.election_id, enc_ballot)
    bucket = utc_bucket_iso()
    batch_size = int(election["batch_size"])
    should_flush = False

    # 3. Atomic transaction enforcing UNIQUE(election_id, nullifier_hash)
    duplicate = False
    with db.connect("ballot") as conn:
        conn.advisory_lock(req.election_id)
        spent = conn.execute(
            """INSERT INTO spent_nullifiers (id, election_id, nullifier_hash, spent_at_bucket)
               VALUES (?, ?, ?, ?) ON CONFLICT (election_id, nullifier_hash) DO NOTHING""",
            (str(uuid.uuid4()), req.election_id, nullifier, bucket),
        )
        if spent.rowcount == 0:
            duplicate = True
        else:
            batch = conn.execute(
                "SELECT * FROM ballot_batches WHERE election_id = ? AND status = 'pending' ORDER BY batch_sequence ASC LIMIT 1",
                (req.election_id,),
            ).fetchone()
            if not batch:
                seq_row = conn.execute(
                    "SELECT COALESCE(MAX(batch_sequence), 0) AS mx FROM ballot_batches WHERE election_id = ?",
                    (req.election_id,),
                ).fetchone()
                batch_id = str(uuid.uuid4())
                conn.execute(
                    """INSERT INTO ballot_batches (id, election_id, batch_sequence, ballot_count, status, window_start_bucket)
                       VALUES (?, ?, ?, 0, 'pending', ?)""",
                    (batch_id, req.election_id, int(seq_row["mx"]) + 1, bucket),
                )
                current_count = 0
            else:
                batch_id = batch["id"]
                current_count = int(batch["ballot_count"])

            conn.execute(
                """INSERT INTO anonymous_ballots (id, election_id, batch_id, nullifier_hash, encrypted_ballot, commitment_hash, submitted_at_bucket)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (ballot_id, req.election_id, batch_id, nullifier, enc_ballot, commitment, bucket),
            )
            new_count = current_count + 1
            conn.execute("UPDATE ballot_batches SET ballot_count = ? WHERE id = ?", (new_count, batch_id))
            if new_count >= batch_size:
                should_flush = True
    if duplicate:
        raise HTTPException(status_code=409, detail="Credential already spent (duplicate nullifier rejected)")

    flush_info = _flush_pending_batch(req.election_id) if should_flush else None
    return {
        "status": "accepted",
        "ballot_id": ballot_id,
        "receipt_commitment": commitment,
        "batch_flushed": flush_info is not None,
        "submitted_at_bucket": bucket,
    }


@router.post("/batches/flush/{election_id}")
def flush_batch(election_id: str):
    res = _flush_pending_batch(election_id)
    if not res:
        return {"status": "no_pending_ballots"}
    return {"status": "flushed_and_committed", **res}


@router.get("/batches/{election_id}")
def list_batches(election_id: str):
    db = get_db()
    with db.connect("ballot") as conn:
        rows = conn.execute(
            "SELECT id, election_id, batch_sequence, ballot_count, status, window_start_bucket, flushed_at_bucket FROM ballot_batches WHERE election_id = ? ORDER BY batch_sequence ASC",
            (election_id,),
        ).fetchall()
    return {"election_id": election_id, "batches": [dict(r) for r in rows]}


app = FastAPI(title="AmanatVote Ballot Service")
install_rate_limit(app)
app.include_router(router)
