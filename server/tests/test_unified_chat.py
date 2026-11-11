"""Unified request contracts; no live provider calls or production data."""

import inspect
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.api.deps import get_current_user, get_db
from app.api.v1.chat import router
from app.schemas.chat import ChatStreamRequest, MessageCreate
from app.services.agentic.contracts import ExecutionContext
from app.services.conversation.chat_pipeline import ChatPipeline


@pytest.mark.parametrize("endpoint", ["stream", "send", "edit"])
@pytest.mark.parametrize("flag", ["rag_only", "llm_only"])
@pytest.mark.parametrize("value", [True, False])
def test_removed_flags_are_rejected_at_every_http_boundary(endpoint, flag, value):
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uuid4())

    async def database():
        yield AsyncMock()

    app.dependency_overrides[get_db] = database
    conversation, message, workspace = uuid4(), uuid4(), uuid4()
    if endpoint == "stream":
        path, method = "/api/v1/chat/stream", "POST"
        payload = {"question": "Explain this source", "conversation_id": str(conversation),
                   "workspace_id": str(workspace)}
    else:
        path = f"/api/v1/chat/conversations/{conversation}/messages"
        method = "POST"
        if endpoint == "edit":
            path += f"/{message}/edit"
            method = "PUT"
        payload = {"content": "Explain this source"}
    response = TestClient(app).request(method, path, json={**payload, flag: value})
    assert response.status_code == 422
    assert any(item["loc"][-1] == flag and item["type"] == "extra_forbidden"
               for item in response.json()["detail"])


def test_openapi_does_not_advertise_deleted_flows():
    app = FastAPI()
    app.include_router(router)
    schemas = app.openapi()["components"]["schemas"]
    for name in ("ChatStreamRequest", "MessageCreate"):
        assert schemas[name]["additionalProperties"] is False
        assert not {"rag_only", "llm_only"} & schemas[name]["properties"].keys()


def test_edit_keeps_agent_and_image_validation():
    with pytest.raises(ValidationError):
        MessageCreate(content="explain", agent_variant="p3", max_agent_steps=3)
    with pytest.raises(ValidationError):
        MessageCreate(content="explain", image_data="invalid", image_mime_type="image/png")


@pytest.mark.parametrize("selection", [None, [], [uuid4()]])
def test_unified_schema_preserves_source_selection_and_model_options(selection):
    request = ChatStreamRequest(
        question="Explain the selected materials", workspace_id=uuid4(),
        conversation_id=uuid4(), document_ids=selection, model="explicit-model",
        image_generation_mode=True, execution_mode="multi_agent", agent_variant="p3",
        approval_mode="manual",
    )
    assert request.document_ids == selection
    assert request.model == "explicit-model"
    assert request.image_generation_mode
    assert request.approval_mode == "manual"


@pytest.mark.parametrize("mode", ["rag_only", "llm_only", "other"])
def test_recovery_cannot_reactivate_removed_policy(mode):
    with pytest.raises(ValidationError):
        ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), chat_mode=mode)


def test_new_request_metadata_and_cache_are_unified_and_scoped():
    pipeline = ChatPipeline(AsyncMock())
    common = dict(query="private text", conversation_id=uuid4(), model="model-a",
                  document_ids=[uuid4()], has_image=False, image_generation_mode=False)
    metadata = pipeline._build_request_metadata(
        **common, image_data=None, image_mime_type=None, request_source="new_message",
    )
    assert metadata["mode"] == "hybrid"
    assert not {"rag_only", "llm_only"} & metadata.keys()
    key = pipeline._build_dedup_cache_query(**common, image_hash="none")
    assert "private text" not in key
    assert key != pipeline._build_dedup_cache_query(**{**common, "model": "model-b"}, image_hash="none")
    assert key != pipeline._build_dedup_cache_query(**{**common, "document_ids": [uuid4()]}, image_hash="none")
    assert key != pipeline._build_dedup_cache_query(**common, image_hash="another-image")


def test_serving_source_contains_no_removed_mode_flags_or_selector():
    root = Path(__file__).resolve().parents[1]
    for folder, suffixes in ((root / "app", {".py"}), (root.parent / "fe/src", {".ts", ".tsx"})):
        assert folder.is_dir(), f"Serving source tree missing: {folder}"
        for path in folder.rglob("*"):
            if path.suffix not in suffixes:
                continue
            source = path.read_text(encoding="utf-8")
            for symbol in ("rag_only", "llm_only", "ragOnly", "llmOnly", "showModeSelector"):
                assert symbol not in source, (path, symbol)
    assert "rag_only" not in inspect.signature(ChatPipeline._stream_agentic_response).parameters
