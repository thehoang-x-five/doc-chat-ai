"""Link an agent run to its atomically persisted assistant response.

Revision ID: agent_run_response_v1
Revises: learner_decision_p2_v1
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "agent_run_response_v1"
down_revision = "learner_decision_p2_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "agent_runs",
        sa.Column("response_message_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_agent_runs_response_message",
        "agent_runs",
        "messages",
        ["response_message_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "idx_agent_runs_response_message",
        "agent_runs",
        ["response_message_id"],
        unique=True,
    )
    op.add_column(
        "learning_observations",
        sa.Column("idempotency_key", sa.String(180), nullable=True),
    )
    op.create_index(
        "uq_learning_observations_idempotency",
        "learning_observations",
        ["idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_learning_observations_idempotency",
        table_name="learning_observations",
    )
    op.drop_column("learning_observations", "idempotency_key")
    op.drop_index("idx_agent_runs_response_message", table_name="agent_runs")
    op.drop_constraint("fk_agent_runs_response_message", "agent_runs", type_="foreignkey")
    op.drop_column("agent_runs", "response_message_id")
