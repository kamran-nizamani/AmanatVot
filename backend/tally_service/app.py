"""Module 4: Anonymous Encrypted Voting & Tally Engine (FastAPI microservice)."""
from __future__ import annotations

import uuid
from collections import Counter

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from pydantic import BaseModel

from ballot_service.app import _flush_pending_batch
from shared.crypto import decrypt_ballot_payload, generate_blind_rsa_keypair
from shared.db import utc_now_iso
from shared.ratelimit import install_rate_limit
from shared.deps import get_db, require_role, require_user
from shared.keyvault import BLIND, TALLY, KeyVaultError, seal_pem, unseal_pem
from shared.secrets_config import require_secret

# Separate key-encryption keys: the credential service needs only BLIND_KEY_KEK, never TALLY_KEY_KEK.
BLIND_KEK = require_secret("BLIND_KEY_KEK")
TALLY_KEK = require_secret("TALLY_KEY_KEK")

router = APIRouter(prefix="/api/v1/tally", tags=["tally"])


class CreateElectionRequest(BaseModel):
    title: str
    description: str = ""
    batch_size: int = 5
    batch_window_sec: int = 30


class AddCandidateRequest(BaseModel):
    name: str
    manifesto: str = ""
    ballot_order: int = 0


class EligibilityRequest(BaseModel):
    voter_id: str
    is_eligible: bool = True


@router.post("/elections")
def create_election(req: CreateElectionRequest, claims=Depends(require_user)):
    require_role(claims, ("admin",))
    election_id = str(uuid.uuid4())
    blind_priv, blind_pub = generate_blind_rsa_keypair(2048)
    tally_priv, tally_pub = generate_blind_rsa_keypair(2048)
    now = utc_now_iso()
    db = get_db()
    with db.connect("tally", immediate=True) as conn:
        conn.execute(
            """INSERT INTO elections (id, title, description, status, batch_size, batch_window_sec,
               blind_public_key_pem, blind_private_key_pem, tally_public_key_pem, tally_private_key_pem, created_at)
               VALUES (?, ?, ?, 'draft', ?, ?, ?, ?, ?, ?, ?)""",
            (election_id, req.title, req.description, req.batch_size, req.batch_window_sec, blind_pub,
             seal_pem(blind_priv, BLIND_KEK, BLIND, election_id), tally_pub, seal_pem(tally_priv, TALLY_KEK, TALLY, election_id), now),
        )
    return {"election_id": election_id, "title": req.title, "status": "draft", "batch_size": req.batch_size}


@router.get("/elections")
def list_elections():
    db = get_db()
    with db.connect("tally") as conn:
        rows = conn.execute("SELECT id, title, description, status, batch_size, created_at, opened_at, closed_at FROM elections ORDER BY created_at DESC").fetchall()
    return {"elections": [dict(r) for r in rows]}


@router.post("/elections/{election_id}/candidates")
def add_candidate(election_id: str, req: AddCandidateRequest, claims=Depends(require_user)):
    require_role(claims, ("admin",))
    cand_id = str(uuid.uuid4())
    db = get_db()
    with db.connect("tally", immediate=True) as conn:
        conn.execute(
            "INSERT INTO candidates (id, election_id, name, manifesto, ballot_order) VALUES (?, ?, ?, ?, ?)",
            (cand_id, election_id, req.name, req.manifesto, req.ballot_order),
        )
    return {"candidate_id": cand_id, "election_id": election_id, "name": req.name}


@router.get("/elections/{election_id}/candidates")
def list_candidates(election_id: str):
    db = get_db()
    with db.connect("tally") as conn:
        rows = conn.execute("SELECT id, name, manifesto, ballot_order FROM candidates WHERE election_id = ? ORDER BY ballot_order ASC", (election_id,)).fetchall()
    return {"election_id": election_id, "candidates": [dict(r) for r in rows]}


@router.post("/elections/{election_id}/eligibility")
def set_eligibility(election_id: str, req: EligibilityRequest, claims=Depends(require_user)):
    require_role(claims, ("admin",))
    db = get_db()
    now = utc_now_iso()
    with db.connect("credential", immediate=True) as conn:
        conn.execute(
            """INSERT INTO election_eligibility (id, election_id, voter_id, is_eligible, granted_by, created_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(election_id, voter_id) DO UPDATE SET is_eligible=excluded.is_eligible""",
            (str(uuid.uuid4()), election_id, req.voter_id, bool(req.is_eligible), claims["sub"], now),
        )
    return {"election_id": election_id, "voter_id": req.voter_id, "is_eligible": req.is_eligible}


@router.post("/elections/{election_id}/open")
def open_election(election_id: str, claims=Depends(require_user)):
    require_role(claims, ("admin",))
    db = get_db()
    with db.connect("tally", immediate=True) as conn:
        cur = conn.execute("UPDATE elections SET status = 'open', opened_at = ? WHERE id = ? AND status = 'draft'", (utc_now_iso(), election_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=400, detail="Election cannot be opened")
    return {"election_id": election_id, "status": "open"}


@router.post("/elections/{election_id}/close")
def close_election(election_id: str, claims=Depends(require_user)):
    require_role(claims, ("admin",))
    db = get_db()
    with db.connect("tally", immediate=True) as conn:
        cur = conn.execute("UPDATE elections SET status = 'closed', closed_at = ? WHERE id = ? AND status = 'open'", (utc_now_iso(), election_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=400, detail="Election cannot be closed")
    _flush_pending_batch(election_id)
    return {"election_id": election_id, "status": "closed"}


@router.post("/elections/{election_id}/tally")
def tally_election(election_id: str, claims=Depends(require_user)):
    require_role(claims, ("admin",))
    db = get_db()
    with db.connect("tally") as conn:
        election = conn.execute("SELECT status, tally_private_key_pem FROM elections WHERE id = ?", (election_id,)).fetchone()
        if not election:
            raise HTTPException(status_code=404, detail="Election not found")
        if election["status"] != "closed":
            raise HTTPException(status_code=400, detail="Election must be closed before tallying")
        candidates = conn.execute("SELECT id, name FROM candidates WHERE election_id = ?", (election_id,)).fetchall()
        cand_map = {c["id"]: c["name"] for c in candidates}
    try:
        tally_key_pem = unseal_pem(election["tally_private_key_pem"], TALLY_KEK, TALLY, election_id)
    except KeyVaultError as exc:
        raise HTTPException(status_code=500, detail=f"Tally key unavailable: {exc}")

    with db.connect("ballot") as conn:
        ballots = conn.execute("SELECT encrypted_ballot FROM anonymous_ballots WHERE election_id = ?", (election_id,)).fetchall()

    counts = Counter()
    for b in ballots:
        dec = decrypt_ballot_payload(election_id, b["encrypted_ballot"], tally_key_pem)
        cid = dec["candidate_id"]
        if cid in cand_map:
            counts[cid] += 1

    now = utc_now_iso()
    with db.connect("tally", immediate=True) as conn:
        for cid in cand_map:
            conn.execute(
                """INSERT INTO election_results (id, election_id, candidate_id, vote_count, tallied_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(election_id, candidate_id) DO UPDATE SET vote_count=excluded.vote_count, tallied_at=excluded.tallied_at""",
                (str(uuid.uuid4()), election_id, cid, counts[cid], now),
            )
        conn.execute("UPDATE elections SET status = 'tallied' WHERE id = ?", (election_id,))

    return {
        "election_id": election_id,
        "status": "tallied",
        "total_ballots_decrypted": len(ballots),
        "results": [{"candidate_id": cid, "candidate_name": cand_map[cid], "votes": counts[cid]} for cid in cand_map],
    }


@router.get("/elections/{election_id}/results")
def get_results(election_id: str):
    db = get_db()
    with db.connect("tally") as conn:
        rows = conn.execute(
            """SELECT c.id AS candidate_id, c.name AS candidate_name, COALESCE(r.vote_count, 0) AS votes
               FROM candidates c LEFT JOIN election_results r ON c.id = r.candidate_id
               WHERE c.election_id = ? ORDER BY votes DESC""",
            (election_id,),
        ).fetchall()
    return {"election_id": election_id, "results": [dict(r) for r in rows]}


app = FastAPI(title="AmanatVote Tally Service")
install_rate_limit(app)
app.include_router(router)
