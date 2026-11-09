"""Owner-private Agent definitions, immutable revisions and conversation identity.

Revision ID: dynamic_agent_definitions_v1
Revises: learning_planner_v1
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg


revision = "dynamic_agent_definitions_v1"
down_revision = "learning_planner_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint("uq_conversations_id_workspace", "conversations", ["id", "workspace_id"])
    op.create_table(
        "agent_definitions",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("workspace_id", pg.UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.String(1000), nullable=False),
        sa.Column("icon", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("current_revision", sa.Integer(), nullable=False),
        sa.Column("config_json", pg.JSONB(), nullable=False),
        sa.Column("cloned_from_id", pg.UUID(as_uuid=True)),
        sa.Column("cloned_from_revision", sa.Integer()),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("id", "workspace_id", name="uq_agent_definitions_id_workspace"),
        sa.CheckConstraint("status IN ('enabled','disabled')", name="ck_agent_definition_status"),
        sa.CheckConstraint("current_revision >= 1", name="ck_agent_definition_revision"),
    )
    op.create_index("idx_agent_definitions_owner_scope", "agent_definitions", ["owner_id", "workspace_id", "deleted_at", "updated_at"])
    op.create_table(
        "agent_config_revisions",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("snapshot_json", pg.JSONB(), nullable=False),
        sa.Column("created_by", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["agent_id", "workspace_id"], ["agent_definitions.id", "agent_definitions.workspace_id"], name="fk_agent_revision_scope", ondelete="CASCADE"),
        sa.UniqueConstraint("agent_id", "revision", name="uq_agent_config_revision"),
        sa.CheckConstraint("revision >= 1", name="ck_agent_config_revision"),
    )
    op.create_table(
        "conversation_agent_memberships",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("conversation_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("added_by", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["agent_id", "workspace_id"], ["agent_definitions.id", "agent_definitions.workspace_id"], name="fk_conversation_agent_scope", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["conversation_id", "workspace_id"], ["conversations.id", "conversations.workspace_id"], name="fk_conversation_agent_conversation_scope", ondelete="CASCADE"),
        sa.UniqueConstraint("conversation_id", "agent_id", name="uq_conversation_agent_membership"),
        sa.CheckConstraint("status IN ('active','removed')", name="ck_conversation_agent_status"),
        sa.CheckConstraint("version >= 1", name="ck_conversation_agent_version"),
    )
    op.create_index("idx_conversation_agents_scope", "conversation_agent_memberships", ["workspace_id", "conversation_id", "status"])
    # Enforce append-only snapshots even for accidental UPDATE/DELETE callers.
    # Cascade deletion during workspace/account erasure is intentionally allowed.
    op.execute("""
        CREATE FUNCTION guard_agent_config_revision() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'UPDATE' THEN
                IF (to_jsonb(NEW) - 'created_by') IS DISTINCT FROM (to_jsonb(OLD) - 'created_by')
                   OR (NEW.created_by IS DISTINCT FROM OLD.created_by AND NEW.created_by IS NOT NULL) THEN
                    RAISE EXCEPTION 'Agent configuration revisions are immutable';
                END IF;
                RETURN NEW;
            END IF;
            IF EXISTS (SELECT 1 FROM agent_definitions WHERE id = OLD.agent_id) THEN
                RAISE EXCEPTION 'Agent configuration revisions are immutable';
            END IF;
            RETURN OLD;
        END;
        $$;
        CREATE TRIGGER agent_config_revision_immutable BEFORE UPDATE OR DELETE
        ON agent_config_revisions FOR EACH ROW EXECUTE FUNCTION guard_agent_config_revision();
    """)


def downgrade():
    op.drop_table("conversation_agent_memberships")
    op.drop_table("agent_config_revisions")
    op.execute("DROP FUNCTION guard_agent_config_revision()")
    op.drop_table("agent_definitions")
    op.drop_constraint("uq_conversations_id_workspace", "conversations", type_="unique")
