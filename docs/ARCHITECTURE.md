# System Architecture — AmanatVote

## 1. Architectural Principles
AmanatVote enforces **strict service and schema isolation** across five independent FastAPI services backed by five isolated Neon PostgreSQL schemas (`identity_schema`, `credential_schema`, `ballot_schema`, `tally_schema`, `audit_schema`) with least-privilege database roles.

```
[Next.js Frontend (Vercel)]
   |
   +--> 1. Identity Service (identity_schema)
   |       - Registration, Argon2id/scrypt auth, JWT sessions
   |       - OpenCV/ONNX ArcFace embedding + Quality + Multi-Cue PAD
   |       - Encrypted face templates (AES-256-GCM)
   |       - Attempt throttling & Accessible Manual Review Fallback
   |
   +--> 2. Credential Service (credential_schema)
   |       - Verifies eligibility & biometric/fallback clearance
   |       - Signs BLINDED token request (Blind RSA)
   |       - Enforces one credential issuance per (voter_id, election_id)
   |       - NEVER sees unblinded token serial or ballot
   |
   +--> 3. Ballot Service (ballot_schema)  [NO voter_id, NO shared request ID]
   |       - Verifies unblinded RSA signature + election scope
   |       - Computes & enforces UNIQUE election-specific nullifier atomically
   |       - Encrypts ballot with Election Tally RSA-OAEP + AES-256-GCM hybrid key
   |       - Configurable randomized batch queue (coarsens timestamp exposure)
   |
   +--> 4. Tally Service (tally_schema)
   |       - Election lifecycle (draft -> open -> closed -> tallied)
   |       - Holds authorized election decryption key (only usable after close)
   |       - Decrypts anonymous_ballots and computes aggregate results
   |
   +--> 5. Audit Service (audit_schema) + Standalone Python Auditor
           - Append-only ballot commitment log (SHA-256)
           - Domain-separated Merkle Tree per batch + Ed25519 signed checkpoints
           - Inclusion proof generation & independent offline verification
```

## 2. Cryptographic & Privacy Flow
1. **Enrollment & Verification**: Voter authenticates and completes face quality + PAD + embedding verification (or admin-approved manual fallback). Raw images are processed in memory and not retained.
2. **Client-Side Blinding**: Browser generates 256-bit CSPRNG `token_serial`, computes `m = H_domain(election_id || token_serial)`, chooses random blinding factor `r` with `gcd(r, n) = 1`, and sends `m' = (m * r^e) mod n` to Credential Service.
3. **Blind Issuance**: Credential Service verifies eligibility and issuance uniqueness in `credential_issuance`, signs `s' = (m')^d mod n`, and returns `s'`.
4. **Client-Side Unblinding**: Browser computes `s = (s' * r^-1) mod n` and discards `r` and identity session headers before contacting Ballot Service.
5. **Anonymous Batched Submission**: Voter submits `(election_id, token_serial, s, encrypted_candidate_payload)` to Ballot Service. Ballot Service verifies `s^e mod n == H_domain(election_id || token_serial)`, derives `nullifier = SHA256("AMANATVOTE_NULLIFIER_V1" || election_id || token_serial)`, inserts into `spent_nullifiers` inside an atomic DB transaction, stores the encrypted ballot in `anonymous_ballots`, and queues it into `ballot_batches`.
6. **Commitment & Audit**: When a batch flushes, commitments `SHA256(ballot_uuid || ciphertext_hash || batch_id)` are committed to `merkle_commitments`, a Merkle root is built and signed with Ed25519 into `merkle_checkpoints`, and voters can verify inclusion via receipt without revealing candidate choice.
