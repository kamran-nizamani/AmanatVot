# Threat Model — Initial Version

## Assets

- Voter account and eligibility data.
- Face templates and verification events.
- Anonymous credential secrets and signatures.
- Ballot ciphertexts and one-time nullifiers.
- Election configuration and candidate data.
- Tally output and audit commitments.
- Signing/encryption keys and database credentials.

## Adversaries

- Unauthenticated internet attacker.
- Registered voter attempting multiple votes.
- Malicious voter attempting photo/video replay or injection.
- Compromised administrator account.
- Curious or malicious identity-service operator.
- Curious or malicious ballot-service operator.
- Colluding identity and ballot operators.
- Network observer performing timing correlation.
- Database reader or backup-store attacker.

## Primary threats and planned controls

| Threat | Planned control | Residual limitation |
|---|---|---|
| Printed photo / screen replay | PAD model, randomized challenge, capture integrity checks | No single detector blocks every presentation attack |
| False biometric rejection | Retry and independent fallback review | Fallback must not become an easy bypass |
| Duplicate voting | Election-scoped nullifier plus database uniqueness and transaction | Issuance/eligibility protocol must prevent duplicate credentials |
| Identity-to-ballot linkage | Blind signature, separate services, no voter_id in ballot table | Collusion, timing and infrastructure metadata remain risks |
| Timing correlation | Batching, coarse timestamps, minimal logs | Global observer may still correlate traffic |
| Ballot tampering | Encrypted ballot, signed checkpoints, Merkle proofs | Inclusion proof alone does not prove correct tally |
| Admin privilege abuse | Least privilege, dual control, immutable external checkpoints | Compromised key or colluding admins may remain powerful |
| Secret leakage | Secret manager, key rotation and least privilege | Host compromise can expose active secrets |

## Explicitly out of scope for this prototype

- Government-grade voter identity proofing.
- Coercion resistance and receipt-freeness unless separately implemented and evaluated.
- Protection against a global passive traffic observer.
- Formal end-to-end verifiable tallying unless a suitable cryptographic tally protocol is implemented.
- Certification for public elections.
