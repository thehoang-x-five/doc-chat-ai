"""Add explicit workspace tool policy.

Revision ID: workspace_tool_policy_v1
Revises: chunk_provenance_v2
"""

from alembic import op
import sqlalchemy as sa


revision = "workspace_tool_policy_v1"
down_revision = "chunk_provenance_v2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "workspaces",
        sa.Column(
            "allow_function_calling",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade() -> None:
    op.drop_column("workspaces", "allow_function_calling")
