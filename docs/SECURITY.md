# Security Architecture & Controls

- **Password Hashing**: Argon2id (`argon2-cffi`) primary with `hashlib.scrypt` (N=16384, r=8, p=1) memory-hard fallback in offline environments.
- **Authentication & RBAC**: Signed JWT tokens with short expiration (`exp`), issued-at (`iat`), `jti` anti-replay tracking, and strict role enforcement (`voter`, `admin`, `auditor`).
- **Encryption at Rest**: AES-256-GCM authenticated encryption for face embeddings; hybrid RSA-OAEP (2048-bit, SHA-256) + AES-256-GCM for ballots.
- **Blind Credentials**: 2048-bit RSA Blind Signatures with domain-separated SHA-256 hash; election-scoped keys prevent cross-election replay.
- **Anti-Replay & Double-Vote Prevention**: One-time election-specific nullifiers enforced via DB `UNIQUE` constraints inside atomic transactions.
- **Audit Integrity**: Domain-separated SHA-256 Merkle trees (`0x00` leaf prefix, `0x01` internal node prefix) signed with Ed25519.
- **Privacy-Conscious Logging**: Ballot Service drops voter identifiers, IP addresses, and request correlation IDs from persistent logs.
- **Rate Limiting & Throttling**: Per-voter biometric verification attempt throttling with lockout and accessible manual-review fallback.
