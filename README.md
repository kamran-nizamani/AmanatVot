# AmanatVote

**A privacy-preserving, biometric-gated and independently auditable campus voting research prototype.**

AmanatVote explores how a voter's eligibility can be verified independently from an anonymous ballot, while producing verifiable evidence that accepted ballots were included in the election record.

> **Current status:** Phases 1 and 2 are implemented in the repository: project foundation, FastAPI health endpoints, Neon configuration, account registration/login/logout, server-side session revocation, role-based authorization, voter eligibility review, privileged account provisioning, and database migrations.
>
> **Not yet implemented:** Face enrollment/matching, liveness or presentation-attack detection, blind-signed credentials, anonymous ballot casting, encrypted tally, Merkle checkpoints, and end-to-end verifiable voting. Do not use this academic prototype for a real election.

## Technology

- **Frontend:** Next.js App Router, React, TypeScript, Tailwind CSS
- **Frontend hosting:** Vercel (root directory: `frontend`)
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2, Alembic, psycopg 3
- **Authentication:** Argon2id password hashing, short-lived JWT in HttpOnly cookie, CSRF double-submit protection, revocable server-side sessions
- **Database:** Neon PostgreSQL
- **Backend hosting:** Render or another Python-compatible host
- **Planned AI:** OpenCV, InsightFace/ArcFace, ONNX Runtime and a validated presentation-attack detection model
- **Planned privacy/audit:** blind-signed election credentials, election-scoped nullifiers, metadata minimisation, encrypted ballots and Merkle inclusion proofs

## Repository layout

```text
AmanatVot/
├── frontend/       # Next.js public site and role-based portals
├── backend/        # FastAPI app, services, models, schemas and tests
├── database/       # Alembic configuration and migrations
├── docs/           # Research, architecture, API and security documentation
├── experiments/    # Future biometric, privacy, integrity and concurrency tests
└── auditor/        # Future independent verification utility
```

## Run locally

### 1. Configure the backend

Requirements: Python 3.11+.

```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Set these values in `backend/.env`:

- `DATABASE_URL`: Neon pooled connection URL for runtime.
- `MIGRATION_DATABASE_URL`: Neon direct connection URL for Alembic.
- `JWT_SECRET`: unique random secret (at least 32 characters).
- `FRONTEND_ORIGINS`: exact frontend origin, e.g. `http://localhost:3000`.
- `ENVIRONMENT=development`.

Never commit `.env` or expose secrets in `NEXT_PUBLIC_*` variables.

### 2. Apply migrations

From the `backend/` directory:

```powershell
alembic -c ../database/alembic.ini upgrade head
```

### 3. Provision the first privileged account

Public registration can create voter accounts only. Create the first administrator/auditor using the trusted CLI after migrations:

```powershell
python -m app.scripts.create_privileged_user --name "Election Admin" --email "admin@example.test" --role admin
```

The command prompts for a password and stores only its Argon2id hash. Do not expose this CLI operation as a public API route.

### 4. Run FastAPI

```powershell
uvicorn app.main:app --reload --port 8000
```

- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- Health: `http://localhost:8000/api/v1/health`

### 5. Run the frontend

In another terminal:

```powershell
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000` in `frontend/.env.local`, then open `http://localhost:3000`.

## Phase 2 features

- Public registration always creates a `voter` account with `pending` eligibility.
- Email and synthetic campus voter identifiers have database uniqueness constraints.
- Passwords are hashed with Argon2id.
- Access JWTs are stored in HttpOnly cookies, not localStorage.
- CSRF double-submit protection is applied to state-changing routes.
- Server-side sessions can be revoked at logout.
- Admins can review pending voter registrations with a required reason for rejection.
- Auditor routes are role-protected and read-only.
- Administrative actions are written to audit logs without passwords, tokens, biometric data or ballot selections.
- Repeated failed logins are throttled using short-retention pseudonymous telemetry.
- Privileged accounts are created through a trusted CLI only.

## API overview

Base path: `/api/v1`

| Method | Route | Purpose |
|---|---|---|
| GET | `/auth/csrf` | Initialise CSRF token |
| POST | `/auth/register` | Create pending voter account |
| POST | `/auth/login` | Authenticate and set HttpOnly cookie |
| POST | `/auth/logout` | Revoke session and clear cookies |
| GET | `/auth/me` | Current account |
| GET | `/voters/me` | Voter eligibility status |
| GET | `/admin/summary` | Registration counts |
| GET | `/admin/voters` | Admin voter review queue |
| POST | `/admin/voters/{id}/decision` | Approve/reject registration |
| GET | `/auditor/profile` | Auditor role check |

## Testing

From `backend/`:

```powershell
$env:PYTHONPATH="."
pytest -q
```

The automated suite uses an in-memory SQLite database and covers registration, password hashing, CSRF, cookie authentication, session revocation, role separation, voter review and login throttling. It does not replace tests against a real Neon PostgreSQL project.

## Deployment

- **Vercel:** set root directory to `frontend`; configure `NEXT_PUBLIC_API_URL`.
- **FastAPI host:** deploy `backend/` separately with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- **Neon:** use the pooled connection for runtime and a direct connection for migrations.
- Configure production HTTPS origins, a unique JWT secret, secure cookies, and trusted edge/IP rate limiting before public deployment.

## Roadmap

- [x] Phase 1 — monorepo, public UI shell, FastAPI health endpoints, Neon configuration and research documentation.
- [x] Phase 2 — registration, login/logout, roles, voter approval, revocable sessions, migrations, tests and role portals.
- [ ] Phase 3 — face enrollment, face matching, liveness and presentation-attack detection.
- [ ] Phase 4 — reviewed blind-signed anonymous credentials and election-scoped nullifiers.
- [ ] Phase 5 — anonymous encrypted ballot service, metadata-aware batching and concurrency tests.
- [ ] Phase 6 — Merkle audit log, ballot inclusion proofs and independent auditor utility.
- [ ] Phase 7 — reproducible biometric/privacy/concurrency/integrity experiments and deployment hardening.

## Security and scope

AmanatVote is an **academic research prototype**, not a certified election system. Facial matching is not legal identity proof. A Merkle inclusion proof does not by itself prove a correct tally. Blind signatures, service separation and batching do not guarantee anonymity against colluding services or a global traffic observer. A non-biometric fallback is required. Do not use this prototype for a real public election.
