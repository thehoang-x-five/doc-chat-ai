"""Add private memory revision/index storage and page-scoped summary/media."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg
from pgvector.sqlalchemy import Vector

revision = "scoped_context_v2"
down_revision = "notebook_evidence_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("agent_memory_audit", sa.Column("snapshot_json", pg.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")))
    op.execute("""CREATE OR REPLACE FUNCTION prevent_agent_memory_audit_update() RETURNS trigger AS $$
        BEGIN
          IF (to_jsonb(NEW) - 'snapshot_json') IS DISTINCT FROM (to_jsonb(OLD) - 'snapshot_json') THEN
            RAISE EXCEPTION 'Agent memory audit is immutable';
          END IF;
          IF NEW.snapshot_json = '{}'::jsonb AND EXISTS (
            SELECT 1 FROM agent_memory_entries e WHERE e.id=NEW.entry_id AND e.status='deleted') THEN RETURN NEW; END IF;
          IF OLD.snapshot_json = '{}'::jsonb AND EXISTS (
            SELECT 1 FROM agent_memory_entries e WHERE e.id=NEW.entry_id AND e.status <> 'deleted'
              AND e.revision=NEW.revision AND e.content_hash=NEW.content_hash
              AND NEW.snapshot_json->>'content_hash'=e.content_hash AND NEW.snapshot_json->>'content'=e.content
              AND NEW.snapshot_json->>'status'=e.status AND NEW.snapshot_json->'provenance'=e.provenance_json
              AND (NEW.snapshot_json->>'expires_at')::timestamptz IS NOT DISTINCT FROM e.expires_at) THEN RETURN NEW; END IF;
          RAISE EXCEPTION 'Agent memory audit snapshot is immutable except erasure or current legacy capture';
        END; $$ LANGUAGE plpgsql""")
    op.create_table("agent_memory_embeddings",
        sa.Column("entry_id", pg.UUID(as_uuid=True), sa.ForeignKey("agent_memory_entries.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("revision", sa.Integer(), nullable=False), sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("model_key", sa.String(250), nullable=False), sa.Column("embedding", Vector(768), nullable=False),
        sa.Column("entities_json", pg.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")))
    op.create_index("idx_agent_memory_embedding_model", "agent_memory_embeddings", ["model_key"])
    op.add_column("notebook_assistant_threads", sa.Column("summary_json", pg.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")))
    op.add_column("notebook_assistant_turns", sa.Column("attached_image", sa.Text(), nullable=True))
    op.add_column("notebook_assistant_turns", sa.Column("attachment_hash", sa.String(64), nullable=True))


def downgrade():
    op.drop_column("notebook_assistant_turns", "attachment_hash")
    op.drop_column("notebook_assistant_turns", "attached_image")
    op.drop_column("notebook_assistant_threads", "summary_json")
    op.drop_table("agent_memory_embeddings")
    op.execute("""CREATE OR REPLACE FUNCTION prevent_agent_memory_audit_update() RETURNS trigger AS $$
        BEGIN RAISE EXCEPTION 'Agent memory audit is immutable'; END; $$ LANGUAGE plpgsql""")
    op.drop_column("agent_memory_audit", "snapshot_json")
