"""Add content-free, centrally persisted execution diagnostics."""
from alembic import op
import sqlalchemy as sa

revision = "execution_store_v1"
down_revision = "notebook_workspace_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("ai_execution_spans",
        sa.Column("span_id", sa.String(32), primary_key=True),
        sa.Column("trace_id", sa.String(36), nullable=False),
        sa.Column("parent_span_id", sa.String(32)),
        sa.Column("instance_id", sa.String(32), nullable=False),
        sa.Column("surface", sa.String(16), nullable=False),
        sa.Column("operation", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("error_code", sa.String(24), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("duration_ms", sa.Float()),
        sa.CheckConstraint("surface IN ('chat','agent','group','notebook','study')", name="ck_ai_execution_surface"),
        sa.CheckConstraint("operation IN ('completion','stream','adapter','tool')", name="ck_ai_execution_operation"),
        sa.CheckConstraint("status IN ('running','succeeded','failed','cancelled')", name="ck_ai_execution_status"),
        sa.CheckConstraint("duration_ms IS NULL OR (duration_ms >= 0 AND duration_ms <= 86400000)", name="ck_ai_execution_duration"))
    op.create_index("idx_ai_execution_trace", "ai_execution_spans", ["trace_id", "started_at", "span_id"])
    op.create_index("idx_ai_execution_time", "ai_execution_spans", ["started_at"])
    op.create_table("ai_execution_instances",
        sa.Column("instance_id", sa.String(32), primary_key=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("queued", sa.Integer(), nullable=False),
        sa.Column("dropped", sa.BigInteger(), nullable=False),
        sa.Column("write_failures", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("queued >= 0 AND dropped >= 0 AND write_failures >= 0", name="ck_ai_instance_counts"))
    op.create_table("ai_execution_alerts",
        sa.Column("alert_key", sa.String(120), primary_key=True),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("surface", sa.String(16), nullable=False),
        sa.Column("operation", sa.String(16), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("observed", sa.Float(), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=False),
        sa.Column("sample_count", sa.Integer(), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True)))
    op.create_index("idx_ai_alert_time", "ai_execution_alerts", ["window_start"])
    op.create_table("ai_execution_maintenance",
        sa.Column("key", sa.String(16), primary_key=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("spans_deleted", sa.BigInteger(), nullable=False),
        sa.Column("alerts_deleted", sa.BigInteger(), nullable=False),
        sa.Column("instances_deleted", sa.BigInteger(), nullable=False))


def downgrade():
    # Operational receipts are user data too; never silently discard them.
    for table in ("ai_execution_spans", "ai_execution_instances", "ai_execution_alerts", "ai_execution_maintenance"):
        if op.get_bind().scalar(sa.text(f"SELECT EXISTS (SELECT 1 FROM {table})")):
            raise RuntimeError("Export and explicitly remove execution diagnostics before downgrade")
    for table in ("ai_execution_maintenance", "ai_execution_alerts", "ai_execution_instances", "ai_execution_spans"):
        op.drop_table(table)
