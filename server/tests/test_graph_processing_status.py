import pytest

from app.services.core.rag.wrappers import create_llm_wrapper
from app.services.core.rag.status import (
    graph_processing_error,
    has_completed_workspace_graph,
)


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
