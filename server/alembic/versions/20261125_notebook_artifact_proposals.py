"""Freeze authorized learning references with notebook proposals."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "notebook_artifact_v1"
down_revision = "notebook_anchor_v1"
branch_labels = depends_on = None


def upgrade():
    op.add_column("notebook_edit_proposals", sa.Column("artifact_json", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")))


def downgrade():
    op.drop_column("notebook_edit_proposals", "artifact_json")
