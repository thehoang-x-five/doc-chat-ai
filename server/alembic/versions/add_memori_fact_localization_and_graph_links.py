"""Add bilingual memory content and fact-to-graph evidence links.

Revision ID: memori_i18n_graph_links
Revises: add_memori_pending_facts
"""
from alembic import op
import sqlalchemy as sa


revision = "memori_i18n_graph_links"
down_revision = "add_memori_pending_facts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table_name in ("memori_entity_facts", "memori_pending_facts"):
        op.add_column(table_name, sa.Column("content_vi", sa.Text(), nullable=True))
        op.add_column(table_name, sa.Column("content_en", sa.Text(), nullable=True))
        op.add_column(table_name, sa.Column("source_language", sa.String(length=10), nullable=True))

    op.create_table(
        "memori_fact_graph_links",
        sa.Column("fact_id", sa.Integer(), nullable=False),
        sa.Column("graph_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["fact_id"], ["memori_entity_facts.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["graph_id"], ["memori_knowledge_graph.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("fact_id", "graph_id"),
    )
    op.create_index(
        "idx_memori_fact_graph_links_graph",
        "memori_fact_graph_links",
        ["graph_id"],
    )

    # Existing rows keep their original language. New conversation extraction
    # stores both translations in one LLM pass.
    for table_name in ("memori_entity_facts", "memori_pending_facts"):
        op.execute(
            f"""
            UPDATE {table_name}
            SET source_language = CASE
                WHEN content ~ '[ĂăÂâĐđÊêÔôƠơƯưÀ-ỹ]' THEN 'vi'
                ELSE 'en'
            END,
            content_vi = CASE WHEN content ~ '[ĂăÂâĐđÊêÔôƠơƯưÀ-ỹ]' THEN content END,
            content_en = CASE WHEN content !~ '[ĂăÂâĐđÊêÔôƠơƯưÀ-ỹ]' THEN content END
            WHERE source_language IS NULL
            """
        )

    # Backfill only unambiguous conversation evidence links.
    op.execute(
        """
        INSERT INTO memori_fact_graph_links (fact_id, graph_id)
        SELECT MIN(f.id), kg.id
        FROM memori_knowledge_graph kg
        JOIN memori_entity_facts f
          ON f.entity_id = kg.entity_id
         AND f.memory_type = kg.memory_type
         AND f.conversation_id = kg.conversation_id
        WHERE kg.conversation_id IS NOT NULL
        GROUP BY kg.id
        HAVING COUNT(f.id) = 1
        ON CONFLICT DO NOTHING
        """
    )

    # Older manual/study rows often have no conversation id. Link them when the
    # graph object is explicitly contained in the approved fact text.
    op.execute(
        """
        INSERT INTO memori_fact_graph_links (fact_id, graph_id)
        SELECT DISTINCT f.id, kg.id
        FROM memori_knowledge_graph kg
        JOIN memori_entity_facts f
          ON f.entity_id = kg.entity_id
         AND f.memory_type = kg.memory_type
         AND f.conversation_id IS NULL
         AND kg.conversation_id IS NULL
         AND length(trim(kg.object_name)) >= 3
         AND lower(f.content) LIKE '%' || lower(trim(kg.object_name)) || '%'
        ON CONFLICT DO NOTHING
        """
    )

    # Legacy extraction wrote graph rows immediately with the default manual
    # source. Delete only rows whose conversation has no approved source fact.
    op.execute(
        """
        DELETE FROM memori_knowledge_graph kg
        WHERE kg.memory_type = 'memory'
          AND kg.source_type = 'manual'
          AND kg.conversation_id IS NOT NULL
          AND NOT EXISTS (
              SELECT 1
              FROM memori_entity_facts f
              WHERE f.entity_id = kg.entity_id
                AND f.memory_type = kg.memory_type
                AND f.conversation_id = kg.conversation_id
          )
        """
    )

    # Predicates are ontology keys, never prose. Preserve entity names while
    # folding legacy sentence-like relation labels into the canonical fallback.
    op.execute(
        """
        UPDATE memori_knowledge_graph
        SET predicate = 'related_to'
        WHERE predicate !~ '^[a-z][a-z0-9_]*$'
        """
    )


def downgrade() -> None:
    op.drop_index(
        "idx_memori_fact_graph_links_graph",
        table_name="memori_fact_graph_links",
    )
    op.drop_table("memori_fact_graph_links")
    for table_name in ("memori_pending_facts", "memori_entity_facts"):
        op.drop_column(table_name, "source_language")
        op.drop_column(table_name, "content_en")
        op.drop_column(table_name, "content_vi")
