# Literature-Informed Research Gap — AmanatVote

## 1. Problem Context
Biometric-gated electronic voting prototypes are frequently proposed for university/campus elections and institutional polls to curb impersonation and proxy voting. However, a systematic review of applied biometric e-voting literature reveals six recurring architectural and methodological weaknesses:

1. **Identity-to-Ballot Linkability**: Most face-recognition voting prototypes authenticate a voter and then write `voter_id` alongside `candidate_id` (or a timestamped session ID) into the same database. Even when `voter_id` is omitted from the ballot table, direct server-side correlation of authentication timestamps and ballot submission timestamps enables trivial de-anonymization.
2. **Unvalidated Biometric & Presentation Attack Defenses**: Academic prototypes commonly rely on basic face matching (e.g., Haar cascades + LBPH or uncalibrated cosine similarity) without Presentation Attack Detection (PAD) against printed photos, smartphone screens, or video replays, and fail to report ISO/IEC 30107-3 metrics (APCER, BPCER) alongside FAR, FRR, and EER.
3. **Lack of Cryptographic Credential Unlinkability**: Without blind signatures (Chaum, 1983; RFC 9474), the authentication server that verifies eligibility learns the exact voting token serial, allowing a curious or compromised server to link the voter's identity to the cast ballot.
4. **Metadata & Timing-Correlation Leakage**: Even when blind signatures separate identity from ballot content, immediate single-ballot submission after credential issuance leaks voter-to-ballot mapping through arrival-time correlation in low-traffic elections.
5. **Race-Condition & Double-Voting Vulnerabilities**: Application-level "check-then-insert" duplicate detection fails under concurrent requests unless backed by atomic database transactions and unique election-scoped nullifier constraints.
6. **Opaque Auditability & Overclaimed Guarantees**: Many prototypes either lack verifiable ballot inclusion logs or add a permissioned blockchain for marketing without providing an independent, reproducible auditor utility. Others falsely claim coercion resistance, receipt-freeness, or end-to-end cryptographic tally verifiability without implementing mix-nets or zero-knowledge proofs.

## 2. AmanatVote Research Contribution
AmanatVote addresses these gaps in a unified, experimentally evaluated campus voting prototype by integrating:
- **Adaptive Biometric Verification + Multi-Cue PAD** with explicit quality gating, attempt throttling, and accessible manual-review fallback (never treating face matching alone as legal identity).
- **Blind-Signed One-Time Anonymous Credentials** (Chaum Blind RSA with domain-separated SHA-256 hashing) ensuring the Credential Issuer verifies eligibility without ever learning the unblinded token serial.
- **Metadata-Aware Batched Ballot Box** that strips identity headers, enforces unique election-specific nullifiers via atomic DB constraints, and buffers ballots in configurable randomized batches to empirically reduce timing-correlation linkage.
- **Hybrid Encrypted Anonymous Ballot Storage** (AES-256-GCM + RSA-OAEP election tally key) so the Ballot Service cannot read plaintext votes.
- **Append-Only Merkle Audit Engine & Standalone Auditor** providing domain-separated SHA-256 Merkle commitments, Ed25519-signed checkpoints, inclusion proofs, and tamper detection—explicitly distinguished from full E2E cryptographic tally verification.
- **Reproducible Experimental Evaluation Suite** comparing Baseline A (face-login), System B (blind unbatched), and System C (blind batched) across biometric, timing-privacy, concurrency, and tamper-detection benchmarks.
