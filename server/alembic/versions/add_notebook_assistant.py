"""Private notebook assistant threads and completed-turn idempotency receipts."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = "notebook_assistant_v1"
down_revision = "reviewed_agent_memory_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("notebook_assistant_threads",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("workspace_id", pg.UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("page_key", sa.String(42), nullable=False),
        sa.Column("revision", sa.BigInteger(), nullable=False),
        sa.Column("reset_revision", sa.BigInteger(), nullable=False),
        sa.Column("page_hash", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("owner_id", "workspace_id", "page_key", name="uq_notebook_assistant_scope"),
        sa.CheckConstraint("revision >= 0 AND reset_revision >= 0 AND reset_revision <= revision", name="ck_notebook_assistant_revision"))
    op.create_table("notebook_assistant_turns",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_message_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("thread_id", pg.UUID(as_uuid=True), sa.ForeignKey("notebook_assistant_threads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revision", sa.BigInteger(), nullable=False),
        sa.Column("idempotency_hash", sa.String(64), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("question", sa.Text()),
        sa.Column("answer", sa.Text()),
        sa.Column("page_hash", sa.String(64), nullable=False),
        sa.Column("model", sa.String(200), nullable=False),
        sa.Column("provider", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("thread_id", "idempotency_hash", name="uq_notebook_assistant_idempotency"),
        sa.UniqueConstraint("thread_id", "revision", name="uq_notebook_assistant_turn_revision"),
        sa.CheckConstraint("revision > 0", name="ck_notebook_assistant_turn_revision"),
        sa.CheckConstraint("(question IS NULL AND answer IS NULL) OR (question IS NOT NULL AND answer IS NOT NULL AND length(question) BETWEEN 1 AND 900 AND length(answer) BETWEEN 1 AND 24000)", name="ck_notebook_assistant_completed_pair"))


def downgrade():
    op.drop_table("notebook_assistant_turns")
    op.drop_table("notebook_assistant_threads")
