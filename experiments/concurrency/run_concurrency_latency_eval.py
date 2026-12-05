#!/usr/bin/env python3
"""
Experiment 3: Latency (P50/P95) & Concurrent Double-Vote Race Condition Benchmark.
Runs live against the real AmanatVote FastAPI services + isolated SQLite schemas.
"""
from __future__ import annotations

import os
os.environ.setdefault("AMANATVOTE_ENV", "development")
os.environ.setdefault("AMANATVOTE_RATE_LIMIT", "off")

import concurrent.futures
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from gateway import app
from shared import crypto
from shared.accounts import create_account
from shared.deps import get_db, reset_db_singleton


def run_benchmark(n_ballots: int = 30, race_threads: int = 10) -> dict:
    if True:
        reset_db_singleton()
        client = TestClient(app)

        # Admin setup
        create_account(get_db(), email="bench_admin@campus.edu", password="BenchPassword!1", role="admin", full_name="Bench Admin")
        atok = client.post("/api/v1/identity/login", json={"email": "bench_admin@campus.edu", "password": "BenchPassword!1"}).json()["access_token"]
        ah = {"Authorization": f"Bearer {atok}"}

        elec_id = client.post("/api/v1/tally/elections", headers=ah, json={"title": "Benchmark Election", "batch_size": 10}).json()["election_id"]
        c1 = client.post(f"/api/v1/tally/elections/{elec_id}/candidates", headers=ah, json={"name": "Opt A"}).json()["candidate_id"]
        client.post(f"/api/v1/tally/elections/{elec_id}/open", headers=ah)

        pk = client.get(f"/api/v1/credentials/public-key/{elec_id}").json()
        n, e = int(pk["n_hex"], 16), int(pk["e"])

        # Prepare credentials & measure token verification + ballot submission latencies
        verify_latencies_ms = []
        submit_latencies_ms = []
        race_payload = None

        for i in range(n_ballots):
            reg = client.post("/api/v1/identity/register", json={
                "email": f"v{i}@campus.edu", "password": "BenchPassword!1", "full_name": f"Voter {i}", "student_or_voter_code": f"BV-{i}", "role": "voter"
            }).json()
            vtok = client.post("/api/v1/identity/login", json={"email": f"v{i}@campus.edu", "password": "BenchPassword!1"}).json()["access_token"]
            vh = {"Authorization": f"Bearer {vtok}"}
            vid = reg["voter_id"]
            client.post(f"/api/v1/tally/elections/{elec_id}/eligibility", headers=ah, json={"voter_id": vid})
            client.post("/api/v1/identity/fallback/approve", headers=ah, json={"voter_id": vid, "reason": "Benchmark harness"})

            serial = crypto.generate_token_serial()
            m_int = crypto.hash_credential_message(elec_id, serial, n)
            blinded_m, r_fac = crypto.blind_message(m_int, e, n)
            blind_sig = int(client.post("/api/v1/credentials/issue-blind", headers=vh, json={"election_id": elec_id, "blinded_message_hex": format(blinded_m, "x")}).json()["blind_signature_hex"], 16)
            unblinded_sig = crypto.unblind_signature(blind_sig, r_fac, n)

            t0 = time.perf_counter()
            ok = crypto.verify_unblinded_signature(elec_id, serial, unblinded_sig, e, n)
            verify_latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            assert ok

            payload = {"election_id": elec_id, "token_serial": serial, "unblinded_signature_hex": format(unblinded_sig, "x"), "candidate_id": c1}
            if i == n_ballots - 1:
                race_payload = payload
            else:
                t1 = time.perf_counter()
                resp = client.post("/api/v1/ballots/submit", json=payload)
                submit_latencies_ms.append((time.perf_counter() - t1) * 1000.0)
                assert resp.status_code == 200

        # Concurrent duplicate-vote race test
        def fire(_):
            return client.post("/api/v1/ballots/submit", json=race_payload).status_code

        with concurrent.futures.ThreadPoolExecutor(max_workers=race_threads) as ex:
            statuses = list(ex.map(fire, range(race_threads)))

        # Export sample audit bundle for standalone auditor demo
        client.post(f"/api/v1/tally/elections/{elec_id}/close", headers=ah)
        bundle = client.get(f"/api/v1/audit/export/{elec_id}").json()
        sample_bundle_path = Path(__file__).resolve().parents[1] / "results" / "sample_audit_bundle.json"
        sample_bundle_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")

        return {
            "experiment": "concurrency_and_latency_benchmark",
            "data_source": "live_fastapi_postgresql_benchmark",
            "ballots_submitted": n_ballots - 1,
            "token_verify_latency_ms": {
                "p50": round(float(np.percentile(verify_latencies_ms, 50)), 3),
                "p95": round(float(np.percentile(verify_latencies_ms, 95)), 3),
                "mean": round(float(np.mean(verify_latencies_ms)), 3),
            },
            "ballot_submit_latency_ms": {
                "p50": round(float(np.percentile(submit_latencies_ms, 50)), 3),
                "p95": round(float(np.percentile(submit_latencies_ms, 95)), 3),
                "mean": round(float(np.mean(submit_latencies_ms)), 3),
            },
            "concurrent_duplicate_attack": {
                "parallel_threads": race_threads,
                "accepted_votes": statuses.count(200),
                "rejected_duplicates": statuses.count(409),
                "duplicate_acceptance_rate": round(max(0, statuses.count(200) - 1) / race_threads, 4),
            },
        }


if __name__ == "__main__":
    res = run_benchmark()
    out = Path(__file__).resolve().parents[1] / "results" / "concurrency_latency_results.json"
    out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
