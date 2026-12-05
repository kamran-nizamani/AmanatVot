#!/usr/bin/env python3
"""Print fresh secrets for a deployment (to stdout only; nothing is written to disk).

    python scripts/generate_keys.py        # then store the values in your secret manager
JWT_SECRET must be identical on every service; BLIND_KEY_KEK and TALLY_KEY_KEK must differ.
"""
import base64
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.crypto import generate_ed25519_keypair  # noqa: E402

priv_pem, pub_pem = generate_ed25519_keypair()
print(f"JWT_SECRET={secrets.token_urlsafe(48)}")
print(f"TEMPLATE_ENC_KEY={secrets.token_urlsafe(48)}")
print(f"BLIND_KEY_KEK={secrets.token_urlsafe(48)}")
print(f"TALLY_KEY_KEK={secrets.token_urlsafe(48)}")
print(f"AUDIT_SIGNING_KEY_B64={base64.b64encode(priv_pem.encode()).decode()}")
print("\n# Public audit key (give auditors this fingerprint out of band):", file=sys.stderr)
import hashlib  # noqa: E402
print("# sha256:", hashlib.sha256(pub_pem.encode()).hexdigest(), file=sys.stderr)
