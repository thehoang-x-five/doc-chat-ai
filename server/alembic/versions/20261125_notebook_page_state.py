"""Add private page anchors and idempotent draft promotion receipts."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = "notebook_anchor_v1"
down_revision = "team_task_store_v1"
branch_labels = depends_on = None


def upgrade():
    op.create_table("notebook_page_states",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("workspace_id", UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("page_key", sa.String(42), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("page_hash", sa.String(64), nullable=False),
        sa.Column("anchors_json", JSONB(), nullable=False),
        sa.Column("promotion_json", JSONB(), nullable=False),
        sa.UniqueConstraint("owner_id", "workspace_id", "page_key", name="uq_notebook_page_state"))


def downgrade():
    op.drop_table("notebook_page_states")
