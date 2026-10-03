"""Add exclusive Agent recovery leases and durable decision idempotency.

Revision ID: agent_recovery_lease_v1
Revises: model_schema_quality_v1
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "agent_recovery_lease_v1"
down_revision = "model_schema_quality_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("agent_runs", sa.Column("recovery_lease_owner", sa.String(160)))
    op.add_column(
        "agent_runs",
        sa.Column("recovery_lease_token", postgresql.UUID(as_uuid=True)),
    )
    op.add_column(
        "agent_runs",
        sa.Column("recovery_lease_expires_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "agent_runs",
        sa.Column("recovery_heartbeat_at", sa.DateTime(timezone=True)),
    )
    op.create_index(
        "idx_agent_runs_recovery_lease",
        "agent_runs",
        ["status", "recovery_lease_expires_at"],
    )
    op.add_column(
        "agent_decisions",
        sa.Column("idempotency_key", sa.String(64)),
    )
    op.create_unique_constraint(
        "uq_agent_decisions_idempotency_key",
        "agent_decisions",
        ["idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_agent_decisions_idempotency_key",
        "agent_decisions",
        type_="unique",
    )
    op.drop_column("agent_decisions", "idempotency_key")
    op.drop_index("idx_agent_runs_recovery_lease", table_name="agent_runs")
    op.drop_column("agent_runs", "recovery_heartbeat_at")
    op.drop_column("agent_runs", "recovery_lease_expires_at")
    op.drop_column("agent_runs", "recovery_lease_token")
    op.drop_column("agent_runs", "recovery_lease_owner")
