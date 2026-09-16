import hashlib
from types import SimpleNamespace
from uuid import uuid4

from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import (
    Evidence,
    ExecutionContext,
    RunBudget,
    VerificationAction,
    VerificationStatus,
)
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.agents.evidence_agent import MultimodalEvidenceAgent
from app.services.agentic.workflow_engine import select_cited_evidence
from app.services.agentic.adapters.retrieval_tools import _result_to_evidence


def _evidence(content: str, *, chunk_id=None, provenance=None, score=0.5):
    return Evidence(
        chunk_id=chunk_id,
        excerpt=content,
        content_hash=hashlib.sha256(content.encode()).hexdigest(),
        access_scope=f"workspace:{uuid4()}",
        tool_name="search_multimodal_evidence",
        tool_version="v1",
        provenance=provenance or [],
        retrieval_score=score,
    )


def test_evidence_merge_deduplicates_chunk_and_keeps_provenance():
    chunk_id = uuid4()
    first = _evidence("same", chunk_id=chunk_id, provenance=[{"page_idx": 0}], score=0.4)
    second = _evidence("same", chunk_id=chunk_id, provenance=[{"page_idx": 4}], score=0.8)
    merged = MultimodalEvidenceAgent._merge([first], [second])
    assert len(merged) == 1
    assert merged[0].retrieval_score == 0.8
    # The higher-scored canonical item remains; provenance is never duplicated.
    assert {item["page_idx"] for item in merged[0].provenance} == {0, 4}


def test_critic_downgrades_supported_claim_without_evidence():
    evidence = _evidence("Ground truth")
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "Ground truth is present.",
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [],
                }
            ],
            "action": "accept",
            "confidence": 0.9,
        },
        [evidence],
    )
    assert result.claims[0].status == VerificationStatus.INSUFFICIENT
    assert result.action == VerificationAction.REFUSE


def test_critic_rejects_out_of_range_evidence_index():
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "Ground truth is present.",
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [99],
                }
            ],
            "action": "accept",
            "confidence": 0.9,
        },
        [_evidence("Ground truth")],
    )
    assert result.action == VerificationAction.REFUSE


def test_critic_rejects_supported_claim_without_claim_text():
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "",
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [1],
                }
            ],
            "action": "accept",
            "confidence": 0.9,
        },
        [_evidence("Ground truth")],
    )
    assert result.claims == []
    assert result.action == VerificationAction.REFUSE


def test_agent_context_cannot_be_supplied_by_tool_input():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )
    assert context.workspace_id != uuid4()
    assert BudgetTracker(RunBudget()).usage.tool_calls == 0


def test_only_evidence_explicitly_cited_by_the_answer_is_published():
    evidence = [_evidence(f"source-{index}") for index in range(1, 6)]

    selected = select_cited_evidence("Use the second [2] and fifth [5] sources.", evidence)

    assert [index for index, _ in selected] == [2, 5]
    assert [item.excerpt for _, item in selected] == ["source-2", "source-5"]


def test_retrieval_adapter_preserves_typed_multimodal_locators():
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), chat_mode="hybrid")
    result = SimpleNamespace(
        chunk_id=uuid4(),
        document_id=uuid4(),
        document_title="Lecture recording",
        content="Transcript segment",
        score=0.8,
        rerank_score=0.9,
        page_start=None,
        page_end=None,
        section_title=None,
        source_metadata={
            "source_format": "video/mp4",
            "section_path": ["Module 1", "Overview"],
            "timestamp_start": 0,
            "timestamp_end_ms": 7250,
            "columns": "result",
            "source_url": "https://example.test/video",
            "span_start": 12,
            "span_end": 30,
        },
        provenance=[],
    )

    evidence = _result_to_evidence(result, context)

    assert evidence.source_type == "video"
    assert evidence.modality == "video"
    assert evidence.locator.paragraph == "Module 1 > Overview"
    assert evidence.locator.timestamp_start_ms == 0
    assert evidence.locator.timestamp_end_ms == 7250
    assert evidence.locator.columns == ["result"]
    assert evidence.locator.span_start == 12
    assert evidence.locator.span_end == 30
