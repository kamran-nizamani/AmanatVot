# Database Plan — Neon PostgreSQL

## Logical schemas

The Phase 1 migration creates these schemas: `identity`, `election`, `ballot`, `audit`, and `research`.

## Phase 2 tables

| Schema | Table | Purpose | Sensitive boundary |
|---|---|---|---|
| identity | users | Account, password hash and role | Personal account data |
| identity | voters | Synthetic campus identifier and administrator eligibility state | Identifiable voter data |
| identity | login_attempts | HMAC of normalized email and a short-lived failure record | Pseudonymous security telemetry; one-day retention cleanup |
| identity | auth_sessions | Active/revoked JWT session IDs and expiry | Session control; never stores the raw JWT |
| election | elections | Election metadata and lifecycle | Administrative metadata |
| election | election_eligibility | Voter-to-election eligibility assignment | Identity-linked eligibility |
| audit | audit_logs | Registration, login and eligibility decision events | Must not contain passwords, tokens, biometric material or ballot selections |

The Phase 2 schema intentionally contains no ballot table and no face-template table. Face enrollment is planned for Phase 3. Anonymous ballot structures are planned for later phases and must not contain `voter_id`.

## Account and role rules

- Public registration always creates a `voter` role and `pending` status.
- `admin` and `auditor` accounts are provisioned from a trusted command-line environment after migrations.
- Voter identifiers are synthetic campus IDs in the prototype, not CNIC or national identity numbers.
- One user may have at most one voter record. Email uniqueness is case-insensitive.
- Only administrators can approve or reject pending voter registrations.
- A decision is recorded in `audit.audit_logs`.

## Neon connection strategy

- Runtime: pooled Neon connection URL.
- Alembic: direct Neon connection URL.
- TLS: `sslmode=require`.
- Secrets: backend environment only; never place a database URL in `NEXT_PUBLIC_*`.
- Use restricted service-specific DB roles before deployment beyond local development.

## Privacy architecture decision

The current academic starter keeps logical schemas in one Neon database while enforcing API role checks. This is an organizational boundary, not hard isolation against a database owner or a compromised privileged DB credential. Before implementing the anonymous ballot service, evaluate a separate Neon database/project and separate service credentials for identity and ballot storage. The ballot service must never receive a voter primary key.

## Migrations

- `0001_logical_schemas`: logical schemas.
- `0002_identity_access`: users, voters, elections, eligibility and audit logs.
- `0003_login_attempts`: short-lived HMAC-keyed login failure records.
- `0004_auth_sessions`: server-side session state for immediate logout revocation.

Run migrations from `backend/` using `alembic -c ../database/alembic.ini upgrade head`. The migration environment reads `MIGRATION_DATABASE_URL` from `backend/.env`.
