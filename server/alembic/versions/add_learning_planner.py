"""Personal learning board and timezone-aware calendar.

Revision ID: learning_planner_v1
Revises: ingestion_product_guards_v1
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = "learning_planner_v1"
down_revision = "ingestion_product_guards_v1"
branch_labels = None
depends_on = None


def upgrade():
    common = lambda: [
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("workspace_id", pg.UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]
    op.create_table("learning_tasks", *common(),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("due_date", sa.Date()), sa.Column("archived", sa.Boolean(), nullable=False),
        sa.Column("link_kind", sa.String(30)), sa.Column("link_id", pg.UUID(as_uuid=True)),
        sa.CheckConstraint("status IN ('todo','doing','done')", name="ck_learning_task_status"),
    )
    op.create_index("idx_learning_tasks_scope", "learning_tasks", ["user_id", "workspace_id", "archived", "due_date"])
    op.create_table("learning_calendar_events", *common(),
        sa.Column("start", sa.String(40), nullable=False), sa.Column("end", sa.String(40), nullable=False),
        sa.Column("tzid", sa.String(80), nullable=False), sa.Column("all_day", sa.Boolean(), nullable=False),
        sa.Column("rrule", sa.String(500)), sa.Column("excluded_keys", pg.JSONB(), nullable=False),
        sa.Column("reminders", pg.JSONB(), nullable=False),
        sa.Column("task_id", pg.UUID(as_uuid=True), sa.ForeignKey("learning_tasks.id", ondelete="SET NULL")),
        sa.Column("parent_id", pg.UUID(as_uuid=True), sa.ForeignKey("learning_calendar_events.id", ondelete="CASCADE")),
        sa.Column("occurrence_key", sa.String(40)),
        sa.UniqueConstraint("parent_id", "occurrence_key", name="uq_learning_calendar_override"),
    )
    op.create_index("idx_learning_calendar_scope", "learning_calendar_events", ["user_id", "workspace_id"])


def downgrade():
    op.drop_table("learning_calendar_events")
    op.drop_table("learning_tasks")
