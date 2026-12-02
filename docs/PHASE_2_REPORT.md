# Phase 2 Implementation Report

## Scope delivered

Phase 2 implements account lifecycle and eligibility review foundations, not biometric enrollment or vote casting.

### Backend

- SQLAlchemy models for users, voters, elections, election eligibility, audit logs and login attempts.
- Alembic revisions `0002_identity_access`, `0003_login_attempts` and `0004_auth_sessions`.
- Argon2id password hashing.
- Short-lived JWT session stored in an HttpOnly cookie, with server-side revocation on logout.
- Double-submit CSRF validation for state-changing requests.
- Public voter registration with forced `voter` role and `pending` status.
- Login/logout/current-user endpoints.
- Voter status endpoint.
- Admin voter queue, summary and approve/reject workflow.
- CLI-only privileged account provisioning for `admin` and `auditor`.
- Auditor role profile endpoint.
- HMAC-keyed short-retention failed-login tracking.
- Server-side access session records, allowing immediate logout revocation.

### Frontend

- Sign-in page connected to FastAPI.
- Voter registration page connected to FastAPI.
- Voter dashboard showing eligibility review state.
- Admin registration-review console.
- Auditor role landing page.
- Public navigation updated with sign-in and registration links.
- Shared API client handles credentialed requests and CSRF tokens.

## Database tables added

| Schema | Tables |
|---|---|
| identity | users, voters, login_attempts, auth_sessions |
| election | elections, election_eligibility |
| audit | audit_logs |

The ballot schema remains empty in this phase. No voter-to-ballot mapping is introduced.

## Validation performed

- Backend pytest suite: **13 passed**.
- Python compileall: passed.
- Alembic PostgreSQL offline SQL generation: passed through revision `0003_login_attempts` and `0004_auth_sessions`.
- Live Neon connection: not tested because project credentials were not supplied.
- Frontend dependency installation/build: not completed because npm registry installation timed out in this environment. A temporary stub-backed TypeScript source check passed, but the full Next.js typecheck/build remains required after `npm install` succeeds.

## Test coverage

Tests cover:
- Argon2id hashing and verification.
- CSRF enforcement.
- Public registration creates pending voter only.
- Public payload cannot escalate role to admin.
- Duplicate campus identifier rejection.
- HttpOnly session authentication and current voter status.
- Voter denied admin privileges.
- Admin can approve pending voter.
- Rejection requires a reason.
- Login throttle after five failed attempts.
- Server-side session revocation after logout.
- Auditor/admin role separation and privacy consent enforcement.

Tests use SQLite in-memory with SQLAlchemy schema translation. They validate API behavior but do not substitute for running migrations and integration tests against Neon PostgreSQL.

## Security decisions and known limitations

- Public sign-up cannot create admin/auditor roles. Privileged accounts are CLI-provisioned.
- Session JWT is HttpOnly and protected against CSRF via a double-submit token.
- Failed-login records store a keyed HMAC of email rather than raw email and are pruned after one day when authentication requests arrive.
- The per-email throttle can be abused to temporarily block an account; an API gateway/IP-based limiter and account recovery path are required before external exposure.
- Separate logical schemas within one Neon database do not provide isolation from a database owner or compromised owner credential.
- No email verification, password reset, MFA or full production account recovery is implemented yet.
- Face verification, biometrics, anonymous credentials, ballots and Merkle audit are not implemented in Phase 2.
- Frontend build could not be verified because npm dependency installation timed out.

## Operator setup

1. Configure `backend/.env` with Neon pooled `DATABASE_URL`, direct `MIGRATION_DATABASE_URL`, exact CORS origin and a strong `JWT_SECRET`.
2. Run Alembic migrations from `backend/`.
3. Create an admin using `python -m app.scripts.create_privileged_user --name ... --email ... --role admin`.
4. Install frontend dependencies and set `NEXT_PUBLIC_API_URL`.
5. Run API and frontend locally; register a synthetic voter; approve/reject from the admin console.
