"""add memori memory/source type fields

Revision ID: add_memori_type_fields
Revises: add_study_practice_tables
Create Date: 2026-07-11
"""
from alembic import op
import sqlalchemy as sa


revision = "add_memori_type_fields"
down_revision = "add_study_practice_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "memori_entity_facts",
        sa.Column("memory_type", sa.String(length=50), nullable=False, server_default="memory"),
    )
    op.add_column(
        "memori_entity_facts",
        sa.Column("source_type", sa.String(length=50), nullable=False, server_default="manual"),
    )
    op.add_column(
        "memori_knowledge_graph",
        sa.Column("memory_type", sa.String(length=50), nullable=False, server_default="memory"),
    )
    op.add_column(
        "memori_knowledge_graph",
        sa.Column("source_type", sa.String(length=50), nullable=False, server_default="manual"),
    )

    op.create_index("idx_memori_entity_facts_memory_type", "memori_entity_facts", ["memory_type"])
    op.create_index("idx_memori_kg_memory_type", "memori_knowledge_graph", ["memory_type"])


def downgrade() -> None:
    op.drop_index("idx_memori_kg_memory_type", table_name="memori_knowledge_graph")
    op.drop_index("idx_memori_entity_facts_memory_type", table_name="memori_entity_facts")
    op.drop_column("memori_knowledge_graph", "source_type")
    op.drop_column("memori_knowledge_graph", "memory_type")
    op.drop_column("memori_entity_facts", "source_type")
    op.drop_column("memori_entity_facts", "memory_type")
