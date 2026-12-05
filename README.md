# AmanatVote

**A Privacy-Preserving, Biometric-Gated, and Independently Auditable Electronic Voting Research Prototype.**

## Overview
AmanatVote integrates six research-driven components in a modular monorepo:
1. **Biometric Identity Gateway** (`backend/identity_service/`): Face quality analysis, multi-cue Presentation Attack Detection (PAD), ONNX/OpenCV face embedding verification, attempt throttling, and accessible manual-review fallback.
2. **Anonymous Credential Issuer** (`backend/credential_service/`): 2048-bit Blind RSA credential issuance so the issuer verifies eligibility without learning the unblinded token serial.
3. **Metadata-Aware Anonymous Ballot Box** (`backend/ballot_service/`): Identity-free ballot submission, election-specific nullifier uniqueness, hybrid ballot encryption, and configurable randomized batching.
4. **Anonymous Encrypted Voting & Tally Engine** (`backend/tally_service/`): Election lifecycle, candidate registration, and post-close authorized decryption/tallying.
5. **Independent Merkle Audit Engine & Standalone Auditor** (`backend/audit_service/`, `auditor/verify_election.py`): Append-only ballot commitments, Ed25519-signed Merkle roots, inclusion proofs, and tamper detection.
6. **Reproducible Research Experiment Framework** (`experiments/`): Benchmarks for biometric/PAD calibration, timing-correlation privacy leakage (Baseline A vs. Blind Unbatched B vs. Blind Batched C), concurrent double-voting, and Merkle tamper detection.

## Quickstart (Local Development & Testing)
```bash
# 1. Install backend dependencies
cd backend && pip install -r requirements.txt

# 1b. Secrets. Services are fail-closed (AMANATVOTE_ENV defaults to production) and refuse to start
#     without them. Generate real ones:    python scripts/generate_keys.py
#     For local development/tests only:    export AMANATVOTE_ENV=development   (insecure deterministic keys)
#     Encrypt election keys created by older versions:  python scripts/encrypt_election_keys.py

# 2. Run database migrations against Neon PostgreSQL
export DATABASE_URL="postgresql://user:pass@ep-xxx.neon.tech/amanatvote?sslmode=require"
(cd ../database && alembic upgrade head)

# 3. Run the test suite (needs a PostgreSQL DATABASE_URL; DB tests are skipped without one,
#    and they DROP and recreate the five AmanatVote schemas, so use a scratch database)
python3 -m pytest -q

# 4. Run reproducible research experiments
python3 ../experiments/run_all.py

# 5. Run standalone independent auditor
python3 ../auditor/verify_election.py --bundle ../experiments/results/sample_audit_bundle.json
```

## Frontend (Next.js)
```bash
# API gateway for local development (all five services on one port)
cd backend && DATABASE_URL=... CORS_ORIGINS=http://localhost:3000 uvicorn gateway:app --port 8000

cd frontend && npm install
NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run dev      # http://localhost:3000
npm run typecheck && npm run build
```
Voter, admin, auditor and research pages call the real API. The voter's blind-credential generation and the auditor's Merkle/Ed25519 verification run in the browser. Research pages render `experiments/results/*.json` (copied in by `npm run sync:results`), each labelled with its data source.

### Creating admin / auditor accounts
Public registration creates **voter accounts only**; asking for another role returns 403. Create the first admin from the server:
```bash
cd backend && DATABASE_URL=... python scripts/create_account.py --email admin@campus.edu --role admin   # prompts for the password
```
An existing admin can then create further admin/auditor/researcher accounts with `POST /api/v1/identity/users`; each creation is written to the audit log. Passwords must be at least 12 characters.

## Documentation
See `docs/` for `RESEARCH_GAP.md`, `RELATED_WORK.md`, `ARCHITECTURE.md`, `THREAT_MODEL.md`, `DATABASE.md`, `API_DOCUMENTATION.md`, `EXPERIMENTAL_METHODOLOGY.md`, `SECURITY.md`, and `LIMITATIONS.md`.
