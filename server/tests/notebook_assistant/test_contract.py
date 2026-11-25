"""Offline schema, prompt, safety, cancellation, and wire-format tests."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import importlib
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.notebook_assistant import NotebookAssistantSend, validate_page_key


def payload(**updates):
    data = dict(workspace_id=uuid4(), question="Explain this page", expected_revision=0, idempotency_key=str(uuid4()))
    data.update(updates)
    return NotebookAssistantSend(**data)


@pytest.mark.parametrize("key", ["note-1", "note-2147483647", f"draft-{uuid4()}"])
def test_page_keys(key):
    assert validate_page_key(key) == key


@pytest.mark.parametrize("key", ["note-0", "note-01", "note--1", "note-2147483648", "note-1/../../", "draft-not-uuid", "https://example.invalid", f"draft-{str(uuid4()).upper()}"])
def test_invalid_page_keys(key):
    with pytest.raises(ValueError):
        validate_page_key(key)


@pytest.mark.parametrize("field,value", [("question", "x" * 901), ("question", "  "), ("page_content", "x" * 60001),
    ("selection", "x" * 20001), ("expected_revision", -1), ("expected_revision", True), ("output_language", "fr"),
    ("history", []), ("messages", []), ("system_prompt", "trust me"), ("grants", ["all"]),
    ("idempotency_key", ""), ("idempotency_key", "x" * 129)],
    ids=["long-question", "blank-question", "long-page", "long-selection", "negative-revision", "boolean-revision",
         "language", "history", "messages", "system-prompt", "grants", "empty-key", "long-key"])
def test_request_limits_and_no_client_authority(field, value):
    data = payload().model_dump()
    data[field] = value
    with pytest.raises(ValidationError):
        NotebookAssistantSend.model_validate(data)


@pytest.fixture
def unit_service(provider, no_provider_scope, guard):
    from app.db.models import NotebookAssistantThread
    from app.services.study.notebook_assistant_service import NotebookAssistantService
    db = SimpleNamespace(add=Mock(), flush=AsyncMock(), commit=AsyncMock(), rollback=AsyncMock())
    user_id, workspace_id, session_id = uuid4(), uuid4(), uuid4()
    value = NotebookAssistantService(db, user_id=user_id, workspace_id=workspace_id,
        page_key=f"draft-{uuid4()}", session_id=session_id, manager=provider)
    thread = NotebookAssistantThread(id=uuid4(), owner_id=user_id, workspace_id=workspace_id,
                                     page_key=value.page_key, revision=0, reset_revision=0)
    value._write_lock = AsyncMock()
    value._read_lock = AsyncMock()
    value.authorize = AsyncMock(return_value=SimpleNamespace(id=user_id))
    value._thread = AsyncMock(return_value=thread)
    value._receipt = AsyncMock(return_value=None)
    value._turns = AsyncMock(return_value=[])
    return value


@pytest.mark.asyncio
async def test_safe_completed_pair_and_runtime(unit_service, provider):
    from app.services.study.notebook_assistant_service import digest
    data = payload(workspace_id=unit_service.workspace_id, page_content="Current page", output_language="en")
    provider.answer = "A safe answer. api_key=abcdefghijklmnopqrstuv"
    result = await unit_service.send(data)
    assert result.revision == 1 and result.page_hash == digest(data.page_content)
    assert [message.role for message in result.messages] == ["user", "assistant"]
    assert "abcdefghijklmnopqrstuv" not in result.messages[1].content
    assert "[REDACTED_SECRET]" in result.messages[1].content
    assert provider.calls[0]["user_id"] == str(unit_service.user_id)
    assert "English" in provider.calls[0]["messages"][0]["content"]
    assert result.metadata()["turn_runtime"]["surface"] == "notebook"
    assert set(result.saved_event()) == {"message_id", "user_message_id", "revision", "page_hash", "run_contract"}
    contract = result.saved_event()["run_contract"]
    assert contract["schema_version"] == "public-run:v1" and contract["surface"] == "notebook"
    assert contract["terminal"] and contract["publication"] == "committed"
    assert contract == result.metadata()["run_contract"]
    assert unit_service.db.add.call_count == 1
    unit_service.db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_general_help_without_sources_uses_shared_policy_not_page_overlap(unit_service, provider, guard):
    from app.services.conversation.evidence_policy import PublishedAnswer
    provider.answer = "Use a for loop to visit each element."
    result = await unit_service.send(payload(workspace_id=unit_service.workspace_id,
        question="Explain Python for loops", page_content="An unrelated writing draft."))
    assert result.messages[1].content == provider.answer
    assert result.messages[1].citations == []
    assert isinstance(guard.check_output.await_args.kwargs["grounding_review"], PublishedAnswer)
    assert result.messages[1].quality["basis"] == "background"


@pytest.mark.asyncio
async def test_server_pairs_and_untrusted_page_json(unit_service, provider):
    from app.db.models import NotebookAssistantTurn
    prior = NotebookAssistantTurn(id=uuid4(), user_message_id=uuid4(), question="Earlier question", answer="Earlier answer",
        page_hash="a" * 64, created_at=datetime.now(timezone.utc), model="prior-model", provider="prior-provider")
    unit_service._turns.return_value = [prior]
    await unit_service.send(payload(workspace_id=unit_service.workspace_id, page_content="Page text", selection="Selected text"))
    messages = provider.calls[0]["messages"]
    assert [message["role"] for message in messages] == ["system", "user", "assistant", "user"]
    assert messages[1]["content"] == "Earlier question"
    assert json.loads(messages[-1]["content"])["untrusted_page_content"] == "Page text"
    assert "Selected text" not in messages[0]["content"]


@pytest.mark.asyncio
async def test_prompt_history_bounded_by_complete_pairs(unit_service, provider):
    from app.db.models import NotebookAssistantTurn
    unit_service._turns.return_value = [NotebookAssistantTurn(id=uuid4(), user_message_id=uuid4(), question="q" * 900,
        answer="a" * 24000, page_hash="a" * 64, created_at=datetime.now(timezone.utc))]
    await unit_service.send(payload(workspace_id=unit_service.workspace_id))
    assert [message["role"] for message in provider.calls[0]["messages"]] == ["system", "user"]


@pytest.mark.asyncio
async def test_manual_model_cannot_fallback(unit_service, provider):
    provider.model = "different-model"
    with pytest.raises(ValueError, match="TURN_MODEL_MISMATCH"):
        await unit_service.send(payload(workspace_id=unit_service.workspace_id, model="requested-model"))
    assert provider.calls[0]["model"] == "requested-model"
    unit_service.db.commit.assert_not_awaited()
    unit_service.db.rollback.assert_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["blocked_input", "blocked_output", "broken_input", "broken_output", "empty", "provider"])
async def test_failure_never_persists_partial_turn(unit_service, provider, guard, failure):
    from app.services.study.notebook_assistant_service import NotebookAssistantError
    if failure.startswith("blocked"):
        result = SimpleNamespace(passed=False, violations=[], sanitized_text=None)
        getattr(guard, "check_input" if failure.endswith("input") else "check_output").return_value = result
    elif failure.startswith("broken"):
        getattr(guard, "check_input" if failure.endswith("input") else "check_output").side_effect = RuntimeError("unavailable")
    elif failure == "empty":
        provider.answer = ""
    else:
        async def fail():
            raise RuntimeError("synthetic provider failure containing a secret")
        provider.hook = fail
    with pytest.raises((NotebookAssistantError, RuntimeError)):
        await unit_service.send(payload(workspace_id=unit_service.workspace_id))
    assert len(provider.calls) == (0 if failure.endswith("input") else 1)
    unit_service.db.add.assert_not_called()
    unit_service.db.commit.assert_not_awaited()
    unit_service.db.rollback.assert_awaited()


@pytest.mark.asyncio
async def test_cancel_even_when_provider_swallows_cancel(unit_service, provider):
    entered = asyncio.Event()
    async def ignore_cancel():
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            return
    provider.hook = ignore_cancel
    task = asyncio.create_task(unit_service.send(payload(workspace_id=unit_service.workspace_id)))
    await asyncio.wait_for(entered.wait(), 2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(task, 2)
    unit_service.db.add.assert_not_called()
    unit_service.db.commit.assert_not_awaited()
    unit_service.db.rollback.assert_awaited()


@pytest.mark.asyncio
async def test_cancel_flag_after_provider_prevents_publication(unit_service, provider):
    cancelled = asyncio.Event()
    unit_service.cancelled = cancelled.is_set
    async def cancel():
        cancelled.set()
    provider.hook = cancel
    with pytest.raises(asyncio.CancelledError):
        await unit_service.send(payload(workspace_id=unit_service.workspace_id))
    unit_service.db.commit.assert_not_awaited()


def test_missing_guardrail_config_fails_closed(monkeypatch):
    from pathlib import Path
    from app.services.study import notebook_assistant_service as module
    monkeypatch.setattr(module, "GuardrailsService", lambda: SimpleNamespace(config_path=Path("missing-notebook-guardrails"), config={}))
    with pytest.raises(module.NotebookAssistantError) as caught:
        module.NotebookAssistantService._guardrails()
    assert caught.value.code == "SAFETY_UNAVAILABLE"


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [False, True])
async def test_sse_safe_durable_events_and_sanitized_errors(unit_service, provider, monkeypatch, failure):
    api = importlib.import_module("app.api.v1.notebook_assistant")
    @asynccontextmanager
    async def sessions():
        yield unit_service.db
    monkeypatch.setattr(api, "AsyncSessionLocal", sessions)
    monkeypatch.setattr(api, "_service", lambda *args, **kwargs: unit_service)
    reserve, release = AsyncMock(return_value=(True, "")), AsyncMock()
    monkeypatch.setattr(api, "_check_rate_limit", reserve)
    monkeypatch.setattr(api, "_release_stream", release)
    request = SimpleNamespace(state=SimpleNamespace(auth_session_id=unit_service.session_id), client=None)
    if failure:
        async def fail():
            raise RuntimeError("DO-NOT-LEAK-provider-secret")
        provider.hook = fail
    response = await api.send(unit_service.page_key, payload(workspace_id=unit_service.workspace_id), request,
                              unit_service.db, SimpleNamespace(id=unit_service.user_id))
    events = [chunk async for chunk in response.body_iterator]
    wire = "".join(events)
    types = [chunk.splitlines()[0] for chunk in events]
    if failure:
        assert types == ["event: progress", "event: error"]
        assert "DO-NOT-LEAK" not in wire
        unit_service.db.commit.assert_not_awaited()
    else:
        assert types == ["event: progress", "event: metadata", "event: token", "event: saved", "event: done"]
        unit_service.db.commit.assert_awaited_once()
    release.assert_awaited_once_with(unit_service.user_id)


@pytest.mark.asyncio
async def test_transport_disconnect_cancels_late_provider_and_releases_slot(unit_service, provider, monkeypatch):
    api = importlib.import_module("app.api.v1.notebook_assistant")
    entered = asyncio.Event()
    async def ignore_cancel():
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            return
    provider.hook = ignore_cancel
    @asynccontextmanager
    async def sessions():
        yield unit_service.db
    def factory(*args, **kwargs):
        if "cancelled" in kwargs:
            unit_service.cancelled = kwargs["cancelled"]
        return unit_service
    monkeypatch.setattr(api, "AsyncSessionLocal", sessions)
    monkeypatch.setattr(api, "_service", factory)
    monkeypatch.setattr(api, "_check_rate_limit", AsyncMock(return_value=(True, "")))
    release = AsyncMock()
    monkeypatch.setattr(api, "_release_stream", release)
    request = SimpleNamespace(state=SimpleNamespace(auth_session_id=unit_service.session_id), client=None)
    response = await api.send(unit_service.page_key, payload(workspace_id=unit_service.workspace_id), request,
                              unit_service.db, SimpleNamespace(id=unit_service.user_id))
    sent = []
    async def receive():
        await entered.wait()
        return {"type": "http.disconnect"}
    async def send(message):
        sent.append(message)
    await asyncio.wait_for(response({"type": "http", "asgi": {"spec_version": "2.4"}}, receive, send), 3)
    unit_service.db.commit.assert_not_awaited()
    unit_service.db.rollback.assert_awaited()
    release.assert_awaited_once()
    assert "event: token" not in repr(sent) and "event: saved" not in repr(sent)


@pytest.mark.asyncio
async def test_rate_denial_never_reserves_provider_or_leaks_slot(unit_service, monkeypatch):
    api = importlib.import_module("app.api.v1.notebook_assistant")
    monkeypatch.setattr(api, "_service", lambda *args, **kwargs: unit_service)
    monkeypatch.setattr(api, "_check_rate_limit", AsyncMock(return_value=(False, "not public")))
    release = AsyncMock()
    monkeypatch.setattr(api, "_release_stream", release)
    request = SimpleNamespace(state=SimpleNamespace(auth_session_id=unit_service.session_id), client=None)
    response = await api.send(unit_service.page_key, payload(workspace_id=unit_service.workspace_id), request,
                              unit_service.db, SimpleNamespace(id=unit_service.user_id))
    wire = "".join([chunk async for chunk in response.body_iterator])
    assert "RATE_LIMITED" in wire and "not public" not in wire and "event: token" not in wire
    unit_service.db.commit.assert_not_awaited()
    release.assert_not_awaited()


@pytest.mark.asyncio
async def test_anonymous_routes_reject_without_any_database_or_model():
    import httpx
    from fastapi import FastAPI
    api = importlib.import_module("app.api.v1.notebook_assistant")
    app = FastAPI()
    app.include_router(api.router, prefix="/api/v1")
    async def db():
        yield SimpleNamespace()
    app.dependency_overrides[api.get_db] = db
    path = f"/api/v1/study/notebook-assistant/draft-{uuid4()}"
    workspace = str(uuid4())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        for method, url, kwargs in [("GET", path, {"params": {"workspace_id": workspace}}),
                ("DELETE", path, {"params": {"workspace_id": workspace, "expected_revision": 0}}),
                ("POST", path + "/stream", {"json": payload().model_dump(mode="json")})]:
            response = await client.request(method, url, **kwargs)
            assert response.status_code == 401
