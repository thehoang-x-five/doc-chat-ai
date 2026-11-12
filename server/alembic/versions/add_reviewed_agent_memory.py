"""Reviewed Agent/group memory and metadata-only audit."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = "reviewed_agent_memory_v1"
down_revision = "agent_appearance_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("agent_memory_entries",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("workspace_id", pg.UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("agent_id", pg.UUID(as_uuid=True)),
        sa.Column("conversation_id", pg.UUID(as_uuid=True)),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("provenance_json", pg.JSONB(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["agent_id", "workspace_id"], ["agent_definitions.id", "agent_definitions.workspace_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["conversation_id", "workspace_id"], ["conversations.id", "conversations.workspace_id"], ondelete="CASCADE"),
        sa.CheckConstraint("(agent_id IS NULL) <> (conversation_id IS NULL)", name="ck_agent_memory_one_scope"),
        sa.CheckConstraint("status IN ('pending','approved','rejected','deleted')", name="ck_agent_memory_status"),
        sa.CheckConstraint("revision >= 1", name="ck_agent_memory_revision"))
    op.create_index("idx_agent_memory_scope", "agent_memory_entries", ["owner_id", "workspace_id", "agent_id", "conversation_id", "status"])
    op.create_table("agent_memory_audit",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("entry_id", pg.UUID(as_uuid=True), sa.ForeignKey("agent_memory_entries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("entry_id", "revision", name="uq_agent_memory_audit_revision"))
    op.execute("""CREATE FUNCTION prevent_agent_memory_audit_update() RETURNS trigger AS $$
        BEGIN RAISE EXCEPTION 'Agent memory audit is immutable'; END; $$ LANGUAGE plpgsql""")
    op.execute("""CREATE TRIGGER immutable_agent_memory_audit BEFORE UPDATE ON agent_memory_audit
        FOR EACH ROW EXECUTE FUNCTION prevent_agent_memory_audit_update()""")


def downgrade():
    op.drop_table("agent_memory_audit")
    op.execute("DROP FUNCTION prevent_agent_memory_audit_update()")
    op.drop_table("agent_memory_entries")
