# API Documentation — Phase 2

Base path: `/api/v1`

All state-changing authentication and administration requests require the CSRF token returned by `GET /auth/csrf` in the `X-CSRF-Token` header. The API uses an HttpOnly access cookie backed by a revocable server-side session record and credentialed CORS; the frontend must send `credentials: "include"`. Never store access tokens in localStorage.

## Authentication

| Method | Endpoint | Purpose | Auth |
|---|---|---|---|
| GET | `/auth/csrf` | Issue a CSRF double-submit token | Public |
| POST | `/auth/register` | Create voter account and pending voter registration | CSRF |
| POST | `/auth/login` | Verify password and set HttpOnly access cookie | CSRF |
| POST | `/auth/logout` | Clear auth and CSRF cookies | CSRF |
| GET | `/auth/me` | Return current account | Signed-in |
| GET | `/voters/me` | Return current user's campus eligibility status | Voter |

### Registration body

```json
{
  "full_name": "Demo Voter",
  "email": "voter@example.test",
  "password": "at-least-12-characters",
  "voter_identifier": "DEMO-2026-001",
  "privacy_policy_accepted": true
}
```

Public registration always creates `role = voter` and `status = pending`. `role` is not accepted as a privilege request. Use synthetic campus identifiers only; do not collect CNIC or national identity numbers in this academic prototype.

## Administration

| Method | Endpoint | Purpose | Role |
|---|---|---|---|
| GET | `/admin/summary` | Voter registration counts | Admin |
| GET | `/admin/voters?status=pending` | List registrations for review | Admin |
| POST | `/admin/voters/{voter_id}/decision` | Approve or reject a pending voter | Admin + CSRF |

Decision body:

```json
{ "decision": "approve", "note": null }
```

Rejection requires a reason. Only `pending` records may be decided. Every decision creates an audit event.

## Auditor

| Method | Endpoint | Purpose | Role |
|---|---|---|---|
| GET | `/auditor/profile` | Confirm auditor role and session | Auditor |

Merkle proofs, election manifests and integrity reports are not implemented in Phase 2.

## Operational endpoints

- `GET /health` — API liveness.
- `GET /health/database` — database connection check.

## Error behavior

- `401` — missing, invalid or expired session / invalid credentials.
- `403` — CSRF check or role authorization failure.
- `409` — duplicate email/identifier or non-pending review.
- `422` — invalid request fields or missing rejection reason.
- `429` — five failed attempts for the same pseudonymous email key within 15 minutes.

The access cookie is backed by an `identity.auth_sessions` row. Logout revokes that row, so copying and replaying the previous JWT is rejected before its expiry.

## Not implemented in Phase 2

Face enrollment, presentation-attack detection, anonymous credential issuance, ballot submission, tallying, Merkle audit and research experiments remain later phases.
