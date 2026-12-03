-- AmanatVote Neon PostgreSQL Schema & Restricted Role Isolation
CREATE SCHEMA IF NOT EXISTS identity_schema;
CREATE SCHEMA IF NOT EXISTS credential_schema;
CREATE SCHEMA IF NOT EXISTS ballot_schema;
CREATE SCHEMA IF NOT EXISTS tally_schema;
CREATE SCHEMA IF NOT EXISTS audit_schema;

DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'identity_role') THEN CREATE ROLE identity_role; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'credential_role') THEN CREATE ROLE credential_role; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ballot_role') THEN CREATE ROLE ballot_role; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'tally_role') THEN CREATE ROLE tally_role; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'audit_role') THEN CREATE ROLE audit_role; END IF;
END $$;


-- Let the owner login switch into each service role (PostgreSQL 16 no longer grants SET automatically).
DO $$
DECLARE r TEXT;
BEGIN
  FOREACH r IN ARRAY ARRAY['identity_role','credential_role','ballot_role','tally_role','audit_role'] LOOP
    BEGIN
      EXECUTE format('GRANT %I TO CURRENT_USER WITH INHERIT FALSE, SET TRUE', r);
    EXCEPTION WHEN OTHERS THEN NULL;
    END;
  END LOOP;
END $$;

CREATE TABLE IF NOT EXISTS identity_schema.users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('voter', 'admin', 'auditor', 'researcher')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS identity_schema.voters (
    id TEXT PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL REFERENCES identity_schema.users(id) ON DELETE CASCADE,
    student_or_voter_code TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    enrollment_status TEXT NOT NULL DEFAULT 'pending' CHECK (enrollment_status IN ('pending', 'enrolled', 'suspended')),
    biometric_verified_at TIMESTAMPTZ,
    fallback_approved BOOLEAN NOT NULL DEFAULT FALSE,
    fallback_reason TEXT,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS identity_schema.face_templates (
    id TEXT PRIMARY KEY,
    voter_id TEXT UNIQUE NOT NULL REFERENCES identity_schema.voters(id) ON DELETE CASCADE,
    encrypted_embedding TEXT NOT NULL,
    nonce_b64 TEXT NOT NULL,
    embedding_backend TEXT NOT NULL,
    quality_score DOUBLE PRECISION NOT NULL,
    pad_score DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS identity_schema.verification_logs (
    id TEXT PRIMARY KEY,
    voter_id TEXT NOT NULL REFERENCES identity_schema.voters(id) ON DELETE CASCADE,
    method TEXT NOT NULL CHECK (method IN ('biometric', 'manual_fallback')),
    similarity_score DOUBLE PRECISION,
    quality_score DOUBLE PRECISION,
    pad_score DOUBLE PRECISION,
    pad_passed BOOLEAN NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('accepted', 'rejected_pad', 'rejected_match', 'rejected_quality', 'throttled', 'fallback_approved')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tally_schema.elections (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'open', 'closed', 'tallied')),
    batch_size INTEGER NOT NULL DEFAULT 5,
    batch_window_sec INTEGER NOT NULL DEFAULT 30,
    blind_public_key_pem TEXT NOT NULL,
    blind_private_key_pem TEXT NOT NULL,
    tally_public_key_pem TEXT NOT NULL,
    tally_private_key_pem TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    opened_at TIMESTAMPTZ,
    closed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS tally_schema.candidates (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL REFERENCES tally_schema.elections(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    manifesto TEXT NOT NULL DEFAULT '',
    ballot_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS tally_schema.election_results (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL REFERENCES tally_schema.elections(id) ON DELETE CASCADE,
    candidate_id TEXT NOT NULL REFERENCES tally_schema.candidates(id) ON DELETE CASCADE,
    vote_count INTEGER NOT NULL DEFAULT 0,
    tallied_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (election_id, candidate_id)
);

CREATE TABLE IF NOT EXISTS credential_schema.election_eligibility (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL,
    voter_id TEXT NOT NULL,
    is_eligible BOOLEAN NOT NULL DEFAULT TRUE,
    granted_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (election_id, voter_id)
);

CREATE TABLE IF NOT EXISTS credential_schema.credential_issuance (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL,
    voter_id TEXT NOT NULL,
    blinded_request_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'issued' CHECK (status IN ('issued', 'revoked')),
    issued_at_bucket TIMESTAMPTZ NOT NULL,
    UNIQUE (election_id, voter_id)
);

CREATE TABLE IF NOT EXISTS credential_schema.credential_audit (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    blinded_request_hash TEXT,
    outcome TEXT NOT NULL,
    created_at_bucket TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS ballot_schema.ballot_batches (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL,
    batch_sequence INTEGER NOT NULL,
    ballot_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'flushed', 'committed')),
    window_start_bucket TIMESTAMPTZ NOT NULL,
    flushed_at_bucket TIMESTAMPTZ,
    UNIQUE (election_id, batch_sequence)
);

CREATE TABLE IF NOT EXISTS ballot_schema.spent_nullifiers (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL,
    nullifier_hash TEXT NOT NULL,
    spent_at_bucket TIMESTAMPTZ NOT NULL,
    UNIQUE (election_id, nullifier_hash)
);

CREATE TABLE IF NOT EXISTS ballot_schema.anonymous_ballots (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL,
    batch_id TEXT REFERENCES ballot_schema.ballot_batches(id),
    nullifier_hash TEXT NOT NULL UNIQUE,
    encrypted_ballot TEXT NOT NULL,
    commitment_hash TEXT NOT NULL UNIQUE,
    submitted_at_bucket TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_schema.merkle_checkpoints (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL,
    batch_id TEXT NOT NULL UNIQUE,
    merkle_root TEXT NOT NULL,
    leaf_count INTEGER NOT NULL,
    signature_b64 TEXT NOT NULL,
    auditor_public_key_pem TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_schema.merkle_commitments (
    id TEXT PRIMARY KEY,
    election_id TEXT NOT NULL,
    batch_id TEXT NOT NULL,
    leaf_index INTEGER NOT NULL,
    commitment_hash TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (batch_id, leaf_index)
);

CREATE TABLE IF NOT EXISTS audit_schema.audit_logs (
    id TEXT PRIMARY KEY,
    service_name TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_id TEXT,
    actor_role TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT USAGE ON SCHEMA identity_schema TO identity_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA identity_schema TO identity_role;
GRANT USAGE ON SCHEMA credential_schema TO credential_role;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA credential_schema TO credential_role;
GRANT UPDATE ON credential_schema.election_eligibility TO credential_role;
GRANT USAGE ON SCHEMA ballot_schema TO ballot_role;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA ballot_schema TO ballot_role;
-- Ballots and spent nullifiers are append-only: only batch bookkeeping may be updated.
GRANT UPDATE ON ballot_schema.ballot_batches TO ballot_role;
GRANT USAGE ON SCHEMA tally_schema TO tally_role;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA tally_schema TO tally_role;
GRANT USAGE ON SCHEMA audit_schema TO audit_role;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA audit_schema TO audit_role;
