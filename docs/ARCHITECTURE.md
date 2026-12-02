# AmanatVote Architecture — Phase 1

## Design principles

- Separate identity proofing from ballot submission.
- Minimise and compartmentalise personal data.
- Treat biometric matching as an eligibility signal, not legal identity proof.
- Keep ballot storage free of voter identifiers.
- Use cryptographic libraries and reviewed protocols rather than custom primitives.
- Make audit evidence independently verifiable.
- Expose limitations and fallback paths.

## Logical services

### Identity Gateway
Owns account identity, voter eligibility status, face templates and verification events. It does not receive the unblinded anonymous credential serial.

### Credential Issuer
Checks election eligibility and signs blinded, election-specific credential requests. It stores issuance status but not the final unblinded serial. The exact anti-duplicate issuance protocol must be designed and reviewed before Phase 3/4 implementation.

### Anonymous Ballot Box
Validates anonymous credentials, derives/validates one-time nullifiers, accepts encrypted ballots and stores no voter_id. It minimises timestamp and request metadata. Its database role must not read identity schemas.

### Tally Service
Closes an election according to policy and performs the approved tally procedure. A correct privacy-preserving tally protocol is a separate design decision; basic aggregation of ciphertexts is not sufficient.

### Audit Service
Builds Merkle commitments and checkpoints and exposes proofs for independent verification. It must not expose identity or biometric data.

## Deployment topology

- Next.js frontend on Vercel.
- FastAPI backend services on Python-compatible hosting.
- Neon PostgreSQL for persistent state.
- Separate database schemas and restricted roles as a logical isolation baseline.
- Production isolation may require separate databases/projects and separately managed keys, depending on the threat model.

## Phase 1 implementation

The current starter includes the Next.js public design shell, a FastAPI service with liveness and database readiness endpoints, SQLAlchemy connection setup, and an Alembic migration that creates logical database schemas. No sensitive voting endpoint is enabled yet.
