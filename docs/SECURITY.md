# Security Baseline

Current Phase 1 controls:
- Secrets are read from backend environment variables.
- Database connection strings are server-side only.
- CORS origins are explicitly configured.
- Database health errors do not expose connection details.
- API documentation is disabled when `ENVIRONMENT=production`.
- Initial migration creates only empty logical schemas.

Controls still required in later phases:
- Argon2id password hashing and secure session design.
- Role-based access control and service-specific database roles.
- Encryption and key management for biometric templates and ballots.
- Rate limiting, abuse monitoring and safe audit logging.
- Blind-credential and nullifier protocol review.
- Signed audit checkpoints and independent verification.

This baseline is not a security certification.
