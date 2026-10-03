"""Add a durable reader fence for graph publication.

Revision ID: graph_publication_fence_v1
Revises: learning_obs_source_idx_v1
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "graph_publication_fence_v1"
down_revision = "learning_obs_source_idx_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workspace_graph_publications",
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="stable", nullable=False),
        sa.Column("publishing_job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["publishing_job_id"], ["jobs.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("workspace_id"),
        sa.CheckConstraint(
            "status IN ('stable', 'publishing', 'failed')",
            name="ck_workspace_graph_publication_status",
        ),
    )
    op.create_index(
        "idx_workspace_graph_publications_status",
        "workspace_graph_publications",
        ["status", "updated_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "idx_workspace_graph_publications_status",
        table_name="workspace_graph_publications",
    )
    op.drop_table("workspace_graph_publications")
