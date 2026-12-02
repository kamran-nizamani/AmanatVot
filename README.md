# AmanatVote — Phase 1 Foundation

A research-oriented, privacy-preserving, biometric-gated and independently auditable campus voting prototype.

> **Current phase:** project foundation, frontend design shell, FastAPI health service, Neon PostgreSQL configuration, migration scaffold and architecture/security documentation.
>
> This phase does **not** yet implement real authentication, face verification, blind signatures, ballot casting, tallying or a production-ready cryptographic voting protocol. Those are later phases and must be separately tested.

## Technology

- Frontend: Next.js App Router, React, TypeScript, Tailwind CSS (custom CSS tokens for the first UI shell)
- Frontend hosting: Vercel
- Backend: Python, FastAPI, SQLAlchemy 2, Alembic, psycopg 3
- Database: Neon PostgreSQL
- Backend hosting: Render or another Python-compatible host

## Repository structure

```text
AmanatVote/
├── frontend/                 # Next.js application
├── backend/                  # FastAPI service foundation
├── database/                 # Alembic migrations
├── docs/                     # Research, architecture and security docs
├── experiments/              # Reproducible evaluation experiments (later phases)
├── auditor/                  # Independent audit utility (later phases)
└── README.md
```

## Prerequisites

- Node.js 20.9 or newer
- npm 10+ (or another supported package manager)
- Python 3.11+
- A Neon PostgreSQL project for live database connectivity

## 1. Run the frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`.

The frontend is currently a responsive design shell. Navigation and page sections are presentational; no login, voter, admin, camera or ballot actions are connected yet.

## 2. Run the backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

API health endpoint: `http://localhost:8000/api/v1/health`

Database health endpoint: `http://localhost:8000/api/v1/health/database`

The database endpoint returns `not_configured` until a valid Neon connection string is supplied. It never returns credentials.

## 3. Configure Neon

In Neon Console, use **Connect** to copy the connection string. Keep separate URLs:

- `DATABASE_URL`: pooled connection URL for the running application (`-pooler` hostname is recommended for concurrent request workloads).
- `MIGRATION_DATABASE_URL`: direct connection URL for Alembic migrations.

Put them only in `backend/.env`. Do not commit `.env` files or expose these values through `NEXT_PUBLIC_*` variables.

Example format (replace all placeholders):

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@YOUR-ENDPOINT-pooler.REGION.aws.neon.tech/DB?sslmode=require
MIGRATION_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@YOUR-ENDPOINT.REGION.aws.neon.tech/DB?sslmode=require
```

Run migrations from `backend/`:

```bash
alembic -c ../database/alembic.ini upgrade head
```

**Phase 1 migration note:** the initial migration creates empty logical schemas (`identity`, `election`, `ballot`, `audit`, `research`). Domain tables are intentionally deferred until their privacy boundaries and cryptographic data model are reviewed in Phase 2.

## 4. Deployment outline

### Vercel

- Import the repository into Vercel.
- Set Root Directory to `frontend`.
- Add `NEXT_PUBLIC_API_URL` with the deployed FastAPI base URL, e.g. `https://api.example.com`.
- Deploy the Next.js app.

### FastAPI host

- Deploy `backend/` as a Python web service.
- Build/install command: `pip install -r requirements.txt`.
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Add `DATABASE_URL`, `MIGRATION_DATABASE_URL`, `FRONTEND_ORIGINS` and environment-specific secrets in the provider's secret manager.
- Apply Alembic migrations as a release/deploy step, not automatically at every web-worker startup.

### Neon

- Use a restricted application role for runtime access.
- Keep a separate migration role/credential where practical.
- Enforce TLS (`sslmode=require`).
- Never use the Neon owner credential in browser code.

## 5. Phase status

- [x] Initial monorepo structure
- [x] Responsive public landing-page UI shell
- [x] FastAPI application and health endpoints
- [x] Neon SQLAlchemy configuration
- [x] Alembic migration scaffold and initial schema migration
- [x] Research-gap, architecture, threat-model and limitations documents
- [ ] Authentication and account roles
- [ ] Voter eligibility and registration workflow
- [ ] Biometric enrollment and presentation-attack detection
- [ ] Blind-signed anonymous credentials
- [ ] Anonymous ballot box and one-time nullifiers
- [ ] Encrypted tally and results
- [ ] Merkle audit log and independent verifier
- [ ] Research experiments and measured results

## 6. Important scope and safety note

AmanatVote is an academic prototype. Facial matching is not legal identity proof, a Merkle inclusion proof is not by itself proof of correct tallying, and blind signatures plus separated services do not by themselves guarantee anonymity against collusion or a global traffic observer. Do not use this prototype for a real public election.

See `docs/` for the research scope, architecture, threat model and limitations.
