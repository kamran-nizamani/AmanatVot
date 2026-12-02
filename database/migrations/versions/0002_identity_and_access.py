"""Add accounts, voter review, election eligibility and admin audit records.

Revision ID: 0002_identity_access
Revises: 0001_logical_schemas
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_identity_access"
down_revision = "0001_logical_schemas"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), server_default="voter", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('voter', 'admin', 'auditor')", name="ck_users_role"),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        schema="identity",
    )
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True, schema="identity")

    op.create_table(
        "voters",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("voter_identifier", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("review_note", sa.String(length=500), nullable=True),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="ck_voters_status"),
        sa.ForeignKeyConstraint(["user_id"], ["identity.users.id"], ondelete="CASCADE", name="fk_voters_user_id_users"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["identity.users.id"], ondelete="SET NULL", name="fk_voters_reviewed_by_users"),
        sa.PrimaryKeyConstraint("id", name="pk_voters"),
        sa.UniqueConstraint("user_id", name="uq_voters_user_id"),
        sa.UniqueConstraint("voter_identifier", name="uq_voters_voter_identifier"),
        schema="identity",
    )
    op.create_index("ix_voters_status_submitted", "voters", ["status", "submitted_at"], schema="identity")

    op.create_table(
        "elections",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("end_at > start_at", name="ck_elections_valid_window"),
        sa.CheckConstraint("status IN ('draft', 'scheduled', 'open', 'closed')", name="ck_elections_status"),
        sa.ForeignKeyConstraint(["created_by"], ["identity.users.id"], name="fk_elections_created_by_users"),
        sa.PrimaryKeyConstraint("id", name="pk_elections"),
        schema="election",
    )
    op.create_index("ix_elections_status_start", "elections", ["status", "start_at"], schema="election")

    op.create_table(
        "election_eligibility",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("election_id", sa.Uuid(), nullable=False),
        sa.Column("voter_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="eligible", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('eligible', 'revoked')", name="ck_election_eligibility_status"),
        sa.ForeignKeyConstraint(["election_id"], ["election.elections.id"], ondelete="CASCADE", name="fk_eligibility_election"),
        sa.ForeignKeyConstraint(["voter_id"], ["identity.voters.id"], ondelete="CASCADE", name="fk_eligibility_voter"),
        sa.PrimaryKeyConstraint("id", name="pk_election_eligibility"),
        sa.UniqueConstraint("election_id", "voter_id", name="uq_election_eligibility_voter"),
        schema="election",
    )
    op.create_index("ix_election_eligibility_voter", "election_eligibility", ["voter_id"], schema="election")

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("entity_id", sa.String(length=80), nullable=False),
        sa.Column("event_data", sa.JSON(), server_default=sa.text("'{}'::json"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["identity.users.id"], ondelete="SET NULL", name="fk_audit_actor_user"),
        sa.PrimaryKeyConstraint("id", name="pk_audit_logs"),
        schema="audit",
    )


def downgrade() -> None:
    op.drop_table("audit_logs", schema="audit")
    op.drop_index("ix_election_eligibility_voter", table_name="election_eligibility", schema="election")
    op.drop_table("election_eligibility", schema="election")
    op.drop_index("ix_elections_status_start", table_name="elections", schema="election")
    op.drop_table("elections", schema="election")
    op.drop_index("ix_voters_status_submitted", table_name="voters", schema="identity")
    op.drop_table("voters", schema="identity")
    op.drop_index("uq_users_email_lower", table_name="users", schema="identity")
    op.drop_table("users", schema="identity")
