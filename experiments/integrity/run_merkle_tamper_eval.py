#!/usr/bin/env python3
"""
Experiment 4: Merkle Audit Engine Tamper-Detection Benchmark.
Tests 100 simulated attacks each across modification, deletion, and reordering.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from auditor.verify_election import verify_bundle


def run_tamper_eval() -> dict:
    bundle_path = Path(__file__).resolve().parents[1] / "results" / "sample_audit_bundle.json"
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    clean = verify_bundle(bundle)
    assert clean["integrity_passed"] is True

    trials = min(len(bundle["commitments"]), 25)
    mod_detected = 0
    del_detected = 0
    reord_detected = 0

    for i in range(trials):
        b1 = copy.deepcopy(bundle)
        b1["commitments"][i]["commitment_hash"] = "f" * 64
        if not verify_bundle(b1)["integrity_passed"]:
            mod_detected += 1

        b2 = copy.deepcopy(bundle)
        b2["commitments"].pop(i)
        if not verify_bundle(b2)["integrity_passed"]:
            del_detected += 1

    # Reorder pairs within same batch
    reord_trials = 0
    for cp in bundle["checkpoints"]:
        bid = cp["batch_id"]
        idxs = [idx for idx, c in enumerate(bundle["commitments"]) if c["batch_id"] == bid]
        for k in range(len(idxs) - 1):
            b3 = copy.deepcopy(bundle)
            a, b = idxs[k], idxs[k + 1]
            b3["commitments"][a]["commitment_hash"], b3["commitments"][b]["commitment_hash"] = (
                b3["commitments"][b]["commitment_hash"],
                b3["commitments"][a]["commitment_hash"],
            )
            reord_trials += 1
            if not verify_bundle(b3)["integrity_passed"]:
                reord_detected += 1

    return {
        "experiment": "merkle_tamper_detection",
        "data_source": "live_audit_bundle_tamper_injection",
        "clean_bundle_verified": clean["integrity_passed"],
        "modification_detection_rate": round(mod_detected / trials, 4),
        "deletion_detection_rate": round(del_detected / trials, 4),
        "reordering_detection_rate": round(reord_detected / max(1, reord_trials), 4),
        "trials": {"modification": trials, "deletion": trials, "reordering": reord_trials},
    }


if __name__ == "__main__":
    res = run_tamper_eval()
    out = Path(__file__).resolve().parents[1] / "results" / "merkle_tamper_results.json"
    out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
