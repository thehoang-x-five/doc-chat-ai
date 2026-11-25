"""Add task/attempt persistence without backfilling or replaying historical runs."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, UUID

revision = "team_task_store_v1"
down_revision = "execution_store_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("agent_team_tasks",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("root_run_id", UUID(as_uuid=True), sa.ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("task_key", sa.String(40)),
        sa.Column("requester_id", UUID(as_uuid=True), nullable=False),
        sa.Column("requested_assignee_id", UUID(as_uuid=True)),
        sa.Column("assignee_id", UUID(as_uuid=True)),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("expected_output", sa.String(1000), nullable=False),
        sa.Column("depends_on", ARRAY(UUID(as_uuid=True)), nullable=False, server_default="{}"),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("phase", sa.String(24), nullable=False),
        sa.Column("reason", sa.String(64)),
        sa.Column("result_exchange_id", UUID(as_uuid=True)),
        sa.Column("result_event_id", UUID(as_uuid=True)),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("root_run_id", "task_key", name="uq_agent_team_task_key"),
        sa.CheckConstraint("status IN ('queued','running','completed','waiting_human','deferred','blocked','failed','cancelled','interrupted')", name="ck_team_task_status"),
        sa.CheckConstraint("revision >= 1 AND cardinality(depends_on) <= 12", name="ck_team_task_revision"),
        sa.CheckConstraint("status != 'completed' OR (result_exchange_id IS NOT NULL AND result_event_id IS NOT NULL)", name="ck_team_task_result"))
    op.create_index("idx_agent_team_tasks_root", "agent_team_tasks", ["root_run_id", "created_at", "id"])
    op.create_table("agent_team_task_attempts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("task_id", UUID(as_uuid=True), sa.ForeignKey("agent_team_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_run_id", UUID(as_uuid=True), sa.ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("lease_token", UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("error_code", sa.String(64)),
        sa.UniqueConstraint("task_id", "attempt", name="uq_agent_team_attempt"),
        sa.UniqueConstraint("actor_run_id", name="uq_agent_team_attempt_actor"),
        sa.CheckConstraint("attempt >= 1", name="ck_team_attempt_number"),
        sa.CheckConstraint("status IN ('active','completed','waiting_human','deferred','failed','cancelled','interrupted')", name="ck_team_attempt_status"))
    op.create_index("uq_agent_team_active_attempt", "agent_team_task_attempts", ["task_id"], unique=True, postgresql_where=sa.text("status = 'active'"))
    op.create_index("idx_agent_team_attempt_lease", "agent_team_task_attempts", ["status", "lease_expires_at"])


def downgrade():
    for table in ("agent_team_task_attempts", "agent_team_tasks"):
        if op.get_bind().scalar(sa.text(f"SELECT EXISTS (SELECT 1 FROM {table})")):
            raise RuntimeError("Export and explicitly remove team task receipts before downgrade")
    op.drop_table("agent_team_task_attempts")
    op.drop_table("agent_team_tasks")
