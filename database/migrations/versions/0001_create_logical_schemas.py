"""Create empty logical database schemas for AmanatVote Phase 1.

Revision ID: 0001_logical_schemas
Revises:
Create Date: 2026-12-02
"""
from alembic import op

revision = "0001_logical_schemas"
down_revision = None
branch_labels = None
depends_on = None

SCHEMAS = ("identity", "election", "ballot", "audit", "research")


def upgrade() -> None:
    for schema in SCHEMAS:
        op.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')


def downgrade() -> None:
    # Only drop the empty schemas. Future migrations must remove their own objects first.
    for schema in reversed(SCHEMAS):
        op.execute(f'DROP SCHEMA IF EXISTS "{schema}"')
