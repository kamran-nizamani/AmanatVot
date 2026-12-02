# Database Plan — Neon PostgreSQL

## Phase 1 schemas

The initial migration creates empty logical schemas:

- `identity`
- `election`
- `ballot`
- `audit`
- `research`

No voter or ballot tables are added in Phase 1; the privacy relationships need to be settled before introducing those structures.

## Planned ownership boundaries

| Schema | Planned contents | Intended access |
|---|---|---|
| identity | users, voters, face_templates, verification_logs | Identity service only |
| election | elections, candidates, eligibility, issuance state | Election/credential services with limited roles |
| ballot | anonymous_ballots, spent_nullifiers, ballot_batches | Ballot service and approved tally role |
| audit | commitments, Merkle checkpoints, audit events | Audit service; read-only auditor role |
| research | experiment runs and aggregate measurements | Research tooling, no raw biometric data |

## Neon connection strategy

- Application runtime: pooled Neon connection URL.
- Alembic migrations: direct Neon connection URL.
- TLS required (`sslmode=require`).
- Do not expose either connection string to the browser.
- Use least-privilege roles and avoid a single owner credential for every service.

## Phase 2 design gate

Before creating the domain tables, review:
- Whether identity and ballot data live in separate databases rather than only separate schemas.
- Key ownership and encryption boundaries.
- Nullifier construction and uniqueness scope.
- Token issuance replay/duplicate issuance resistance.
- Retention and deletion policies.
- What data the auditor is permitted to see.
