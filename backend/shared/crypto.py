"""Audited cryptographic primitives for AmanatVote using Python cryptography."""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import secrets
from typing import Dict, Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BLIND_DOMAIN = b"AMANATVOTE_BLIND_CRED_V1|"
NULLIFIER_DOMAIN = b"AMANATVOTE_NULLIFIER_V1|"
COMMITMENT_DOMAIN = b"AMANATVOTE_BALLOT_COMMIT_V1|"


def generate_blind_rsa_keypair(key_size: int = 2048) -> Tuple[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv_pem, pub_pem


def load_rsa_public_numbers(pub_pem: str) -> Tuple[int, int]:
    pub = serialization.load_pem_public_key(pub_pem.encode("utf-8"))
    nums = pub.public_numbers()
    return nums.n, nums.e


def load_rsa_private_numbers(priv_pem: str) -> Tuple[int, int, int]:
    priv = serialization.load_pem_private_key(priv_pem.encode("utf-8"), password=None)
    pnums = priv.private_numbers()
    pubnums = priv.public_key().public_numbers()
    return pubnums.n, pubnums.e, pnums.d


def hash_credential_message(election_id: str, token_serial: str, n: int) -> int:
    target_bytes = (n.bit_length() - 8) // 8
    seed = BLIND_DOMAIN + election_id.encode("utf-8") + b"|" + token_serial.encode("utf-8")
    buf = bytearray()
    counter = 0
    while len(buf) < target_bytes:
        buf.extend(hashlib.sha256(seed + counter.to_bytes(4, "big")).digest())
        counter += 1
    m_int = int.from_bytes(bytes(buf[:target_bytes]), "big") % n
    if m_int <= 1 or math.gcd(m_int, n) != 1:
        m_int = (m_int + 3) % n
    return m_int


def generate_token_serial() -> str:
    return secrets.token_hex(32)


def blind_message(m_int: int, e: int, n: int) -> Tuple[int, int]:
    while True:
        r = secrets.randbelow(n - 2) + 2
        if math.gcd(r, n) == 1:
            break
    blinded_m = (m_int * pow(r, e, n)) % n
    return blinded_m, r


def sign_blinded(blinded_m: int, d: int, n: int) -> int:
    if not (1 < blinded_m < n):
        raise ValueError("Blinded message out of range")
    return pow(blinded_m, d, n)


def unblind_signature(blind_sig: int, r: int, n: int) -> int:
    r_inv = pow(r, -1, n)
    return (blind_sig * r_inv) % n


def verify_unblinded_signature(election_id: str, token_serial: str, signature_int: int, e: int, n: int) -> bool:
    if not (1 < signature_int < n):
        return False
    expected = hash_credential_message(election_id, token_serial, n)
    recovered = pow(signature_int, e, n)
    return secrets.compare_digest(str(recovered), str(expected))


def compute_nullifier(election_id: str, token_serial: str) -> str:
    payload = NULLIFIER_DOMAIN + election_id.encode("utf-8") + b"|" + token_serial.encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def compute_ballot_commitment(ballot_id: str, election_id: str, encrypted_ballot: str) -> str:
    payload = (
        COMMITMENT_DOMAIN
        + ballot_id.encode("utf-8")
        + b"|"
        + election_id.encode("utf-8")
        + b"|"
        + hashlib.sha256(encrypted_ballot.encode("utf-8")).digest()
    )
    return hashlib.sha256(payload).hexdigest()


def encrypt_ballot_payload(election_id: str, candidate_id: str, tally_pub_pem: str) -> str:
    pub_key = serialization.load_pem_public_key(tally_pub_pem.encode("utf-8"))
    dek = os.urandom(32)
    nonce = os.urandom(12)
    plaintext = json.dumps(
        {"election_id": election_id, "candidate_id": candidate_id, "nonce_salt": secrets.token_hex(16)},
        sort_keys=True,
    ).encode("utf-8")
    ciphertext = AESGCM(dek).encrypt(nonce, plaintext, election_id.encode("utf-8"))
    wrapped_key = pub_key.encrypt(
        dek,
        padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
    )
    envelope = {
        "alg": "RSA-OAEP-256+AES-256-GCM",
        "wrapped_key_b64": base64.b64encode(wrapped_key).decode("ascii"),
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "ciphertext_b64": base64.b64encode(ciphertext).decode("ascii"),
    }
    return json.dumps(envelope, sort_keys=True)


def decrypt_ballot_payload(election_id: str, envelope_json: str, tally_priv_pem: str) -> Dict[str, str]:
    priv_key = serialization.load_pem_private_key(tally_priv_pem.encode("utf-8"), password=None)
    env = json.loads(envelope_json)
    dek = priv_key.decrypt(
        base64.b64decode(env["wrapped_key_b64"]),
        padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
    )
    plaintext = AESGCM(dek).decrypt(
        base64.b64decode(env["nonce_b64"]),
        base64.b64decode(env["ciphertext_b64"]),
        election_id.encode("utf-8"),
    )
    return json.loads(plaintext.decode("utf-8"))


def encrypt_template(embedding_bytes: bytes, voter_id: str, master_key: bytes) -> Tuple[str, str]:
    nonce = os.urandom(12)
    key = hashlib.sha256(b"AMANATVOTE_TEMPLATE_KEY_V1|" + master_key).digest()
    ct = AESGCM(key).encrypt(nonce, embedding_bytes, voter_id.encode("utf-8"))
    return base64.b64encode(ct).decode("ascii"), base64.b64encode(nonce).decode("ascii")


def decrypt_template(ct_b64: str, nonce_b64: str, voter_id: str, master_key: bytes) -> bytes:
    key = hashlib.sha256(b"AMANATVOTE_TEMPLATE_KEY_V1|" + master_key).digest()
    return AESGCM(key).decrypt(
        base64.b64decode(nonce_b64),
        base64.b64decode(ct_b64),
        voter_id.encode("utf-8"),
    )


def generate_ed25519_keypair() -> Tuple[str, str]:
    priv = ed25519.Ed25519PrivateKey.generate()
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv_pem, pub_pem


def ed25519_public_pem(priv_pem: str) -> str:
    priv = serialization.load_pem_private_key(priv_pem.encode("utf-8"), password=None)
    if not isinstance(priv, ed25519.Ed25519PrivateKey):
        raise ValueError("Not an Ed25519 private key")
    return priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM, format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8")


def sign_ed25519(message: bytes, priv_pem: str) -> str:
    priv = serialization.load_pem_private_key(priv_pem.encode("utf-8"), password=None)
    return base64.b64encode(priv.sign(message)).decode("ascii")


def verify_ed25519(message: bytes, sig_b64: str, pub_pem: str) -> bool:
    pub = serialization.load_pem_public_key(pub_pem.encode("utf-8"))
    try:
        pub.verify(base64.b64decode(sig_b64), message)
        return True
    except Exception:
        return False
