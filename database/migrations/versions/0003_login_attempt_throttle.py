"""Add short-retention pseudonymous login failure tracking.

Revision ID: 0003_login_attempts
Revises: 0002_identity_access
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_login_attempts"
down_revision = "0002_identity_access"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "login_attempts",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("email_key", sa.String(length=64), nullable=False),
        sa.Column("succeeded", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("attempted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_login_attempts"),
        schema="identity",
    )
    op.create_index("ix_login_attempts_key_time", "login_attempts", ["email_key", "attempted_at"], schema="identity")


def downgrade() -> None:
    op.drop_index("ix_login_attempts_key_time", table_name="login_attempts", schema="identity")
    op.drop_table("login_attempts", schema="identity")
