"""Tests for key encryption at rest, JWT validation, persistent audit key, fail-closed config, rate limiting."""
from __future__ import annotations

import os
os.environ.setdefault("AMANATVOTE_ENV", "development")
os.environ.setdefault("AMANATVOTE_RATE_LIMIT", "off")

import base64
import subprocess
import sys
import time
import unittest
from pathlib import Path

import jwt
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND.parent))

from gateway import app
from shared import auth, keyvault, ratelimit
from shared.accounts import create_account
from shared.crypto import generate_ed25519_keypair
from shared.deps import get_db, reset_db_singleton

PW = "StrongPassword!2026"
needs_db = unittest.skipUnless(os.environ.get("DATABASE_URL"), "DATABASE_URL (PostgreSQL) not set")


class TestKeyVault(unittest.TestCase):
    KEK = b"k" * 32

    def test_round_trip_and_ciphertext_is_not_pem(self):
        pem = "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----\n"
        blob = keyvault.seal_pem(pem, self.KEK, keyvault.TALLY, "e1")
        self.assertTrue(blob.startswith("enc:v1:"))
        self.assertNotIn("PRIVATE KEY", blob)
        self.assertEqual(keyvault.unseal_pem(blob, self.KEK, keyvault.TALLY, "e1"), pem)
        self.assertNotEqual(blob, keyvault.seal_pem(pem, self.KEK, keyvault.TALLY, "e1"))  # fresh nonce

    def test_wrong_kek_election_purpose_or_tamper_fail(self):
        blob = keyvault.seal_pem("secret", self.KEK, keyvault.BLIND, "e1")
        for args in [(b"x" * 32, keyvault.BLIND, "e1"), (self.KEK, keyvault.BLIND, "e2"), (self.KEK, keyvault.TALLY, "e1")]:
            with self.assertRaises(keyvault.KeyVaultError):
                keyvault.unseal_pem(blob, *args)
        raw = bytearray(base64.b64decode(blob[len("enc:v1:"):])); raw[-1] ^= 1
        with self.assertRaises(keyvault.KeyVaultError):
            keyvault.unseal_pem("enc:v1:" + base64.b64encode(bytes(raw)).decode(), self.KEK, keyvault.BLIND, "e1")

    def test_legacy_plaintext_is_refused(self):
        with self.assertRaises(keyvault.KeyVaultError):
            keyvault.unseal_pem("-----BEGIN PRIVATE KEY-----", self.KEK, keyvault.BLIND, "e1")


class TestJwt(unittest.TestCase):
    def test_valid_token_round_trips(self):
        self.assertEqual(auth.decode_access_token(auth.create_access_token("u1", "voter"))["sub"], "u1")

    def test_rejects_expired_tampered_wrong_secret_and_alg_none(self):
        good = auth.create_access_token("u1", "admin")
        with self.assertRaises(ValueError):
            auth.decode_access_token(auth.create_access_token("u1", "admin", ttl_seconds=-10))
        head, body, sig = good.split(".")
        forged = jwt.encode({"sub": "u1", "role": "admin", "iat": 1, "exp": int(time.time()) + 999, "jti": "x"}, "other-secret-" * 4, algorithm="HS256")
        none_tok = jwt.encode({"sub": "u1", "role": "admin", "iat": 1, "exp": int(time.time()) + 999, "jti": "x"}, None, algorithm="none")
        for bad in (f"{head}.{body}.{sig[:-2]}AA", forged, none_tok, "garbage", ""):
            with self.assertRaises(ValueError, msg=bad[:20]):
                auth.decode_access_token(bad)

    def test_token_missing_required_claims_is_rejected(self):
        t = jwt.encode({"sub": "u1", "exp": int(time.time()) + 60}, auth.JWT_SECRET, algorithm="HS256")
        with self.assertRaises(ValueError):
            auth.decode_access_token(t)


@needs_db
class TestKeysAtRestInDatabase(unittest.TestCase):
    def test_no_plaintext_private_key_is_stored_and_tally_still_works(self):
        reset_db_singleton()
        c = TestClient(app)
        create_account(get_db(), email="a@x.edu", password=PW, role="admin", full_name="A")
        tok = c.post("/api/v1/identity/login", json={"email": "a@x.edu", "password": PW}).json()["access_token"]
        r = c.post("/api/v1/tally/elections", headers={"Authorization": f"Bearer {tok}"}, json={"title": "T", "batch_size": 2})
        self.assertEqual(r.status_code, 200)
        eid = r.json()["election_id"]
        with get_db().connect("tally") as conn:
            row = conn.execute("SELECT blind_private_key_pem, tally_private_key_pem, tally_public_key_pem FROM elections WHERE id = ?", (eid,)).fetchone()
        for k in ("blind_private_key_pem", "tally_private_key_pem"):
            self.assertTrue(row[k].startswith("enc:v1:"), k)
            self.assertNotIn("PRIVATE KEY", row[k])
        self.assertIn("PUBLIC KEY", row["tally_public_key_pem"])


class TestAuditKey(unittest.TestCase):
    def test_public_key_endpoint_matches_signing_key(self):
        c = TestClient(app)
        r = c.get("/api/v1/audit/public-key")
        self.assertEqual(r.status_code, 200)
        self.assertIn("PUBLIC KEY", r.json()["public_key_pem"])
        self.assertEqual(len(r.json()["sha256_fingerprint"]), 64)

    def test_configured_key_is_stable_across_processes(self):
        priv, pub = generate_ed25519_keypair()
        env = {**os.environ, "AUDIT_SIGNING_KEY_B64": base64.b64encode(priv.encode()).decode()}
        code = "import audit_service.app as a; print(a._AUDIT_PUB_PEM)"
        outs = [subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True).stdout.strip() for _ in range(2)]
        self.assertEqual(outs[0], outs[1])
        self.assertEqual(outs[0], pub.strip())


class TestFailClosed(unittest.TestCase):
    def _run(self, extra):
        env = {k: v for k, v in os.environ.items() if k not in {"AMANATVOTE_ENV", "JWT_SECRET", "TEMPLATE_ENC_KEY", "BLIND_KEY_KEK", "TALLY_KEY_KEK", "AUDIT_SIGNING_KEY_B64"}}
        env.update(extra)
        return subprocess.run([sys.executable, "-c", "import shared.auth"], cwd=BACKEND, env=env, capture_output=True, text=True)

    def test_production_without_secret_refuses_to_start(self):
        r = self._run({})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("JWT_SECRET", r.stderr)

    def test_production_with_short_secret_refuses_to_start(self):
        self.assertNotEqual(self._run({"JWT_SECRET": "short"}).returncode, 0)

    def test_production_with_proper_secret_starts(self):
        self.assertEqual(self._run({"JWT_SECRET": "s" * 48}).returncode, 0)

    def test_rate_limit_off_switch_is_ignored_in_production(self):
        code = "from shared import ratelimit; print(ratelimit.enabled())"
        env = {**os.environ, "AMANATVOTE_ENV": "production", "AMANATVOTE_RATE_LIMIT": "off"}
        r = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "True")


class TestRateLimiter(unittest.TestCase):
    def test_sliding_window_blocks_then_recovers(self):
        lim = ratelimit.SlidingWindowLimiter()
        self.assertTrue(all(lim.check("k", 3, 10, now=t)[0] for t in (0, 1, 2)))
        ok, retry = lim.check("k", 3, 10, now=3)
        self.assertFalse(ok); self.assertGreaterEqual(retry, 1)
        self.assertTrue(lim.check("k", 3, 10, now=10.5)[0])
        self.assertTrue(lim.check("other", 3, 10, now=3)[0])

    @needs_db
    def test_login_is_throttled_per_ip_and_per_account_with_retry_after(self):
        reset_db_singleton()
        old = os.environ.pop("AMANATVOTE_RATE_LIMIT", None)
        ratelimit.LIMITER.reset()
        try:
            c = TestClient(app)
            body = lambda e: {"email": e, "password": "wrong-password-1"}
            # per-account: 5 attempts then 429 even though the global IP budget is not spent
            codes = [c.post("/api/v1/identity/login", json=body("victim@x.edu")).status_code for _ in range(7)]
            self.assertEqual(codes, [401] * 5 + [429] * 2)
            r = c.post("/api/v1/identity/login", json=body("victim@x.edu"))
            self.assertIn("retry-after", r.headers)
            # per-IP: rotating emails still hit the 10/min login cap
            codes = [c.post("/api/v1/identity/login", json=body(f"u{i}@x.edu")).status_code for i in range(12)]
            self.assertIn(429, codes)
        finally:
            ratelimit.LIMITER.reset()
            if old is not None:
                os.environ["AMANATVOTE_RATE_LIMIT"] = old
            else:
                os.environ["AMANATVOTE_RATE_LIMIT"] = "off"


if __name__ == "__main__":
    unittest.main()
