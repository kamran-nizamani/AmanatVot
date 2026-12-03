# Database Design — AmanatVote (Neon PostgreSQL)

## 1. Schema & Role Isolation
AmanatVote uses **Neon PostgreSQL** with five logically and permissionally separated schemas and restricted database roles so that no single service role can join identity records with ballot records:

| Schema | Restricted Role | Tables |
|---|---|---|
| `identity_schema` | `identity_role` | `users`, `voters`, `face_templates`, `verification_logs` |
| `credential_schema` | `credential_role` | `election_eligibility`, `credential_issuance`, `credential_audit` |
| `ballot_schema` | `ballot_role` | `spent_nullifiers`, `anonymous_ballots`, `ballot_batches` |
| `tally_schema` | `tally_role` | `elections`, `candidates`, `election_results` |
| `audit_schema` | `audit_role` | `merkle_commitments`, `merkle_checkpoints`, `audit_logs` |

## 2. Privacy & Integrity Invariants
1. `anonymous_ballots` **MUST NEVER** contain `voter_id`, `user_id`, email, IP address, or face template references.
2. `spent_nullifiers` **MUST NEVER** contain `voter_id`; enforces `UNIQUE (election_id, nullifier_hash)` to prevent double-voting race conditions.
3. `credential_issuance` records `(voter_id, election_id, status, issued_at_bucket)` with `UNIQUE (voter_id, election_id)` but **NEVER** stores the unblinded token serial.
4. `anonymous_ballots.encrypted_ballot` stores hybrid RSA-OAEP + AES-256-GCM ciphertext; plaintext candidate selection is never written to `ballot_schema`.
5. `face_templates.encrypted_embedding` stores AES-256-GCM encrypted float32 embeddings with per-row nonce; raw facial images/video are not persisted.
6. `audit_logs` contains zero biometric templates or PII.

## 3. Migrations
- Raw PostgreSQL DDL + role grants: `database/schema.sql`
- SQLAlchemy 2.0 ORM models: `database/models.py`
- Alembic migration scripts: `database/migrations/versions/0001_initial_amanatvote_schema.py`
- Offline sandbox test harness: `backend/shared/db.py` mirrors all 5 schemas in 5 isolated SQLite databases when `DATABASE_URL` is not pointing to Neon PostgreSQL.
