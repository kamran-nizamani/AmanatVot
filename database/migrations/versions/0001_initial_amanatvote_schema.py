"""Initial AmanatVote 5-schema isolated Neon PostgreSQL migration."""
from pathlib import Path
from alembic import op

revision = "0001_initial_amanatvote"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    schema_sql = (Path(__file__).resolve().parents[2] / "schema.sql").read_text(encoding="utf-8")
    op.execute(schema_sql)

def downgrade() -> None:
    for schema in ("audit_schema", "ballot_schema", "credential_schema", "tally_schema", "identity_schema"):
        op.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE;")
