"""Module 5: Independent Merkle Audit Engine (FastAPI microservice)."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import uuid
from typing import List

from fastapi import APIRouter, FastAPI, HTTPException
from pydantic import BaseModel

from shared.crypto import ed25519_public_pem, generate_ed25519_keypair, sign_ed25519
from shared.secrets_config import is_dev
from shared.db import utc_now_iso
from shared.ratelimit import install_rate_limit
from shared.deps import get_db
from shared.merkle import MerkleTree



def _load_audit_key() -> tuple[str, str]:
    """Checkpoint-signing key. Production requires AUDIT_SIGNING_KEY_B64 (base64 PKCS8 PEM) so the
    key survives restarts and auditors can pin one public key; development generates an ephemeral one."""
    raw = os.environ.get("AUDIT_SIGNING_KEY_B64", "").strip()
    if raw:
        pem = base64.b64decode(raw).decode("utf-8")
        return pem, ed25519_public_pem(pem)
    if is_dev():
        return generate_ed25519_keypair()
    raise RuntimeError("AUDIT_SIGNING_KEY_B64 is not set. Generate one with scripts/generate_keys.py (checkpoints must be signed by a stable key).")


_AUDIT_PRIV_PEM, _AUDIT_PUB_PEM = _load_audit_key()

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


@router.get("/public-key")
def audit_public_key():
    """The checkpoint-verification key. Auditors should pin this fingerprint out of band."""
    return {"public_key_pem": _AUDIT_PUB_PEM, "sha256_fingerprint": hashlib.sha256(_AUDIT_PUB_PEM.encode()).hexdigest()}


class CommitBatchRequest(BaseModel):
    election_id: str
    batch_id: str
    commitments: List[str]


def commit_batch_internal(election_id: str, batch_id: str, commitments: List[str]) -> dict:
    if not commitments:
        raise ValueError("No commitments to commit")
    tree = MerkleTree(commitments)
    root = tree.root
    sig_payload = f"{election_id}|{batch_id}|{root}|{len(commitments)}".encode("utf-8")
    signature_b64 = sign_ed25519(sig_payload, _AUDIT_PRIV_PEM)
    now = utc_now_iso()
    db = get_db()
    with db.connect("audit", immediate=True) as conn:
        for idx, c in enumerate(commitments):
            conn.execute(
                """INSERT INTO merkle_commitments (id, election_id, batch_id, leaf_index, commitment_hash, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (str(uuid.uuid4()), election_id, batch_id, idx, c, now),
            )
        checkpoint_id = str(uuid.uuid4())
        conn.execute(
            """INSERT INTO merkle_checkpoints (id, election_id, batch_id, merkle_root, leaf_count, signature_b64, auditor_public_key_pem, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (checkpoint_id, election_id, batch_id, root, len(commitments), signature_b64, _AUDIT_PUB_PEM, now),
        )
        conn.execute(
            """INSERT INTO audit_logs (id, service_name, action, resource_id, actor_role, details_json, created_at)
               VALUES (?, 'audit_service', 'merkle_checkpoint_signed', ?, 'system', ?, ?)""",
            (str(uuid.uuid4()), batch_id, json.dumps({"merkle_root": root, "leaf_count": len(commitments)}), now),
        )
    return {"checkpoint_id": checkpoint_id, "merkle_root": root, "leaf_count": len(commitments), "signature_b64": signature_b64}


@router.post("/commit-batch")
def commit_batch(req: CommitBatchRequest):
    try:
        return commit_batch_internal(req.election_id, req.batch_id, req.commitments)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/checkpoints/{election_id}")
def list_checkpoints(election_id: str):
    db = get_db()
    with db.connect("audit") as conn:
        rows = conn.execute(
            "SELECT id, election_id, batch_id, merkle_root, leaf_count, signature_b64, auditor_public_key_pem, created_at FROM merkle_checkpoints WHERE election_id = ? ORDER BY created_at ASC",
            (election_id,),
        ).fetchall()
    return {"election_id": election_id, "checkpoints": [dict(r) for r in rows]}


@router.get("/proof/{commitment_hash}")
def get_inclusion_proof(commitment_hash: str):
    db = get_db()
    with db.connect("audit") as conn:
        leaf = conn.execute("SELECT * FROM merkle_commitments WHERE commitment_hash = ?", (commitment_hash,)).fetchone()
        if not leaf:
            raise HTTPException(status_code=404, detail="Commitment not yet committed to a flushed Merkle batch")
        batch_leaves = conn.execute(
            "SELECT leaf_index, commitment_hash FROM merkle_commitments WHERE batch_id = ? ORDER BY leaf_index ASC",
            (leaf["batch_id"],),
        ).fetchall()
        cp = conn.execute("SELECT * FROM merkle_checkpoints WHERE batch_id = ?", (leaf["batch_id"],)).fetchone()
    commitments = [r["commitment_hash"] for r in batch_leaves]
    tree = MerkleTree(commitments)
    proof = tree.get_proof(leaf["leaf_index"])
    return {
        "election_id": leaf["election_id"],
        "batch_id": leaf["batch_id"],
        "leaf_index": leaf["leaf_index"],
        "commitment_hash": commitment_hash,
        "merkle_root": cp["merkle_root"],
        "signature_b64": cp["signature_b64"],
        "auditor_public_key_pem": cp["auditor_public_key_pem"],
        "proof": proof,
        "note": "Proves ballot inclusion in committed log; does not reveal candidate choice or constitute E2E ZKP tally proof.",
    }


@router.get("/export/{election_id}")
def export_integrity_bundle(election_id: str):
    db = get_db()
    with db.connect("audit") as conn:
        checkpoints = [dict(r) for r in conn.execute("SELECT * FROM merkle_checkpoints WHERE election_id = ? ORDER BY created_at ASC", (election_id,)).fetchall()]
        commitments = [dict(r) for r in conn.execute("SELECT * FROM merkle_commitments WHERE election_id = ? ORDER BY batch_id, leaf_index ASC", (election_id,)).fetchall()]
    with db.connect("ballot") as conn:
        ballots = [dict(r) for r in conn.execute("SELECT id, election_id, batch_id, nullifier_hash, commitment_hash, submitted_at_bucket FROM anonymous_ballots WHERE election_id = ?", (election_id,)).fetchall()]
    return {
        "election_id": election_id,
        "exported_at": utc_now_iso(),
        "verification_scope": "ballot_inclusion_and_log_integrity_only",
        "checkpoints": checkpoints,
        "commitments": commitments,
        "anonymous_ballot_manifest": ballots,
    }


app = FastAPI(title="AmanatVote Audit Service")
install_rate_limit(app)
app.include_router(router)
