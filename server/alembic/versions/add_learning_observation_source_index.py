"""Index canonical learner sources across the complete observation history.

Revision ID: learning_obs_source_idx_v1
Revises: agent_run_response_v1
"""

from alembic import op
import sqlalchemy as sa


revision = "learning_obs_source_idx_v1"
down_revision = "agent_run_response_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "idx_learning_observations_scope_source",
        "learning_observations",
        ["user_id", "workspace_id", "source_id"],
        unique=False,
        postgresql_where=sa.text("source_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "idx_learning_observations_scope_source",
        table_name="learning_observations",
    )
