"""Add the indexed PostgreSQL full-text lexical retrieval path.

Revision ID: chunk_fts_index_v1
Revises: native_multimodal_index_v1
"""

from alembic import op


revision = "chunk_fts_index_v1"
down_revision = "native_multimodal_index_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # `simple` keeps Vietnamese and domain-specific terms instead of applying
    # an English stemmer. Build outside the migration transaction so existing
    # ingestion and retrieval traffic can continue while PostgreSQL scans rows.
    with op.get_context().autocommit_block():
        op.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chunks_fts_simple "
            "ON chunks USING gin "
            "(to_tsvector('simple'::regconfig, COALESCE(content, ''::text)))"
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS idx_chunks_fts_simple")
