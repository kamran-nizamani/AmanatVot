# Security Architecture & Controls

- **Password Hashing**: Argon2id (`argon2-cffi`) primary with `hashlib.scrypt` (N=16384, r=8, p=1) memory-hard fallback in offline environments.
- **Authentication & RBAC**: HS256 JWTs (hand-rolled in `shared/auth.py`, not PyJWT) with `exp`, `iat` and a `jti` claim, and role checks on every protected route. **Not implemented:** `jti` is never checked for reuse, there is no token revocation, and `JWT_SECRET` falls back to a development default if unset.
- **Encryption at Rest**: AES-256-GCM authenticated encryption for face embeddings; hybrid RSA-OAEP (2048-bit, SHA-256) + AES-256-GCM for ballots.
- **Blind Credentials**: 2048-bit RSA Blind Signatures with domain-separated SHA-256 hash; election-scoped keys prevent cross-election replay.
- **Anti-Replay & Double-Vote Prevention**: One-time election-specific nullifiers enforced via DB `UNIQUE` constraints inside atomic transactions.
- **Audit Integrity**: Domain-separated SHA-256 Merkle trees (`0x00` leaf prefix, `0x01` internal node prefix) signed with Ed25519.
- **Privacy-Conscious Logging**: ballot tables hold no voter, email or face identifier, and timestamps are coarsened to 5-minute buckets. **Not implemented:** the web server's access log still records client IP and request time, so operators must disable or truncate it for the ballot service; the application does not do this.
- **Throttling**: per-voter lockout after repeated failed face verification, with the manual-review fallback. **Not implemented:** general request rate limiting, request expiry and anti-replay on API calls.

## Biometric hardening (current behaviour)
- **Face detection:** every frame must contain exactly one face (OpenCV Haar cascade, vendored in `backend/shared/models/`). Blank frames, test patterns, noise and multi-person scenes are rejected before quality, liveness or matching run; quality, PAD and the embedding are computed on the face crop. Limits: a classical detector is sensitive to pose and lighting (it missed 16% of the synthetic genuine frames), and it neither proves liveness nor identity. Detection is tested on non-face inputs and on synthetic faces only; it has not been evaluated on real faces, so validate it with your own images before relying on it.
- **No oracle:** a failed verification returns only `{"decision":"rejected","fallback_available":true}`. Similarity, quality and liveness scores, attack flags, and the failure category are stored in `verification_logs` for operators and never returned. Enrolment failures return a short human message (no face / several faces / low quality / liveness failed) without scores or flags. Successful responses carry no scores either.
- **Throttling:** 5 failed attempts lock face verification for 15 minutes; the accessible manual-review fallback remains available.

## Accounts
- Public registration is voter-only. Admin, auditor and researcher accounts come from `backend/scripts/create_account.py` (first admin) or the admin-only `POST /identity/users`, which is audit-logged.

