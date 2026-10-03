from types import SimpleNamespace

import pytest

from app.services.core.rag.wrappers import create_llm_wrapper, create_vision_wrapper
from app.services.core.rag.response_validation import purge_invalid_lightrag_cache
from app.services.core.rag.status import (
    graph_processing_error,
    has_completed_workspace_graph,
)
from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    CloudCodeProviderManager,
)
from app.services.rag_patterns.pipeline.pipeline import RAGPipeline


@pytest.mark.asyncio
async def test_graph_reader_fails_closed_while_publication_is_unresolved(
    db_session,
    workspace_id,
) -> None:
    from sqlalchemy import delete

    from app.db.models import WorkspaceGraphPublication
    from app.services.core.rag.service import (
        GraphPublicationUnavailable,
        _workspace_graph_read_lock,
    )

    await db_session.execute(
        delete(WorkspaceGraphPublication).where(
            WorkspaceGraphPublication.workspace_id == workspace_id
        )
    )
    db_session.add(WorkspaceGraphPublication(
        workspace_id=workspace_id,
        status="publishing",
    ))
    await db_session.commit()

    with pytest.raises(GraphPublicationUnavailable, match="not stable"):
        async with _workspace_graph_read_lock(workspace_id):
            pytest.fail("fenced graph must not become readable")

    await db_session.execute(
        delete(WorkspaceGraphPublication).where(
            WorkspaceGraphPublication.workspace_id == workspace_id
        )
    )
    await db_session.commit()


def test_completed_workspace_graph_requires_processed_status() -> None:
    structured = {
        "graph_namespace_version": 1,
        "graph_workspace": "workspace-1",
        "graph_backend": "neo4j",
        "raganything_doc_id": "document-1",
        "raganything_status": {
            "exists": True,
            "status": "processed",
            "fully_processed": True,
        },
    }

    assert has_completed_workspace_graph(structured, "workspace-1") is True


def test_version_two_workspace_graph_marker_is_supported() -> None:
    structured = {
        "graph_namespace_version": 2,
        "graph_workspace": "workspace-1",
        "graph_backend": "neo4j",
        "raganything_doc_id": "document-1",
        "raganything_status": {"exists": True, "status": "processed"},
    }

    assert has_completed_workspace_graph(structured, "workspace-1") is True


def test_failed_marker_is_not_treated_as_completed() -> None:
    structured = {
        "graph_namespace_version": 1,
        "graph_workspace": "workspace-1",
        "graph_backend": "neo4j",
        "raganything_doc_id": "document-1",
        "raganything_status": {
            "exists": True,
            "status": "failed",
            "fully_processed": False,
            "raw_status": {"error_msg": "quota exceeded"},
        },
    }

    assert has_completed_workspace_graph(structured, "workspace-1") is False
    assert "quota exceeded" in (graph_processing_error(
        structured["raganything_status"], document_id="document-1"
    ) or "")


def test_processed_text_graph_does_not_require_multimodal_completion() -> None:
    structured = {
        "graph_namespace_version": 1,
        "graph_workspace": "workspace-1",
        "graph_backend": "neo4j",
        "raganything_doc_id": "document-1",
        "raganything_status": {
            "exists": True,
            "status": "processed",
            "fully_processed": False,
        },
    }

    assert has_completed_workspace_graph(structured, "workspace-1") is True


def test_wrong_workspace_or_backend_is_not_completed() -> None:
    status = {
        "graph_namespace_version": 1,
        "graph_workspace": "workspace-1",
        "graph_backend": "networkx",
        "raganything_status": {
            "exists": True,
            "status": "processed",
            "fully_processed": True,
        },
    }

    assert has_completed_workspace_graph(status, "workspace-1") is False
    status["graph_backend"] = "neo4j"
    assert has_completed_workspace_graph(status, "workspace-2") is False


@pytest.mark.asyncio
async def test_internal_graph_llm_uses_controlled_fallback_models() -> None:
    calls: list[str | None] = []

    async def generate_answer_func(*, messages, model):
        calls.append(model)
        if model == "fast-primary":
            raise RuntimeError("quota exceeded")
        return "ok", "cloudcode", model

    wrapper = create_llm_wrapper(
        object(),
        generate_answer_func,
        default_model="fast-primary",
        fallback_models=["fast-fallback"],
    )

    assert await wrapper("extract entities") == "ok"
    assert calls == ["fast-primary", "fast-fallback"]


@pytest.mark.asyncio
async def test_internal_graph_llm_rejects_provider_control_message() -> None:
    calls: list[str | None] = []

    async def generate_answer_func(*, messages, model):
        calls.append(model)
        if model == "retired-primary":
            return (
                "Gemini Flash is no longer available. Please switch to a newer model.",
                "cloudcode",
                model,
            )
        return "valid extraction", "cloudcode", model

    wrapper = create_llm_wrapper(
        object(),
        generate_answer_func,
        default_model="retired-primary",
        fallback_models=["active-fallback"],
    )

    assert await wrapper("extract entities") == "valid extraction"
    assert calls == ["retired-primary", "active-fallback"]


@pytest.mark.asyncio
async def test_invalid_lightrag_cache_entries_are_purged() -> None:
    class FakeCache:
        def __init__(self):
            self._data = {
                "bad": {"return": "Model is no longer available. Please switch to v2."},
                "good": {"return": "valid extraction"},
            }
            self.flushed = False

        async def delete(self, keys):
            for key in keys:
                self._data.pop(key, None)

        async def index_done_callback(self):
            self.flushed = True

    cache = FakeCache()
    lightrag = type("FakeLightRAG", (), {"llm_response_cache": cache})()

    assert await purge_invalid_lightrag_cache(lightrag) == 1
    assert set(cache._data) == {"good"}
    assert cache.flushed is True


@pytest.mark.asyncio
async def test_explicit_request_model_never_uses_internal_fallback() -> None:
    calls: list[str | None] = []

    async def generate_answer_func(*, messages, model):
        calls.append(model)
        raise RuntimeError("selected model unavailable")

    wrapper = create_llm_wrapper(
        object(),
        generate_answer_func,
        default_model="fast-primary",
        fallback_models=["fast-fallback"],
    )

    with pytest.raises(RuntimeError, match="selected model unavailable"):
        await wrapper("answer", model="user-selected")

    assert set(calls) == {"user-selected"}


@pytest.mark.asyncio
async def test_vision_wrapper_forwards_image_data_to_provider() -> None:
    captured = {}

    async def generate_answer_func(*, messages, model):
        captured["messages"] = messages
        captured["model"] = model
        return '{"detailed_description":"page","entity_info":{}}', "cloudcode", model

    wrapper = create_vision_wrapper(generate_answer_func)
    result = await wrapper("Describe this page", image_data="iVBORw0KGgo=")

    user_content = captured["messages"][-1]["content"]
    assert captured["model"] == "gemini-pro-agent"
    assert user_content[0] == {"type": "text", "text": "Describe this page"}
    assert user_content[1]["type"] == "image_url"
    assert user_content[1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert result.startswith('{"detailed_description"')


def test_cloudcode_detects_openai_style_image_payload() -> None:
    manager = CloudCodeProviderManager.__new__(CloudCodeProviderManager)
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Generate an image description"},
                {
                    "type": "image_url",
                    "image_url": {"url": "data:image/png;base64,iVBORw0KGgo="},
                },
            ],
        }
    ]

    assert manager._detect_request_type(messages) == "image_analysis"


@pytest.mark.asyncio
async def test_multimodal_chunks_are_committed_before_document_status() -> None:
    events: list[str] = []

    class FakeStore:
        def __init__(self, name: str):
            self.name = name

        async def upsert(self, chunks):
            assert chunks
            events.append(f"{self.name}.upsert")

        async def index_done_callback(self):
            events.append(f"{self.name}.commit")

    class FakeProcessor:
        @staticmethod
        def format_chunk(item, description):
            return f"Image: {item['img_path']}\nDescription: {description}"

    pipeline = RAGPipeline.__new__(RAGPipeline)
    pipeline.config = SimpleNamespace(use_full_path=False)
    pipeline.lightrag = SimpleNamespace(
        text_chunks=FakeStore("text"),
        chunks_vdb=FakeStore("vector"),
    )
    pipeline.logger = SimpleNamespace(info=lambda *args: None, error=lambda *args: None)

    async def update_status(doc_id, chunk_ids, file_path):
        assert doc_id == "doc-1"
        assert chunk_ids
        events.append("status.commit")

    pipeline._update_doc_status_with_chunks = update_status
    await pipeline._process_multimodal_with_lightrag(
        [
            {
                "description": "A scanned contract page",
                "entity_info": {"entity_name": "contract page"},
                "chunk_order_index": 0,
                "content_type": "image",
                "original_item": {"img_path": "page-1.png"},
                "processor": FakeProcessor(),
                "item_info": {"page_idx": 0},
            }
        ],
        "document.pdf",
        "doc-1",
    )

    assert events == [
        "text.upsert",
        "vector.upsert",
        "vector.commit",
        "text.commit",
        "status.commit",
    ]
