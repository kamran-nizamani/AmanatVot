# API Documentation — AmanatVote Microservices

## 1. Identity Service (`/api/v1/identity`)
- `POST /register` — Register user/voter account (Argon2id/scrypt password hash).
- `POST /login` — Authenticate and issue signed JWT with role claim (`voter`, `admin`, `auditor`).
- `POST /enroll-face` — Analyze face quality, run PAD, extract embedding, encrypt at rest in `face_templates`.
- `POST /verify-face` — Run quality + PAD + cosine similarity matching against encrypted template; enforces attempt throttling.
- `POST /fallback/request` — Request accessible manual-review clearance upon biometric failure/accessibility need.
- `POST /fallback/approve` — Admin-only approval granting verification clearance without biometric match.
- `GET /stats` — Aggregate biometric/PAD verification statistics (no raw templates).

## 2. Credential Service (`/api/v1/credentials`)
- `GET /public-key/{election_id}` — Fetch election-specific Blind RSA public key `(n, e)` for client-side blinding.
- `POST /issue-blind` — Verify voter eligibility + biometric/fallback clearance + non-issuance; sign blinded payload `m'` and return `s'`.

## 3. Ballot Service (`/api/v1/ballots`)
- `POST /submit` — Identity-independent endpoint (rejects `Authorization`/voter headers if leaked in strict mode). Verifies unblinded RSA signature, enforces unique `nullifier_hash` atomically, stores hybrid-encrypted ballot, enqueues into batch, returns anonymous receipt commitment.
- `POST /batches/flush/{election_id}` — Flushes pending batch (shuffled order, coarsened timestamp) and submits commitments to Audit Service.
- `GET /batches/{election_id}` — List flushed ballot batches.

## 4. Tally Service (`/api/v1/tally`)
- `POST /elections` — Admin creates election (generates election-specific RSA-OAEP tally keypair + Blind RSA keypair).
- `POST /elections/{election_id}/candidates` — Register candidates.
- `POST /elections/{election_id}/eligibility` — Register eligible voters.
- `POST /elections/{election_id}/open` & `/close` — Transition election state.
- `POST /elections/{election_id}/tally` — Authorized post-close decryption and aggregate tally computation.
- `GET /elections/{election_id}/results` — Retrieve aggregate results.

## 5. Audit Service (`/api/v1/audit`)
- `POST /commit-batch` — Append batch commitments, build Merkle tree, sign Merkle root with Ed25519, store checkpoint.
- `GET /checkpoints/{election_id}` — List signed Merkle checkpoints.
- `GET /proof/{commitment_hash}` — Retrieve Merkle inclusion proof for a ballot receipt.
- `GET /export/{election_id}` — Export machine-readable election integrity bundle for standalone Python auditor.
