"""Add provenance metadata required for citation-safe chunks.

Revision ID: chunk_provenance_v2
Revises: memori_i18n_graph_links
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "chunk_provenance_v2"
down_revision = "memori_i18n_graph_links"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("chunks", sa.Column("section_path", postgresql.JSONB(), nullable=True))
    op.add_column("chunks", sa.Column("timestamp_start", sa.Float(), nullable=True))
    op.add_column("chunks", sa.Column("timestamp_end", sa.Float(), nullable=True))
    op.add_column("chunks", sa.Column("parser", sa.String(length=100), nullable=True))
    op.add_column("chunks", sa.Column("source_metadata", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("chunks", "source_metadata")
    op.drop_column("chunks", "parser")
    op.drop_column("chunks", "timestamp_end")
    op.drop_column("chunks", "timestamp_start")
    op.drop_column("chunks", "section_path")
