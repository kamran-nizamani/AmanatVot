# AmanatVote Logical Architecture

```mermaid
flowchart TB
  UI[Next.js Frontend on Vercel]
  API[FastAPI API Gateway]
  ID[Biometric Identity Gateway]
  CI[Blind Credential Issuer]
  BB[Anonymous Ballot Box]
  TALLY[Tally Service]
  AUDIT[Independent Audit Service]
  DB[(Neon PostgreSQL)]

  UI -->|HTTPS| API
  API --> ID
  API --> CI
  API --> BB
  BB --> TALLY
  BB --> AUDIT
  ID -->|identity schema| DB
  CI -->|eligibility metadata| DB
  BB -->|ballot schema| DB
  TALLY -->|approved encrypted tally data| DB
  AUDIT -->|audit schema| DB
```

This is the intended logical target architecture. Phase 1 only implements the frontend shell, API health service and initial database schema namespaces; the separate domain services are planned modules, not deployed services yet.
