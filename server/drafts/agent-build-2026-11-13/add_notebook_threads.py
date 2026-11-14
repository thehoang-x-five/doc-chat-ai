"""Owner-private Notebook threads and explicitly reviewed Markdown proposals."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = "notebook_threads_v1"
down_revision = "agent_memory_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("notebook_page_states",
        sa.Column("page_id", sa.Integer(), sa.ForeignKey("memori_entity_facts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("revision", sa.Integer(), nullable=False), sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("blocks_json", pg.JSONB(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("revision >= 1", name="ck_notebook_page_revision"))
    op.create_table("notebook_threads",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("workspace_id", pg.UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("page_id", sa.Integer(), sa.ForeignKey("memori_entity_facts.id", ondelete="SET NULL")),
        sa.Column("conversation_id", pg.UUID(as_uuid=True), sa.ForeignKey("conversations.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("agent_id", pg.UUID(as_uuid=True), sa.ForeignKey("agent_definitions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(160), nullable=False), sa.Column("initial_page_hash", sa.String(64), nullable=False),
        sa.Column("anchor_json", pg.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_notebook_threads_page_owner", "notebook_threads", ["workspace_id", "owner_id", "page_id", "created_at"])
    op.create_table("notebook_proposals",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("thread_id", pg.UUID(as_uuid=True), sa.ForeignKey("notebook_threads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("creator_run_id", pg.UUID(as_uuid=True), nullable=False), sa.Column("creator_agent_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("base_revision", sa.Integer(), nullable=False), sa.Column("base_hash", sa.String(64), nullable=False),
        sa.Column("block_id", sa.String(36)), sa.Column("operation", sa.String(16), nullable=False),
        sa.Column("markdown", sa.Text(), nullable=False), sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False), sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("operation IN ('insert', 'replace', 'delete', 'comment')", name="ck_notebook_proposal_operation"),
        sa.CheckConstraint("status IN ('pending', 'accepted', 'rejected')", name="ck_notebook_proposal_status"))
    op.create_index("ix_notebook_proposals_thread", "notebook_proposals", ["thread_id", "created_at"])


def downgrade():
    op.drop_table("notebook_proposals")
    op.drop_table("notebook_threads")
    op.drop_table("notebook_page_states")
