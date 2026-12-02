# AmanatVote

**A privacy-preserving, biometric-gated and independently auditable campus voting research prototype.**

AmanatVote investigates how biometric voter eligibility can be separated from anonymous ballot submission, while preserving verifiable evidence that accepted ballots were included in an election record.

> **Status:** Phase 1 foundation is committed in this repository. The public website is currently a visual frontend shell; the backend currently exposes health/readiness endpoints. Authentication, biometric verification, anonymous credentials, ballot casting and independent audit are implemented only in later development phases and must not be assumed available unless this README says so.

## Architecture and technology

- **Frontend:** Next.js App Router, React, TypeScript and Tailwind CSS
- **Frontend deployment:** Vercel (root directory: `frontend`)
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2, Alembic and psycopg 3
- **Backend deployment:** Render or another Python-compatible host
- **Database:** Neon PostgreSQL
- **Planned AI:** OpenCV, InsightFace/ArcFace, ONNX Runtime and a validated presentation-attack detection model
- **Planned privacy and audit:** blind-signed election credentials, election-scoped nullifiers, metadata minimisation, encrypted ballots and Merkle inclusion proofs

## Repository layout

```text
AmanatVot/
├── frontend/       # Next.js application
├── backend/        # FastAPI service
├── database/       # Alembic configuration and migrations
├── docs/           # Research, architecture, API and security documentation
├── experiments/    # Research evaluation work (future phases)
└── auditor/        # Independent verification utility (future phases)
```

## Run locally

### Frontend

Requirements: Node.js 20.9+ and npm.

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`.

The current homepage is a responsive design shell. It does not yet authenticate users, access a camera, issue voting credentials or submit ballots.

### Backend

Requirements: Python 3.11+.

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Health endpoints:

- `GET http://localhost:8000/api/v1/health`
- `GET http://localhost:8000/api/v1/health/database`

The database health endpoint reports `not_configured` until a valid Neon connection string is configured. It does not expose credentials or raw driver errors.

## Configure Neon PostgreSQL

Create a Neon project and copy its connection strings from the Neon dashboard.

Configure backend environment variables in `backend/.env`:

- `DATABASE_URL`: pooled connection URL for application runtime.
- `MIGRATION_DATABASE_URL`: direct connection URL for Alembic migrations.
- `FRONTEND_ORIGINS`: comma-separated allowed frontend origins.
- `ENVIRONMENT`: `development` or `production`.

Use TLS (`sslmode=require`). Keep credentials server-side; never put Neon credentials in `NEXT_PUBLIC_*` variables or commit an actual `.env` file.

Run migrations from the repository root:

```bash
cd backend
alembic -c ../database/alembic.ini upgrade head
```

The first migration creates the logical PostgreSQL schemas used to organise the later identity, election, ballot, audit and research components. It does not create a complete voting data model.

## Deployment outline

### Vercel

1. Import this GitHub repository.
2. Set Root Directory to `frontend`.
3. Set `NEXT_PUBLIC_API_URL` to the deployed FastAPI base URL.
4. Deploy the Next.js frontend.

### FastAPI host

Deploy `backend/` as a Python web service.

- Install command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Configure secrets and Neon URLs using the hosting provider's environment-variable manager.
- Apply Alembic migrations as a controlled release step, not independently in every application worker.

## Development roadmap

- [x] **Phase 1 — Foundation:** monorepo structure, public UI shell, FastAPI health endpoints, Neon connection configuration, Alembic scaffold and initial architecture/security documentation.
- [ ] **Phase 2 — Identity and access:** account registration, authentication, roles, voter eligibility and administrative approval.
- [ ] **Phase 3 — Biometric gateway:** face enrollment, matching, liveness/PAD evaluation and an accessible fallback.
- [ ] **Phase 4 — Anonymous credentials:** reviewed blind-signature protocol and election-scoped one-time credentials.
- [ ] **Phase 5 — Ballot service:** encrypted anonymous ballot submission, nullifier enforcement, batching and concurrency tests.
- [ ] **Phase 6 — Integrity and research:** Merkle checkpoints, independent verifier, privacy experiments and reproducible performance reports.
- [ ] **Deployment and validation:** Vercel, Python backend hosting, Neon integration, automated tests and security review.

## Research evaluation

The project is designed to compare a conventional biometric-login voting baseline with separated identity/ballot services, blind-signed credentials and configurable batching. Planned measurements include FAR, FRR, EER, APCER/BPCER, latency, duplicate-submission behaviour, timing-correlation linkage and Merkle tamper detection.

No benchmark numbers should be reported until produced by reproducible experiments against a documented dataset and test setup.

## Security and scope

AmanatVote is an **academic research prototype**, not a certified election system. Facial matching is not legal identity proof. A Merkle inclusion proof does not by itself prove a correct tally. Blind signatures, service separation and batching do not guarantee anonymity against colluding services or a global traffic observer. The system must provide a non-biometric fallback and must not be used to conduct a real public election.

See `docs/` for the research gap, related-work review plan, architecture, threat model, security baseline, experimental methodology and known limitations.
