#!/usr/bin/env python3
"""
AmanatVote Standalone Independent Election Auditor Utility.
Verifies:
1. Ed25519 digital signatures on every published Merkle checkpoint.
2. Exact Merkle root recomputation from ordered batch commitments.
3. Ballot inclusion proofs for every commitment in every batch.
4. Detection of modified, deleted, inserted, or reordered commitments.
5. Cross-check against anonymous ballot manifest (uniqueness & completeness).

Note: Verifies ballot inclusion and append-only log integrity; does NOT claim
zero-knowledge end-to-end cryptographic tally decryption correctness.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from shared.crypto import verify_ed25519
from shared.merkle import MerkleTree


def verify_bundle(bundle: dict) -> dict:
    election_id = bundle["election_id"]
    checkpoints = bundle.get("checkpoints", [])
    commitments = bundle.get("commitments", [])
    manifest = bundle.get("anonymous_ballot_manifest", [])

    errors = []
    warnings = []
    by_batch = defaultdict(list)
    for row in commitments:
        by_batch[row["batch_id"]].append(row)

    verified_batches = 0
    verified_proofs = 0

    for cp in checkpoints:
        bid = cp["batch_id"]
        root = cp["merkle_root"]
        leaf_count = int(cp["leaf_count"])
        sig_payload = f"{election_id}|{bid}|{root}|{leaf_count}".encode("utf-8")

        if not verify_ed25519(sig_payload, cp["signature_b64"], cp["auditor_public_key_pem"]):
            errors.append(f"Batch {bid}: Ed25519 checkpoint signature INVALID")
            continue

        batch_rows = sorted(by_batch.get(bid, []), key=lambda x: x["leaf_index"])
        if len(batch_rows) != leaf_count:
            errors.append(f"Batch {bid}: Expected {leaf_count} leaves, found {len(batch_rows)} (deletion/insertion detected)")
            continue

        expected_indices = list(range(leaf_count))
        actual_indices = [int(r["leaf_index"]) for r in batch_rows]
        if actual_indices != expected_indices:
            errors.append(f"Batch {bid}: Non-contiguous leaf indices {actual_indices}")
            continue

        hashes = [r["commitment_hash"] for r in batch_rows]
        tree = MerkleTree(hashes)
        if tree.root != root:
            errors.append(f"Batch {bid}: Recomputed Merkle root {tree.root} != signed root {root} (modification/reordering detected)")
            continue

        for idx, h in enumerate(hashes):
            proof = tree.get_proof(idx)
            if not MerkleTree.verify_proof(h, proof, root):
                errors.append(f"Batch {bid} leaf {idx}: Inclusion proof FAILED")
            else:
                verified_proofs += 1
        verified_batches += 1

    # Cross-check manifest
    committed_set = {r["commitment_hash"] for r in commitments}
    manifest_set = {b["commitment_hash"] for b in manifest}
    nullifiers = [b["nullifier_hash"] for b in manifest]
    if len(nullifiers) != len(set(nullifiers)):
        errors.append("Manifest contains duplicate nullifier hashes")
    missing_from_log = manifest_set - committed_set
    if missing_from_log:
        errors.append(f"{len(missing_from_log)} ballots in manifest missing from committed Merkle log")

    return {
        "election_id": election_id,
        "integrity_passed": len(errors) == 0,
        "checkpoints_total": len(checkpoints),
        "checkpoints_verified": verified_batches,
        "commitments_verified": verified_proofs,
        "manifest_ballots": len(manifest),
        "errors": errors,
        "warnings": warnings,
        "scope_disclaimer": "Verifies ballot inclusion, ordering, and checkpoint authenticity; does not prove ZKP tally correctness.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="AmanatVote Standalone Independent Auditor")
    parser.add_argument("--bundle", required=True, help="Path to exported election integrity JSON bundle")
    parser.add_argument("--out", help="Optional path to write verification report JSON")
    args = parser.parse_args()

    bundle = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
    report = verify_bundle(bundle)
    out_str = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(out_str + "\n", encoding="utf-8")
    print(out_str)
    return 0 if report["integrity_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
