"""Persist reviewed notebook citations without creating Chat messages."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = "notebook_evidence_v1"
down_revision = "notebook_assistant_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("notebook_assistant_turns", sa.Column(
        "evidence_json", pg.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")))


def downgrade():
    op.drop_column("notebook_assistant_turns", "evidence_json")
