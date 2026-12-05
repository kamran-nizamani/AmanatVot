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

## 3. Migrations & Connectivity
- Raw PostgreSQL DDL, constraints and role grants: `database/schema.sql` (single source of truth).
- Alembic migration `0001_initial_amanatvote_schema.py` applies `schema.sql`; `alembic downgrade base` drops the five schemas. Verified on PostgreSQL 16: upgrade creates 16 tables, downgrade removes them.
- `backend/shared/db.py` uses a SQLAlchemy engine (QueuePool, pre-ping) over psycopg 3. There is no SQLite fallback; `DATABASE_URL` is required.
- Role enforcement has two modes:
  1. **Dedicated logins (recommended for Neon):** create a login role per service, `GRANT` it the matching `*_role`, and set `DATABASE_URL_IDENTITY`, `DATABASE_URL_CREDENTIAL`, `DATABASE_URL_BALLOT`, `DATABASE_URL_TALLY`, `DATABASE_URL_AUDIT`.
  2. **Single owner DSN:** each transaction runs `SET LOCAL ROLE <schema>_role`, so the grants still apply, but one credential can switch roles. This is weaker isolation and is intended for development.
- Grants are least-privilege: `anonymous_ballots`, `spent_nullifiers` and all audit tables are append-only for their service roles (no UPDATE/DELETE); only `ballot_batches` and `election_eligibility` are updatable. This is covered by `TestPostgresRoleIsolation`.
- Concurrency: nullifier uniqueness is a UNIQUE constraint (`ON CONFLICT DO NOTHING`); batch assignment and sealing are serialised per election with `pg_advisory_xact_lock`. Covered by the duplicate-credential race and the 30-ballot parallel batching test.

## 4. Known gaps
- The credential service reads `identity_schema.voters` (biometric-verified flag) and the tally service writes `credential_schema.election_eligibility`, so in dedicated-login mode those services need a second DSN. A cleaner design would pass a signed clearance token instead.
- Election private keys (blind-signing and tally) are stored encrypted (`enc:v1:` AES-256-GCM, HKDF-derived key, AAD = `election_id|purpose`) under separate key-encryption keys (`BLIND_KEY_KEK`, `TALLY_KEY_KEK`) held in the environment, not the database. A database-only compromise therefore does not reveal them; compromise of the service environment still does. KEKs are static env secrets, not a KMS/HSM, and there is no automated KEK rotation. Rows created before this change are converted with `python scripts/encrypt_election_keys.py`.
- Timestamps are `TIMESTAMPTZ`; "bucket" columns hold 5-minute-coarsened values.
