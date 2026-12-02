# Known Limitations — Phase 1

- The frontend is a visual shell only; forms and buttons do not authenticate users or submit votes.
- The backend exposes only liveness and database readiness endpoints.
- No Neon project credentials were supplied, so a live database connection and migration could not be verified.
- No face model, presentation-attack detector or biometric dataset is included.
- No cryptographic credential issuance, nullifier, encrypted ballot or tally protocol is implemented.
- No Merkle tree or independent auditor tool is implemented.
- The design does not guarantee anonymity against service collusion or global traffic analysis.
- The project is not suitable for real public elections.
