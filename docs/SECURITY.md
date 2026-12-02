# Security Baseline — Phase 2

## Implemented controls

- Argon2id password hashing using argon2-cffi.
- Access JWT held in an HttpOnly cookie; no access token is returned to frontend JavaScript.
- Server-side auth session record allows logout to revoke a copied/stolen JWT before token expiry.
- Double-submit CSRF token required for state-changing auth/admin requests.
- Exact configured CORS origin allowlist with credentials.
- Role-based API guards for voter, admin and auditor routes.
- Public registration hardcodes the voter role; privileged accounts are CLI-provisioned.
- Case-insensitive unique email and unique synthetic voter identifier.
- Pending-by-default voter approval workflow.
- Admin decisions are audit logged without storing biometric data or ballot choices.
- Failed login tracking uses a keyed HMAC of normalized email rather than storing the attempted email; old records are cleaned on login requests.
- Five failed attempts within 15 minutes cause a temporary `429` response for that email key.
- Production configuration refuses the development JWT secret and non-HTTPS frontend origins.

## Important deployment notes

- Production cookies require `Secure` and `SameSite=None` for separate Vercel and API origins. Browser third-party-cookie restrictions may still block cross-site cookies. Prefer a same-site custom domain for the frontend and API where possible.
- Configure `FRONTEND_ORIGINS` with the exact production origin.
- Set a unique random `JWT_SECRET` with at least 32 characters.
- Run behind a trusted HTTPS reverse proxy. Add edge/IP rate limiting and abuse protection at the hosting layer; the database-backed per-email throttle is not a general DDoS control and can create an account-targeted denial-of-service window.
- Use restricted PostgreSQL service roles and separate DB credentials. Logical schemas in a single database are not isolation from a database owner.
- Never use real CNICs or real biometric images for development.

## Not yet implemented

Face presentation-attack detection, biometric template encryption, anonymous credentials, ballot encryption, nullifier enforcement, Merkle checkpoints and independent tally verification are future phases. This prototype is not certified for real elections.
