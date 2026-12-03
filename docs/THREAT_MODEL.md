# Threat Model — AmanatVote

## 1. Assets Protected
- **Ballot Secrecy**: Unlinkability between a voter's legal/campus identity and their candidate choice.
- **Election Integrity**: One eligible voter, at most one counted vote; tamper-evident ballot log.
- **Biometric Privacy**: Protection of facial templates against theft and reconstruction; non-retention of raw facial video/frames.
- **Credential Unforgeability**: Prevention of unauthorized or duplicate anonymous voting tokens.

## 2. Adversary Capabilities & Mitigations

| Threat / Attack Vector | Adversary Model | AmanatVote Mitigation | Residual Risk / Limitation |
|---|---|---|---|
| **Biometric Spoofing (Photo / Phone Screen / Replay)** | Impostor presenting printed photo or smartphone display | Multi-cue PAD (FFT Moiré, Laplacian texture, HSV/YCrCb gamut, motion challenge) + quality gating + throttling | Software-only RGB PAD has non-zero APCER against high-res displays; hardware depth/IR sensors not assumed. |
| **Curious Credential Issuer** | Honest-but-curious Identity/Credential admin attempting to read votes | Blind RSA signature: issuer never sees `token_serial` or `nullifier` | Collusion between Credential Issuer and Ballot Service with exact network logs can narrow anonymity set. |
| **Timing-Correlation Attack** | Passive observer correlating `credential_issuance.issued_at` with `anonymous_ballots.committed_at` | Configurable randomized batch queue (`batch_size` / `batch_window_sec`) + timestamp coarsening + no shared request IDs | In very low-turnout windows (1 voter per batch window), timing correlation still leaks linkage. |
| **Concurrent Double Voting (Race Condition)** | Malicious voter firing parallel HTTP requests with same credential | Atomic DB transaction + `UNIQUE(election_id, nullifier_hash)` constraint in `spent_nullifiers` | Protected within single authoritative DB; distributed multi-master replication would require serializable consensus. |
| **Database Tampering (Modify/Delete/Reorder Ballots)** | Compromised Ballot DB admin post-election | Append-only `merkle_commitments` + Ed25519-signed `merkle_checkpoints` + standalone offline auditor | Detects post-commitment tampering; does NOT prove ballots were decrypted honestly without ZKP tallying. |
| **Network-Level Traffic Analysis** | Global passive adversary (ISP / campus Wi-Fi operator) | HTTPS/TLS, separate service origins, stripped correlation headers | **No complete network anonymity**: IP-level correlation is possible without Tor/mixnet transport. |
| **Coercion / Vote Buying** | Coercer demanding proof of how voter voted | Receipt contains only ballot commitment & Merkle proof, NEVER candidate choice | **Not coercion-resistant or receipt-free**: coercer watching the voter's screen can still observe choice. |

## 3. Explicit Non-Claims
AmanatVote does **not** claim:
- Production-election legal certification.
- Complete network anonymity against global traffic observers.
- Receipt-freeness or coercion resistance.
- End-to-end cryptographic tally verifiability (Merkle proofs verify *ballot inclusion*, not *zero-knowledge decryption correctness*).
