"""End-to-end integration tests for all 5 AmanatVote services & standalone auditor."""
from __future__ import annotations

import concurrent.futures
import copy
import sys
import os
import unittest
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from auditor.verify_election import verify_bundle
from gateway import app
from shared import biometrics, crypto
from shared.deps import reset_db_singleton
from shared.merkle import MerkleTree


def make_synthetic_live_face(seed: int, shift_px: int = 0) -> str:
    rng = np.random.default_rng(seed)
    img = np.full((160, 160, 3), 90, dtype=np.uint8)
    # Distinct facial geometry per seed
    cx = 80 + shift_px + int(rng.integers(-4, 5))
    cy = 80 + int(rng.integers(-4, 5))
    skin = (int(rng.integers(120, 165)), int(rng.integers(150, 195)), int(rng.integers(185, 230)))
    cv2.ellipse(img, (cx, cy), (48, 60), 0, 0, 360, skin, -1)
    cv2.circle(img, (cx - 18, cy - 12), 7, (30, 30, 35), -1)
    cv2.circle(img, (cx + 18, cy - 12), 7, (30, 30, 35), -1)
    cv2.ellipse(img, (cx, cy + 20), (18, 7), 0, 0, 180, (60, 75, 165), 3)
    # Natural fine skin texture (non-periodic)
    noise = rng.normal(0, 14, img.shape).astype(np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return biometrics.encode_image_b64(img)


def make_screen_replay_spoof(seed: int) -> str:
    # Strong periodic Moire grid + bright specular glare + static frame
    rng = np.random.default_rng(seed)
    img = np.full((160, 160, 3), 120, dtype=np.uint8)
    cv2.circle(img, (80, 80), 50, (140, 160, 190), -1)
    yy, xx = np.meshgrid(np.arange(160), np.arange(160), indexing="ij")
    moire = (35.0 * np.sin(2 * np.pi * xx / 4.0) * np.sin(2 * np.pi * yy / 4.0)).astype(np.int16)
    img = np.clip(img.astype(np.int16) + moire[:, :, None], 0, 255).astype(np.uint8)
    img[10:65, 10:90] = 252  # Specular glare region
    return biometrics.encode_image_b64(img)


class TestAmanatVoteEndToEnd(unittest.TestCase):
    def setUp(self):
        if not os.environ.get("DATABASE_URL"):
            self.skipTest("DATABASE_URL (PostgreSQL) not set")
        reset_db_singleton()
        self.client = TestClient(app)

    def tearDown(self):
        pass

    def _register_and_login(self, email: str, role: str, code: str):
        r = self.client.post("/api/v1/identity/register", json={
            "email": email, "password": "StrongPassword!2026", "full_name": f"User {code}", "student_or_voter_code": code, "role": role
        })
        self.assertEqual(r.status_code, 200, r.text)
        reg = r.json()
        l = self.client.post("/api/v1/identity/login", json={"email": email, "password": "StrongPassword!2026"})
        self.assertEqual(l.status_code, 200, l.text)
        return reg, l.json()["access_token"]

    def test_full_privacy_preserving_election_and_audit(self):
        # 1. Admin creates election & 2 candidates
        _, admin_tok = self._register_and_login("admin@campus.edu", "admin", "ADM-1")
        ah = {"Authorization": f"Bearer {admin_tok}"}

        e_resp = self.client.post("/api/v1/tally/elections", headers=ah, json={"title": "Campus Senate 2026", "batch_size": 2})
        self.assertEqual(e_resp.status_code, 200)
        elec_id = e_resp.json()["election_id"]

        c1 = self.client.post(f"/api/v1/tally/elections/{elec_id}/candidates", headers=ah, json={"name": "Candidate Alpha"}).json()["candidate_id"]
        c2 = self.client.post(f"/api/v1/tally/elections/{elec_id}/candidates", headers=ah, json={"name": "Candidate Beta"}).json()["candidate_id"]
        self.assertEqual(self.client.post(f"/api/v1/tally/elections/{elec_id}/open", headers=ah).status_code, 200)

        # Fetch election blind RSA public key
        pk = self.client.get(f"/api/v1/credentials/public-key/{elec_id}").json()
        n = int(pk["n_hex"], 16)
        e = int(pk["e"])

        # 2. Register 3 voters (2 biometric + 1 accessible manual fallback)
        receipts = []
        votes_plan = [("v1@campus.edu", "V-01", 101, c1, False), ("v2@campus.edu", "V-02", 202, c1, False), ("v3@campus.edu", "V-03", 303, c2, True)]

        for email, code, seed, chosen_cand, use_fallback in votes_plan:
            reg, vtok = self._register_and_login(email, "voter", code)
            vid = reg["voter_id"]
            vh = {"Authorization": f"Bearer {vtok}"}
            self.assertEqual(self.client.post(f"/api/v1/tally/elections/{elec_id}/eligibility", headers=ah, json={"voter_id": vid}).status_code, 200)

            if not use_fallback:
                f1 = make_synthetic_live_face(seed, shift_px=0)
                f2 = make_synthetic_live_face(seed, shift_px=2)
                self.assertEqual(self.client.post("/api/v1/identity/enroll-face", headers=vh, json={"image_b64": f1, "second_frame_b64": f2}).status_code, 200)

                # Verify spoof is rejected
                spoof = make_screen_replay_spoof(seed)
                sr = self.client.post("/api/v1/identity/verify-face", headers=vh, json={"image_b64": spoof, "second_frame_b64": spoof})
                self.assertEqual(sr.status_code, 403)

                # Verify live face accepted
                vr = self.client.post("/api/v1/identity/verify-face", headers=vh, json={"image_b64": f1, "second_frame_b64": f2})
                self.assertEqual(vr.status_code, 200, vr.text)
            else:
                self.assertEqual(self.client.post("/api/v1/identity/fallback/request", headers=vh, json={"reason": "Visual accessibility accommodation"}).status_code, 200)
                self.assertEqual(self.client.post("/api/v1/identity/fallback/approve", headers=ah, json={"voter_id": vid}).status_code, 200)

            # 3. Client-side blind token generation & blind signing
            serial = crypto.generate_token_serial()
            m_int = crypto.hash_credential_message(elec_id, serial, n)
            blinded_m, r_factor = crypto.blind_message(m_int, e, n)

            iss = self.client.post("/api/v1/credentials/issue-blind", headers=vh, json={"election_id": elec_id, "blinded_message_hex": format(blinded_m, "x")})
            self.assertEqual(iss.status_code, 200, iss.text)

            # Second issuance must fail (409)
            iss2 = self.client.post("/api/v1/credentials/issue-blind", headers=vh, json={"election_id": elec_id, "blinded_message_hex": format(blinded_m, "x")})
            self.assertEqual(iss2.status_code, 409)

            blind_sig = int(iss.json()["blind_signature_hex"], 16)
            unblinded_sig = crypto.unblind_signature(blind_sig, r_factor, n)

            # 4. Identity header must be rejected on Ballot Service
            bad_sub = self.client.post("/api/v1/ballots/submit", headers=vh, json={
                "election_id": elec_id, "token_serial": serial, "unblinded_signature_hex": format(unblinded_sig, "x"), "candidate_id": chosen_cand
            })
            self.assertEqual(bad_sub.status_code, 400)

            # 5. Concurrent double-vote race test on first voter's anonymous credential
            payload = {"election_id": elec_id, "token_serial": serial, "unblinded_signature_hex": format(unblinded_sig, "x"), "candidate_id": chosen_cand}
            if code == "V-01":
                def cast():
                    return self.client.post("/api/v1/ballots/submit", json=payload)
                with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
                    resps = list(ex.map(lambda _: cast(), range(6)))
                statuses = [resp.status_code for resp in resps]
                self.assertEqual(statuses.count(200), 1, f"Expected exactly 1 accepted vote, got {statuses}")
                self.assertEqual(statuses.count(409), 5, f"Expected 5 rejected duplicates, got {statuses}")
                ok_resp = [resp for resp in resps if resp.status_code == 200][0]
                receipts.append(ok_resp.json()["receipt_commitment"])
            else:
                ok_resp = self.client.post("/api/v1/ballots/submit", json=payload)
                self.assertEqual(ok_resp.status_code, 200, ok_resp.text)
                receipts.append(ok_resp.json()["receipt_commitment"])

        # 6. Close election (auto-flushes remaining batch) & Tally
        self.assertEqual(self.client.post(f"/api/v1/tally/elections/{elec_id}/close", headers=ah).status_code, 200)
        t_resp = self.client.post(f"/api/v1/tally/elections/{elec_id}/tally", headers=ah)
        self.assertEqual(t_resp.status_code, 200, t_resp.text)
        tally = t_resp.json()
        self.assertEqual(tally["total_ballots_decrypted"], 3)
        res_map = {r["candidate_id"]: r["votes"] for r in tally["results"]}
        self.assertEqual(res_map[c1], 2)
        self.assertEqual(res_map[c2], 1)

        # 7. Verify Merkle inclusion proof for every receipt
        for rcpt in receipts:
            pr = self.client.get(f"/api/v1/audit/proof/{rcpt}")
            self.assertEqual(pr.status_code, 200, pr.text)
            pdata = pr.json()
            self.assertTrue(MerkleTree.verify_proof(rcpt, pdata["proof"], pdata["merkle_root"]))

        # 8. Standalone Auditor verification + tamper detection (modify, delete, reorder)
        bundle = self.client.get(f"/api/v1/audit/export/{elec_id}").json()
        clean_report = verify_bundle(bundle)
        self.assertTrue(clean_report["integrity_passed"], clean_report)
        self.assertEqual(clean_report["commitments_verified"], 3)

        # Tamper 1: Modify commitment
        b_mod = copy.deepcopy(bundle)
        b_mod["commitments"][0]["commitment_hash"] = "0" * 64
        self.assertFalse(verify_bundle(b_mod)["integrity_passed"])

        # Tamper 2: Delete commitment
        b_del = copy.deepcopy(bundle)
        b_del["commitments"].pop(0)
        self.assertFalse(verify_bundle(b_del)["integrity_passed"])

        # Tamper 3: Reorder commitments in batch of size 2
        b_reord = copy.deepcopy(bundle)
        b0_id = b_reord["checkpoints"][0]["batch_id"]
        b0_items = [c for c in b_reord["commitments"] if c["batch_id"] == b0_id]
        if len(b0_items) >= 2:
            b0_items[0]["commitment_hash"], b0_items[1]["commitment_hash"] = b0_items[1]["commitment_hash"], b0_items[0]["commitment_hash"]
            self.assertFalse(verify_bundle(b_reord)["integrity_passed"])


if __name__ == "__main__":
    unittest.main()


class TestPostgresRoleIsolation(unittest.TestCase):
    """Each service role must only hold the grants its schema needs."""

    def setUp(self):
        if not os.environ.get("DATABASE_URL"):
            self.skipTest("DATABASE_URL (PostgreSQL) not set")
        self.db = reset_db_singleton()

    def _denied(self, schema, sql):
        import psycopg
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            with self.db.connect(schema) as conn:
                conn.execute(sql)

    def test_ballot_role_cannot_read_identity_or_rewrite_ballots(self):
        self._denied("ballot", "SELECT * FROM identity_schema.users")
        self._denied("ballot", "UPDATE anonymous_ballots SET encrypted_ballot = 'x'")
        self._denied("ballot", "DELETE FROM spent_nullifiers")

    def test_audit_log_is_append_only(self):
        self._denied("audit", "DELETE FROM audit_logs")
        self._denied("audit", "UPDATE merkle_checkpoints SET merkle_root = 'x'")

    def test_ballot_tables_have_no_voter_identifier(self):
        with self.db.connect("ballot") as conn:
            cols = conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = 'ballot_schema'"
            ).fetchall()
        names = {c["column_name"] for c in cols}
        self.assertFalse({n for n in names if "voter" in n or "email" in n or "face" in n})


class TestConcurrentBatching(unittest.TestCase):
    """Distinct valid ballots submitted in parallel must all be accepted and every one
    must end up under exactly one signed Merkle checkpoint (no lost / double-batched ballots)."""

    N_VOTERS = 30
    BATCH_SIZE = 5

    def setUp(self):
        if not os.environ.get("DATABASE_URL"):
            self.skipTest("DATABASE_URL (PostgreSQL) not set")
        reset_db_singleton()
        self.client = TestClient(app)

    def test_parallel_distinct_ballots_are_all_committed_once(self):
        c = self.client
        c.post("/api/v1/identity/register", json={"email": "adm@x.edu", "password": "StrongPassword!2026", "full_name": "A", "student_or_voter_code": "ADM", "role": "admin"})
        ah = {"Authorization": "Bearer " + c.post("/api/v1/identity/login", json={"email": "adm@x.edu", "password": "StrongPassword!2026"}).json()["access_token"]}
        eid = c.post("/api/v1/tally/elections", headers=ah, json={"title": "Stress", "batch_size": self.BATCH_SIZE}).json()["election_id"]
        cand = c.post(f"/api/v1/tally/elections/{eid}/candidates", headers=ah, json={"name": "A"}).json()["candidate_id"]
        c.post(f"/api/v1/tally/elections/{eid}/open", headers=ah)
        pk = c.get(f"/api/v1/credentials/public-key/{eid}").json()
        n, e = int(pk["n_hex"], 16), int(pk["e"])

        payloads = []
        for i in range(self.N_VOTERS):
            reg = c.post("/api/v1/identity/register", json={"email": f"s{i}@x.edu", "password": "StrongPassword!2026", "full_name": f"S{i}", "student_or_voter_code": f"S-{i}", "role": "voter"}).json()
            vh = {"Authorization": "Bearer " + c.post("/api/v1/identity/login", json={"email": f"s{i}@x.edu", "password": "StrongPassword!2026"}).json()["access_token"]}
            c.post(f"/api/v1/tally/elections/{eid}/eligibility", headers=ah, json={"voter_id": reg["voter_id"]})
            c.post("/api/v1/identity/fallback/approve", headers=ah, json={"voter_id": reg["voter_id"], "reason": "stress"})
            serial = crypto.generate_token_serial()
            blinded, r = crypto.blind_message(crypto.hash_credential_message(eid, serial, n), e, n)
            bs = int(c.post("/api/v1/credentials/issue-blind", headers=vh, json={"election_id": eid, "blinded_message_hex": format(blinded, "x")}).json()["blind_signature_hex"], 16)
            sig = crypto.unblind_signature(bs, r, n)
            payloads.append({"election_id": eid, "token_serial": serial, "unblinded_signature_hex": format(sig, "x"), "candidate_id": cand})

        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            codes = list(ex.map(lambda p: c.post("/api/v1/ballots/submit", json=p).status_code, payloads))
        self.assertEqual(codes.count(200), self.N_VOTERS, codes)

        c.post(f"/api/v1/ballots/batches/flush/{eid}")  # seal any partial batch
        from shared.deps import get_db
        db = get_db()
        with db.connect("ballot") as conn:
            ballots = {r["commitment_hash"] for r in conn.execute("SELECT commitment_hash FROM anonymous_ballots WHERE election_id = ?", (eid,)).fetchall()}
            seqs = [r["batch_sequence"] for r in conn.execute("SELECT batch_sequence FROM ballot_batches WHERE election_id = ?", (eid,)).fetchall()]
            counted = conn.execute("SELECT COALESCE(SUM(ballot_count),0) AS s FROM ballot_batches WHERE election_id = ?", (eid,)).fetchone()["s"]
        with db.connect("audit") as conn:
            leaves = [r["commitment_hash"] for r in conn.execute("SELECT commitment_hash FROM merkle_commitments WHERE election_id = ?", (eid,)).fetchall()]
        self.assertEqual(len(ballots), self.N_VOTERS)
        self.assertEqual(len(set(seqs)), len(seqs))
        self.assertEqual(int(counted), self.N_VOTERS)
        self.assertEqual(len(leaves), self.N_VOTERS)
        self.assertEqual(set(leaves), ballots)


class TestLockoutAndStatus(unittest.TestCase):
    def setUp(self):
        if not os.environ.get("DATABASE_URL"):
            self.skipTest("DATABASE_URL (PostgreSQL) not set")
        reset_db_singleton()
        self.c = TestClient(app)

    def _login(self, email, role, code):
        r = self.c.post("/api/v1/identity/register", json={"email": email, "password": "StrongPassword!2026", "full_name": code, "student_or_voter_code": code, "role": role}).json()
        tok = self.c.post("/api/v1/identity/login", json={"email": email, "password": "StrongPassword!2026"}).json()["access_token"]
        return r, {"Authorization": f"Bearer {tok}"}

    def test_lockout_after_repeated_failures_then_fallback_unlocks(self):
        _, ah = self._login("a@x.edu", "admin", "A")
        reg, vh = self._login("v@x.edu", "voter", "V")
        f1, f2 = make_synthetic_live_face(7), make_synthetic_live_face(7, shift_px=2)
        self.assertEqual(self.c.post("/api/v1/identity/enroll-face", headers=vh, json={"image_b64": f1, "second_frame_b64": f2}).status_code, 200)
        spoof = make_screen_replay_spoof(7)
        codes = [self.c.post("/api/v1/identity/verify-face", headers=vh, json={"image_b64": spoof, "second_frame_b64": spoof}).status_code for _ in range(6)]
        self.assertEqual(codes, [403] * 5 + [429])
        me = self.c.get("/api/v1/identity/me", headers=vh).json()
        self.assertFalse(me["biometric_verified"])
        self.assertIsNotNone(me["locked_until"])
        # accessible fallback clears the lock
        self.c.post("/api/v1/identity/fallback/request", headers=vh, json={"reason": "camera unavailable"})
        self.assertTrue(self.c.get("/api/v1/identity/me", headers=vh).json()["fallback_requested"])
        roster = self.c.get("/api/v1/identity/voters", headers=ah).json()["voters"]
        self.assertTrue(roster[0]["fallback_requested"])
        self.c.post("/api/v1/identity/fallback/approve", headers=ah, json={"voter_id": reg["voter_id"]})
        me = self.c.get("/api/v1/identity/me", headers=vh).json()
        self.assertTrue(me["fallback_approved"])
        self.assertIsNone(me["locked_until"])

    def test_voter_roster_is_admin_only(self):
        _, vh = self._login("v2@x.edu", "voter", "V2")
        self.assertEqual(self.c.get("/api/v1/identity/voters", headers=vh).status_code, 403)
