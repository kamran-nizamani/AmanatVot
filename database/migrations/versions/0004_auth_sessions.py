"""Persist access sessions so logout revokes the server-side session.

Revision ID: 0004_auth_sessions
Revises: 0003_login_attempts
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_auth_sessions"
down_revision = "0003_login_attempts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["identity.users.id"], ondelete="CASCADE", name="fk_auth_sessions_user"),
        sa.PrimaryKeyConstraint("id", name="pk_auth_sessions"),
        schema="identity",
    )
    op.create_index("ix_auth_sessions_user_expiry", "auth_sessions", ["user_id", "expires_at"], schema="identity")


def downgrade() -> None:
    op.drop_index("ix_auth_sessions_user_expiry", table_name="auth_sessions", schema="identity")
    op.drop_table("auth_sessions", schema="identity")
