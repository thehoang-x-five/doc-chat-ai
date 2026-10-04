from types import SimpleNamespace
from uuid import uuid4

from app.api.v1.chat import _metadata_agent_citations
from app.services.agentic.citation_markers import remap_citation_markers


def test_agent_citations_without_chunks_survive_message_reload():
    evidence_id = uuid4()
    message = SimpleNamespace(
        message_metadata={
            "agent_citations": [
                {
                    "evidence_id": str(evidence_id),
                    "document_title": "Web source",
                    "content": "Evidence excerpt",
                    "score": 0.82,
                    "display_index": 3,
                    "modality": "web",
                    "locator": {
                        "source_url": "https://example.test/source",
                        "span_start": 10,
                        "span_end": 30,
                    },
                }
            ]
        }
    )

    citations = _metadata_agent_citations(message)

    assert len(citations) == 1
    assert citations[0].id == evidence_id
    assert citations[0].chunk_id is None
    assert citations[0].display_index == 3
    assert citations[0].modality == "web"
    assert citations[0].locator["span_end"] == 30


def test_relational_citation_position_wins_over_metadata_fallback():
    message = SimpleNamespace(
        message_metadata={
            "agent_citations": [
                {
                    "evidence_id": str(uuid4()),
                    "display_index": 2,
                    "score": 0.5,
                }
            ]
        }
    )

    assert _metadata_agent_citations(message, {2}) == []


def test_sparse_agent_markers_are_remapped_to_dense_public_indices():
    answer = "Ket qua [1, 10], gioi han [12] va nhac lai [10]."

    assert remap_citation_markers(answer, {1: 1, 10: 2, 12: 3}) == (
        "Ket qua [1, 2], gioi han [3] va nhac lai [2]."
    )
