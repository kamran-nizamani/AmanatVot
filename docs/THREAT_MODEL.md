# Threat Model — AmanatVote

## Assets

- Account credentials and role assignments.
- Voter eligibility and synthetic campus identifier.
- Future biometric templates and verification evidence.
- Future anonymous credentials, ballots, nullifiers and tally artifacts.
- Audit commitments and election configuration.

## Trust boundaries

1. Browser to FastAPI API.
2. Identity service to Neon identity records.
3. Election administration to voter eligibility data.
4. Future credential issuer to ballot service.
5. Future ballot store to independent auditor.

## Phase 2 threats and controls

| Threat | Current control | Remaining limitation |
|---|---|---|
| Password database disclosure | Argon2id password hashes | Password reset and MFA absent |
| Session theft via JavaScript | HttpOnly access cookie | XSS prevention/CSP hardening still needed |
| Cross-site request forgery | Double-submit CSRF token and explicit CORS | Production cross-site cookie behavior needs browser testing |
| Public privilege escalation | Role forced to voter; admin/auditor CLI provisioning | Privileged host access remains critical |
| Duplicate registration | Unique case-insensitive email and voter identifier | Identifier verification is manual in this phase |
| Unauthorized eligibility review | Role guard and admin audit event | No multi-admin approval policy yet |
| Password guessing | HMAC-keyed email failure counter and 15-minute threshold | Account-targeted lockout/DoS risk; add edge/IP throttling and recovery |
| Database credential compromise | Server-side secrets and schema organization | Same-database logical schemas do not isolate against owner credentials |

## Future threats requiring explicit testing

- Printed photo, display replay, deepfake and camera injection attacks.
- Face-template theft or cross-service biometric correlation.
- Credential issuer collusion with ballot service.
- Blind-signature misuse, incorrect token scope and credential replay.
- Nullifier collision or incorrect election scoping.
- Timing and traffic correlation.
- Ballot deletion, mutation, reordering and omission.
- Malicious tally or incorrect result computation.
- Voter coercion and receipt-freeness concerns.

## Non-goals

The academic prototype does not claim suitability for public elections, legal identity proof, coercion resistance, receipt-freeness or complete network anonymity.
