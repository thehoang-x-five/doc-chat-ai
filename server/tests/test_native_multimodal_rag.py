import math
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.services.agentic.adapters.retrieval_tools import _result_to_evidence
from app.services.agentic.contracts import Evidence, EvidenceLocator, ExecutionContext
from app.services.agentic.workflow_engine import AgenticWorkflowExecution
from app.services.agents.evidence_agent import MultimodalEvidenceAgent
from app.services.documents.chunking_service import ChunkingService
from app.services.documents.multimodal_index_service import (
    _prune_stale_assets,
    build_asset_specs,
    normalize_storage_vector,
)
from app.queue.tasks.normalize import (
    ensure_standalone_image_asset,
    normalize_parser_output,
)
from app.services.search.hybrid_retriever_service import HybridRetriever
from app.services.search.multimodal_retriever_service import build_table_profile


def test_asset_specs_preserve_native_locator_and_are_deterministic():
    block = {
        "type": "image",
        "block_id": "figure-7",
        "page_idx": 2,
        "bbox": {"x": 10, "y": 20, "w": 30, "h": 40},
        "image_object_key": "documents/version/images/figure-7.png",
        "image_caption": "Accuracy comparison",
        "ocr_text": "Model B 94.2%",
        "timestamp_start": 12.5,
        "source_format": "pdf",
    }

    first = build_asset_specs([block])[0]
    second = build_asset_specs([dict(block)])[0]

    assert first == second
    assert first.modality == "image"
    assert first.locator["page_start"] == 3
    assert first.locator["timestamp_start"] == 12.5
    assert "Model B 94.2%" in first.search_text


def test_table_profile_preserves_categories_from_all_rows_before_prompt_truncation():
    table = """| feature | class |
| --- | --- |
| 1 | Iris-setosa |
| 2 | Iris-setosa |
| 3 | Iris-versicolour |
| 4 | Iris-versicolour |
| 5 | Iris-virginica |
| 6 | Iris-virginica |"""

    profile = build_table_profile(table)

    assert "Row count: 6" in profile
    assert "Columns: feature, class" in profile
    assert "Iris-setosa=2" in profile
    assert "Iris-versicolour=2" in profile
    assert "Iris-virginica=2" in profile
    assert "feature:" not in profile


def test_table_profile_handles_escaped_pipes_and_malformed_input():
    table = """| label | note |
| --- | --- |
| A | left \\| right |
| A | second |"""

    profile = build_table_profile(table)

    assert "Row count: 2" in profile
    assert "label: A=2" in profile
    assert build_table_profile("not a table") == ""


def test_caption_without_image_bytes_stays_out_of_native_visual_index():
    specs = build_asset_specs([
        {
            "type": "image",
            "block_id": "caption-only",
            "image_caption": "Figure detected by parser",
        }
    ])

    assert specs == []


def test_native_asset_reconcile_prunes_rows_absent_from_canonical_content():
    session = MagicMock()
    kept = SimpleNamespace(asset_key="kept")
    stale = SimpleNamespace(asset_key="stale")
    existing = {"kept": kept, "stale": stale}

    pruned = _prune_stale_assets(session, existing, {"kept"})

    assert pruned == 1
    assert existing == {"kept": kept}
    session.delete.assert_called_once_with(stale)


def test_storage_vector_normalizes_and_pads_without_changing_native_dimension():
    vector = normalize_storage_vector([3.0, 4.0], 4)

    assert vector == pytest.approx([0.6, 0.8, 0.0, 0.0])
    with pytest.raises(ValueError):
        normalize_storage_vector([1.0, 2.0, 3.0], 2)


def test_asset_specs_ignore_expired_parser_temp_image_paths(tmp_path):
    expired = tmp_path / "deleted-parser-crop.png"

    specs = build_asset_specs([
        {
            "type": "image",
            "block_id": "legacy-image",
            "img_path": str(expired),
            "image_caption": "Caption remains text-searchable elsewhere",
        }
    ])

    assert specs == []


def test_captionless_image_gets_a_citation_anchor_chunk():
    chunks = ChunkingService(chunk_size=64, min_chunk_size=1).chunk_content_list([
        {
            "type": "image",
            "block_id": "scan-1",
            "page_idx": 0,
            "image_object_key": "documents/version/images/scan-1.png",
            "source_metadata": {},
        }
    ])

    assert len(chunks) == 1
    assert chunks[0].metadata.chunk_type == "image"
    assert chunks[0].metadata.source_metadata["block_id"] == "scan-1"
    assert chunks[0].metadata.source_metadata["image_object_key"].endswith("scan-1.png")


def test_video_keyframe_becomes_visual_asset_with_temporal_locator():
    normalized = normalize_parser_output(
        parser_used="faster-whisper",
        full_text="Transcript",
        markdown_text="## Transcript\n\nTranscript",
        structured_json={
            "source_format": "mp4",
            "media": {
                "visual_frames": [
                    {
                        "timestamp_seconds": 30,
                        "text": "Accuracy chart",
                        "image_object_key": "outputs/video/frame-0002.jpg",
                        "mime_type": "image/jpeg",
                    }
                ]
            },
        },
        page_count=1,
        language="en",
    )

    specs = build_asset_specs(normalized["content_list"])

    assert len(specs) == 1
    assert specs[0].modality == "image"
    assert specs[0].object_key == "outputs/video/frame-0002.jpg"
    assert specs[0].locator["timestamp_start"] == 30


def test_standalone_image_upload_anchors_original_object_for_native_search():
    normalized = normalize_parser_output(
        parser_used="paddleocr",
        full_text="Accuracy chart",
        markdown_text="Accuracy chart",
        structured_json={"source_format": "png"},
        page_count=1,
        language="en",
    )

    added = ensure_standalone_image_asset(
        normalized,
        original_file_key="uploads/workspace/chart.png",
        mime_type="image/png",
        filename="chart.png",
        parser_used="paddleocr",
        source_format="png",
    )
    duplicate = ensure_standalone_image_asset(
        normalized,
        original_file_key="uploads/workspace/chart.png",
        mime_type="image/png",
        filename="chart.png",
        parser_used="paddleocr",
        source_format="png",
    )
    specs = build_asset_specs(normalized["content_list"])

    assert added is True
    assert duplicate is False
    assert len(specs) == 1
    assert specs[0].object_key == "uploads/workspace/chart.png"
    assert specs[0].source_metadata["asset_role"] == "original_upload"


def test_evidence_agent_selects_native_modality_tools():
    assert MultimodalEvidenceAgent._select_tool("Compare this chart with the result table")[:2] == (
        "search_multimodal_evidence:v2",
        ["visual", "table", "vector", "bm25"],
    )
    assert MultimodalEvidenceAgent._select_tool("What is visible in Figure 4?")[0] == (
        "search_visual_evidence:v2"
    )
    assert MultimodalEvidenceAgent._select_tool("Read cell B7 in the spreadsheet")[0] == (
        "search_table_evidence:v2"
    )
    assert MultimodalEvidenceAgent._select_tool("At what minute in the video?")[0] == (
        "search_temporal_evidence:v2"
    )


def test_native_rrf_preserves_artifact_identity_and_modality():
    chunk_id = uuid4()
    artifact_id = uuid4()
    result = SimpleNamespace(
        chunk_id=chunk_id,
        document_id=uuid4(),
        document_title="Benchmark",
        content="Model B 94.2%",
        score=0.91,
        modality="image",
        artifact_id=artifact_id,
        page_start=2,
        page_end=2,
        section_title="Results",
        source_metadata={"artifact_id": str(artifact_id), "modality": "image"},
        provenance=[{"page_start": 2, "object_key": "assets/chart.png"}],
    )
    second_artifact_id = uuid4()
    second_result = SimpleNamespace(
        **{
            **vars(result),
            "artifact_id": second_artifact_id,
            "content": "Model A 91.8%",
            "source_metadata": {
                "artifact_id": str(second_artifact_id),
                "modality": "image",
            },
            "provenance": [
                {"page_start": 2, "object_key": "assets/chart-detail.png"}
            ],
        }
    )
    parent_text_result = SimpleNamespace(
        chunk_id=chunk_id,
        document_id=result.document_id,
        document_title="Benchmark",
        content="The benchmark compares Models A and B.",
        score=0.88,
        page_start=2,
        page_end=2,
        section_title="Results",
        source_metadata={"modality": "text"},
        provenance=[{"page_start": 2}],
    )
    retriever = HybridRetriever.__new__(HybridRetriever)
    retriever.graph_weight = 0.4
    retriever.vector_weight = 0.4
    retriever.bm25_weight = 0.2
    retriever.visual_weight = 0.3
    retriever.table_weight = 0.3

    fused = retriever._reciprocal_rank_fusion(
        [], [parent_text_result], [], [result, second_result], []
    )

    assert len(fused) == 2
    assert {item.chunk_id for item in fused} == {chunk_id}
    assert {item.artifact_id for item in fused} == {
        artifact_id,
        second_artifact_id,
    }
    assert all(item.modality == "image" for item in fused)
    assert all(item.vector_score == 0.88 for item in fused)
    assert all(item.vector_rank == 1 for item in fused)
    assert fused[0].visual_score == 0.91


def test_retrieval_adapter_keeps_native_artifact_id_and_locator():
    artifact_id = uuid4()
    context = ExecutionContext(
        run_id=uuid4(),
        user_id=uuid4(),
        workspace_id=uuid4(),
        conversation_id=uuid4(),
        request_message_id=uuid4(),
        chat_mode="hybrid",
        document_ids=[],
        model_requested="auto",
        policy_version="test",
    )
    result = SimpleNamespace(
        document_id=uuid4(),
        chunk_id=uuid4(),
        artifact_id=artifact_id,
        document_title="Slide deck",
        content="Architecture diagram",
        score=0.8,
        modality="image",
        page_start=4,
        page_end=4,
        section_title="Architecture",
        source_metadata={
            "artifact_id": str(artifact_id),
            "modality": "image",
            "locator": {"bbox": {"x": 1, "y": 2, "w": 3, "h": 4}},
        },
        provenance=[],
    )

    evidence = _result_to_evidence(result, context)

    assert evidence.artifact_id == artifact_id
    assert evidence.modality == "image"
    assert evidence.source_type == "image"
    assert evidence.locator.bbox == {"x": 1, "y": 2, "w": 3, "h": 4}


def test_retrieval_adapter_uses_channel_relevance_instead_of_raw_rrf_score():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )
    result = SimpleNamespace(
        document_id=uuid4(),
        chunk_id=uuid4(),
        artifact_id=None,
        document_title="Grounded result",
        content="Relevant content",
        score=0.012,
        vector_score=0.87,
        bm25_score=0.42,
        page_start=1,
        page_end=1,
        section_title=None,
        source_metadata={},
        provenance=[],
    )

    evidence = _result_to_evidence(result, context)

    assert evidence.retrieval_score == pytest.approx(0.87)


def test_retrieval_adapter_prefers_cross_encoder_rerank_score():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )
    result = SimpleNamespace(
        document_id=uuid4(),
        chunk_id=uuid4(),
        artifact_id=None,
        document_title="Reranked result",
        content="Relevant content",
        score=0.91,
        rerank_score=0.91,
        vector_score=0.42,
        page_start=1,
        page_end=1,
        section_title=None,
        source_metadata={},
        provenance=[],
    )

    evidence = _result_to_evidence(result, context)

    assert evidence.rerank_score == pytest.approx(0.91)
    assert evidence.retrieval_score == pytest.approx(0.91)


def test_retrieval_adapter_saturates_unbounded_bm25_score():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )
    result = SimpleNamespace(
        chunk_id=uuid4(),
        document_id=uuid4(),
        document_title="Lexical source",
        content="An exact keyword match",
        score=0.01,
        bm25_score=2.0,
        page_start=1,
        page_end=1,
        section_title=None,
        source_metadata={},
        provenance=[],
    )

    evidence = _result_to_evidence(result, context)

    assert evidence.retrieval_score == pytest.approx(1.0 - math.exp(-2.0))
    assert evidence.retrieval_score < 1.0


@pytest.mark.asyncio
async def test_agent_hydrates_only_bounded_retrieved_visual_evidence(monkeypatch):
    from app.core.config import settings
    from app.storage import object_store as object_store_module

    class FakeObjectStore:
        def download(self, key: str) -> bytes:
            return f"image:{key}".encode("ascii")

    monkeypatch.setattr(object_store_module, "ObjectStore", FakeObjectStore)
    monkeypatch.setattr(settings, "MULTIMODAL_VISION_MAX_IMAGES", 2)
    evidence = [
        Evidence(
            source_type="image",
            modality="image",
            artifact_id=uuid4(),
            document_id=uuid4(),
            chunk_id=uuid4(),
            title=f"Figure {index}",
            excerpt="Visible chart evidence",
            locator=EvidenceLocator(page_start=index),
            retrieval_score=0.9,
            provenance=[
                {
                    "object_key": f"assets/figure-{index}.png",
                    "mime_type": "image/png",
                }
            ],
            content_hash=f"hash-{index}",
            access_scope="workspace:test",
            tool_name="search_visual_evidence",
            tool_version="v1",
        )
        for index in range(3)
    ]

    engine = AgenticWorkflowExecution.__new__(AgenticWorkflowExecution)
    parts = await engine._retrieved_visual_parts(evidence)

    assert len(parts) == 4
    assert [part["type"] for part in parts] == [
        "text",
        "image_url",
        "text",
        "image_url",
    ]
    assert parts[0]["text"] == (
        "The next retrieved image is Evidence 1; cite it as [1]: Figure 0"
    )
    image_parts = [part for part in parts if part["type"] == "image_url"]
    assert all(
        part["image_url"]["url"].startswith("data:image/png;base64,")
        for part in image_parts
    )
