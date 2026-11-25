"""Preserve the legacy default conversation; add explicit page threads and edits."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "notebook_workspace_v1"
down_revision = "scoped_context_v2"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("notebook_assistant_threads", sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("notebook_assistant_threads", sa.Column("title", sa.String(120), nullable=False, server_default=""))
    op.drop_constraint("uq_notebook_assistant_scope", "notebook_assistant_threads", type_="unique")
    op.create_index("uq_notebook_assistant_default", "notebook_assistant_threads", ["owner_id", "workspace_id", "page_key"], unique=True, postgresql_where=sa.text("is_default"))
    op.create_index("idx_notebook_assistant_page", "notebook_assistant_threads", ["owner_id", "workspace_id", "page_key", "created_at", "id"])
    op.create_table("notebook_edit_proposals",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("thread_id", UUID(as_uuid=True), sa.ForeignKey("notebook_assistant_threads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("turn_id", UUID(as_uuid=True), sa.ForeignKey("notebook_assistant_turns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_key", sa.String(64), nullable=False), sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("operation", sa.String(12), nullable=False), sa.Column("base_hash", sa.String(64), nullable=False),
        sa.Column("start", sa.Integer(), nullable=False), sa.Column("end", sa.Integer(), nullable=False),
        sa.Column("original", sa.Text(), nullable=False), sa.Column("replacement", sa.Text(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="pending"),
        sa.Column("result_hash", sa.String(64)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("thread_id", "request_key", name="uq_notebook_proposal_request"),
        sa.CheckConstraint("operation IN ('insert', 'replace', 'delete', 'comment')", name="ck_notebook_proposal_operation"),
        sa.CheckConstraint("status IN ('pending', 'accepted', 'rejected')", name="ck_notebook_proposal_status"),
        sa.CheckConstraint('start >= 0 AND "end" >= start AND "end" <= 60000', name="ck_notebook_proposal_anchor"))
    op.create_index("idx_notebook_proposal_thread", "notebook_edit_proposals", ["thread_id", "created_at", "id"])


def downgrade():
    # Refuse a lossy rollback: never discard non-default user conversations.
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM notebook_assistant_threads WHERE NOT is_default)")):
        raise RuntimeError("Export/remove extra notebook threads explicitly before downgrade")
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM notebook_edit_proposals)")):
        raise RuntimeError("Export notebook proposals explicitly before downgrade")
    op.drop_table("notebook_edit_proposals")
    op.drop_index("idx_notebook_assistant_page", table_name="notebook_assistant_threads")
    op.drop_index("uq_notebook_assistant_default", table_name="notebook_assistant_threads")
    op.create_unique_constraint("uq_notebook_assistant_scope", "notebook_assistant_threads", ["owner_id", "workspace_id", "page_key"])
    op.drop_column("notebook_assistant_threads", "title")
    op.drop_column("notebook_assistant_threads", "is_default")
