"""Encryption of election private keys at rest (envelope: AES-256-GCM under an HKDF-derived key).

* Blind-signing and tally keys use *separate* key-encryption keys (BLIND_KEY_KEK, TALLY_KEY_KEK),
  so a service that only needs one cannot decrypt the other.
* The election id and purpose are bound as AEAD associated data, so a sealed key cannot be
  swapped between elections or between purposes.
The KEKs live in the environment / a secret manager, never in the database.
"""
from __future__ import annotations

import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

PREFIX = "enc:v1:"
BLIND, TALLY = "blind", "tally"


class KeyVaultError(Exception):
    pass


def _derive(kek: bytes, purpose: str) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=f"amanatvote/key-wrap/{purpose}".encode()).derive(kek)


def seal_pem(pem: str, kek: bytes, purpose: str, election_id: str) -> str:
    nonce = os.urandom(12)
    ct = AESGCM(_derive(kek, purpose)).encrypt(nonce, pem.encode("utf-8"), f"{election_id}|{purpose}".encode())
    return PREFIX + base64.b64encode(nonce + ct).decode("ascii")


def unseal_pem(blob: str, kek: bytes, purpose: str, election_id: str) -> str:
    if not blob.startswith(PREFIX):
        raise KeyVaultError("Election key is stored unencrypted (legacy row). Run scripts/encrypt_election_keys.py.")
    raw = base64.b64decode(blob[len(PREFIX):])
    try:
        return AESGCM(_derive(kek, purpose)).decrypt(raw[:12], raw[12:], f"{election_id}|{purpose}".encode()).decode("utf-8")
    except InvalidTag as exc:
        raise KeyVaultError("Cannot decrypt election key (wrong KEK, wrong election, or tampered data)") from exc
