#!/usr/bin/env python3
"""One-off migration: encrypt election private keys that were stored as plaintext PEM.

    DATABASE_URL=... BLIND_KEY_KEK=... TALLY_KEY_KEK=... python scripts/encrypt_election_keys.py
Idempotent: rows already starting with 'enc:v1:' are skipped.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.db import PgDBManager  # noqa: E402
from shared.keyvault import BLIND, PREFIX, TALLY, seal_pem  # noqa: E402
from shared.secrets_config import require_secret  # noqa: E402

blind_kek, tally_kek = require_secret("BLIND_KEY_KEK"), require_secret("TALLY_KEY_KEK")
db, changed = PgDBManager(), 0
with db.connect("tally") as conn:
    for row in conn.execute("SELECT id, blind_private_key_pem, tally_private_key_pem FROM elections").fetchall():
        b, t = row["blind_private_key_pem"], row["tally_private_key_pem"]
        if not b.startswith(PREFIX) or not t.startswith(PREFIX):
            conn.execute(
                "UPDATE elections SET blind_private_key_pem = ?, tally_private_key_pem = ? WHERE id = ?",
                (b if b.startswith(PREFIX) else seal_pem(b, blind_kek, BLIND, row["id"]),
                 t if t.startswith(PREFIX) else seal_pem(t, tally_kek, TALLY, row["id"]), row["id"]),
            )
            changed += 1
print(f"encrypted keys for {changed} election(s)")
