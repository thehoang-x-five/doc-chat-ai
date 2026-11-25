"""Owned isolated PostgreSQL fixtures; no live provider, user page or worker calls."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import MemoriEntityFact, NotebookAssistantThread, NotebookAssistantTurn, NotebookEditProposal, RefreshToken
from app.schemas.notebook_assistant import NotebookAssistantSend, NotebookThreadCreate, NotebookProposalCreate, NotebookProposalResolve
from app.services.study.notebook_assistant_service import NotebookAssistantError, digest, request_hash
from app.services.study.notebook_edit_contract import apply_notebook_edit
from app.services.study.notebook_workspace import NotebookWorkspaceService


def service(scope, db, provider=None, **changes):
    values = dict(user_id=scope.user_id, workspace_id=scope.workspace_id, session_id=scope.session_id,
        page_key=f"note-{scope.note_id}", manager=provider)
    values.update(changes)
    return NotebookWorkspaceService(db, **values)


async def seed_answer(scope, db, **changes):
    page = await db.get(MemoriEntityFact, scope.note_id)
    thread = NotebookAssistantThread(id=uuid4(), owner_id=scope.user_id, workspace_id=scope.workspace_id,
        page_key=f"note-{scope.note_id}", is_default=False, title="Separate fixture", revision=1, reset_revision=0)
    db.add(thread)
    await db.flush()
    values = dict(id=uuid4(), user_message_id=uuid4(), thread_id=thread.id, revision=1,
        idempotency_hash=digest(str(uuid4())), request_hash=digest("fixture"), question="Rewrite the passage",
        answer="Replacement text", page_hash=digest(page.content), model="test-model", provider="test-provider", evidence_json={})
    values.update(changes)
    turn = NotebookAssistantTurn(**values)
    db.add(turn)
    await db.commit()
    return SimpleNamespace(id=page.id, content=page.content), SimpleNamespace(id=thread.id), SimpleNamespace(id=turn.id)


def proposal(scope, thread, turn, page, **changes):
    values = dict(workspace_id=scope.workspace_id, thread_id=thread.id, message_id=turn.id,
        operation="replace", page_hash=digest(page.content), start=0, end=5, idempotency_key=uuid4())
    values.update(changes)
    return NotebookProposalCreate(**values)


@pytest.fixture(autouse=True)
def no_queue(monkeypatch):
    from app.queue.tasks import memori_tasks
    queue = Mock(return_value=True)
    monkeypatch.setattr(memori_tasks, "queue_memori_fact_enrichment", queue)
    return queue


@pytest.mark.parametrize("operation,replacement,expected", [
    ("replace", "new", "A new child"), ("delete", "ignored", "A  child"), ("comment", "comment", "A old child"),
])
def test_exact_edit_preserves_surrounding_children(operation, replacement, expected):
    assert apply_notebook_edit("A old child", operation=operation, start=2, end=5, original="old", replacement=replacement) == expected


@pytest.mark.parametrize("changes", [
    {"start": True}, {"start": -1}, {"end": 100}, {"original": "wrong"}, {"operation": "execute"},
    {"operation": "insert"}, {"operation": "delete", "start": 0, "end": 11, "original": "A old child"},
])
def test_invalid_edit_is_never_guessed(changes):
    values = dict(operation="replace", start=2, end=5, original="old", replacement="new")
    values.update(changes)
    with pytest.raises(ValueError):
        apply_notebook_edit("A old child", **values)


def test_unicode_offsets_and_legacy_default_request_hash():
    assert apply_notebook_edit("A \U0001f642 old", operation="replace", start=4, end=7, original="old", replacement="new") == "A \U0001f642 new"
    data = NotebookAssistantSend(workspace_id=uuid4(), question="Question", expected_revision=0, idempotency_key="test")
    assert request_hash(data) == request_hash(data.model_copy(update={"thread_id": None}))
    assert request_hash(data) != request_hash(data.model_copy(update={"thread_id": uuid4()}))


@pytest.mark.asyncio
async def test_multiple_threads_replay_default_compatibility_and_pagination(isolated_scope):
    scope = isolated_scope
    async with scope.sessions() as db:
        legacy = NotebookAssistantThread(owner_id=scope.user_id, workspace_id=scope.workspace_id,
            page_key=f"note-{scope.note_id}", revision=0, reset_revision=0)
        db.add(legacy)
        await db.commit()
        legacy_id = legacy.id
        data = NotebookThreadCreate(workspace_id=scope.workspace_id, idempotency_key=uuid4(), title="Specific question")
        first = await service(scope, db).create_thread(data)
        replay = await service(scope, db).create_thread(data)
        assert first == replay and not first["is_default"]
        assert (await service(scope, db).history()).thread_id == legacy_id
        await db.rollback()
        assert (await service(scope, db, thread_id=first["id"]).history()).thread_id == first["id"]
        await db.rollback()
        page1 = await service(scope, db).threads(limit=1)
        assert len(page1["items"]) == 1 and page1["next_offset"] == 1
        await db.rollback()
        page2 = await service(scope, db).threads(offset=1, limit=1)
        assert len(page2["items"]) == 1 and page2["next_offset"] is None
        assert page1["items"][0]["id"] != page2["items"][0]["id"]


@pytest.mark.asyncio
async def test_explicit_thread_cannot_read_other_page_or_owner_and_draft_does_not_create(isolated_scope):
    scope = isolated_scope
    async with scope.sessions() as db:
        _, thread, _ = await seed_answer(scope, db)
        for changes in ({"page_key": scope.draft_key}, {"user_id": scope.other_id, "session_id": scope.other_session_id, "page_key": f"note-{scope.other_note_id}"}):
            with pytest.raises(NotebookAssistantError) as error:
                await service(scope, db, thread_id=thread.id, **changes).history()
            assert error.value.status_code == 404
            await db.rollback()
        with pytest.raises(NotebookAssistantError) as error:
            await service(scope, db, page_key=scope.draft_key).create_thread(NotebookThreadCreate(workspace_id=scope.workspace_id, idempotency_key=uuid4()))
        assert error.value.code == "SAVE_PAGE_FIRST"
        assert await db.scalar(select(NotebookAssistantThread.id).where(NotebookAssistantThread.page_key == scope.draft_key)) is None


@pytest.mark.asyncio
async def test_pending_preview_accept_is_atomic_idempotent_and_keeps_children(isolated_scope, no_queue):
    scope = isolated_scope
    async with scope.sessions() as db:
        page, thread, turn = await seed_answer(scope, db)
        before = page.content
        data = proposal(scope, thread, turn, page)
        pending = await service(scope, db, thread_id=thread.id).suggest(data)
        assert pending["status"] == "pending"
        assert (await db.get(MemoriEntityFact, page.id, populate_existing=True)).content == before
        await db.rollback()
        assert (await service(scope, db, thread_id=thread.id).suggest(data))["id"] == pending["id"]
        resolve = NotebookProposalResolve(workspace_id=scope.workspace_id, decision="accept", expected_page_hash=digest(before))
        result = await service(scope, db).resolve(pending["id"], resolve)
        assert result["page_content"] == "Replacement text" + before[5:]
        assert result["proposal"]["status"] == "accepted"
        assert result["page_hash"] == digest(result["page_content"])
        assert no_queue.call_count == 1
        replay = await service(scope, db).resolve(pending["id"], resolve)
        assert replay == result and no_queue.call_count == 1


@pytest.mark.asyncio
async def test_page_conflict_retains_pending_and_reject_never_changes_page(isolated_scope, no_queue):
    scope = isolated_scope
    async with scope.sessions() as db:
        page, thread, turn = await seed_answer(scope, db)
        pending = await service(scope, db, thread_id=thread.id).suggest(proposal(scope, thread, turn, page))
        await db.execute(update(MemoriEntityFact).where(MemoriEntityFact.id == page.id).values(content="Concurrent owner change"))
        await db.commit()
        with pytest.raises(NotebookAssistantError) as error:
            await service(scope, db).resolve(pending["id"], NotebookProposalResolve(workspace_id=scope.workspace_id, decision="accept", expected_page_hash=pending["base_hash"]))
        assert error.value.code == "PAGE_CONFLICT"
        row = await db.get(NotebookEditProposal, pending["id"], populate_existing=True)
        assert row.status == "pending"
        await db.rollback()
        rejected = await service(scope, db).resolve(pending["id"], NotebookProposalResolve(workspace_id=scope.workspace_id, decision="reject", expected_page_hash=pending["base_hash"]))
        assert rejected["proposal"] == {"id": pending["id"], "status": "rejected"}
        assert (await db.get(MemoriEntityFact, page.id, populate_existing=True)).content == "Concurrent owner change"
        assert no_queue.call_count == 0


@pytest.mark.asyncio
async def test_foreign_proposal_revoked_session_and_reset_fences(isolated_scope):
    scope = isolated_scope
    async with scope.sessions() as db:
        page, thread, turn = await seed_answer(scope, db)
        pending = await service(scope, db, thread_id=thread.id).suggest(proposal(scope, thread, turn, page))
        decision = NotebookProposalResolve(workspace_id=scope.workspace_id, decision="accept", expected_page_hash=pending["base_hash"])
        with pytest.raises(NotebookAssistantError) as error:
            await service(scope, db, user_id=scope.other_id, session_id=scope.other_session_id, page_key=f"note-{scope.other_note_id}").resolve(pending["id"], decision)
        assert error.value.status_code == 404
        await db.rollback()
        await db.execute(update(RefreshToken).where(RefreshToken.id == scope.session_id).values(revoked_at=datetime.now(timezone.utc)))
        await db.commit()
        with pytest.raises(NotebookAssistantError) as error:
            await service(scope, db).resolve(pending["id"], decision)
        assert error.value.status_code == 401
        await db.execute(update(RefreshToken).where(RefreshToken.id == scope.session_id).values(revoked_at=None))
        await db.commit()
        result = await service(scope, db, thread_id=thread.id).reset(1)
        assert result.revision == 2 and not result.messages
        assert await db.get(NotebookEditProposal, pending["id"], populate_existing=True) is None
        await db.rollback()
        with pytest.raises(NotebookAssistantError) as error:
            await service(scope, db).resolve(pending["id"], decision)
        assert error.value.status_code == 404


@pytest.mark.asyncio
async def test_sources_revalidated_before_accept_and_unavailable_preview_is_redacted(isolated_scope, monkeypatch):
    scope = isolated_scope
    async with scope.sessions() as db:
        page, thread, turn = await seed_answer(scope, db)
        pending = await service(scope, db, thread_id=thread.id).suggest(proposal(scope, thread, turn, page))
        async def denied(*args, **kwargs):
            raise NotebookAssistantError(404, "SOURCE_UNAVAILABLE", "Source revoked")
        monkeypatch.setattr(NotebookWorkspaceService, "_validate_sources", denied)
        listing = await service(scope, db, thread_id=thread.id).proposals()
        assert listing["items"] == [{"id": pending["id"], "status": "unavailable"}]
        await db.rollback()
        with pytest.raises(NotebookAssistantError) as error:
            await service(scope, db).resolve(pending["id"], NotebookProposalResolve(workspace_id=scope.workspace_id, decision="accept", expected_page_hash=pending["base_hash"]))
        assert error.value.code == "SOURCE_UNAVAILABLE"
        assert (await db.get(MemoriEntityFact, page.id, populate_existing=True)).content == page.content

@pytest.mark.asyncio
async def test_three_concurrent_accepts_apply_once_and_replay(isolated_scope, no_queue):
    scope = isolated_scope
    async with scope.sessions() as db:
        page, thread, turn = await seed_answer(scope, db)
        pending = await service(scope, db, thread_id=thread.id).suggest(proposal(scope, thread, turn, page))
    data = NotebookProposalResolve(workspace_id=scope.workspace_id, decision="accept", expected_page_hash=pending["base_hash"])
    async def accept():
        async with scope.sessions() as db:
            try:
                return await service(scope, db).resolve(pending["id"], data)
            except NotebookAssistantError as error:
                assert error.code == "THREAD_BUSY"
                return error.code
    outcomes = await asyncio.gather(accept(), accept(), accept())
    assert any(isinstance(value, dict) for value in outcomes)
    assert no_queue.call_count == 1
    async with scope.sessions() as db:
        result = await service(scope, db).resolve(pending["id"], data)
        assert result["page_content"] == "Replacement text" + page.content[5:]
        assert no_queue.call_count == 1


@pytest.mark.asyncio
async def test_context_is_not_shared_between_page_conversations(isolated_scope):
    scope = isolated_scope
    async with scope.sessions() as db:
        _, first, _ = await seed_answer(scope, db, answer="First thread private fixture")
        _, second, _ = await seed_answer(scope, db, answer="Second thread private fixture")
        first_row = await db.get(NotebookAssistantThread, first.id)
        messages = await service(scope, db, thread_id=first.id)._context(first_row, "thread fixture")
        text = str(messages)
        assert "First thread private fixture" in text and "Second thread private fixture" not in text
        assert first.id != second.id


def http_app(scope, monkeypatch, provider):
    from fastapi import FastAPI, Request
    from app.api.deps import get_current_user, get_db
    from app.api.v1 import notebook_assistant as api
    app = FastAPI()
    app.include_router(api.router, prefix="/api/v1")
    async def database():
        async with scope.sessions() as db:
            yield db
    async def principal():
        return SimpleNamespace(id=scope.user_id, role_global="USER")
    @app.middleware("http")
    async def session(request: Request, call_next):
        request.state.auth_session_id = scope.session_id
        return await call_next(request)
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = principal
    original = api._service
    monkeypatch.setattr(api, "_service", lambda *args, **kwargs: original(*args, manager=provider, **kwargs))
    monkeypatch.setattr(api, "AsyncSessionLocal", scope.sessions)
    from unittest.mock import AsyncMock
    monkeypatch.setattr(api, "_check_rate_limit", AsyncMock(return_value=(True, "")))
    monkeypatch.setattr(api, "_release_stream", AsyncMock())
    return app


@pytest.mark.asyncio
async def test_http_thread_stream_proposal_accept_and_scope(isolated_scope, provider, monkeypatch):
    import httpx
    scope = isolated_scope
    app = http_app(scope, monkeypatch, provider)
    base = f"/api/v1/study/notebook-assistant/note-{scope.note_id}"
    workspace = str(scope.workspace_id)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://isolated.invalid") as client:
        response = await client.post(base + "/threads", json={"workspace_id": workspace, "idempotency_key": str(uuid4())})
        assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
        thread_id = response.json()["id"]
        history = await client.get(base, params={"workspace_id": workspace, "thread_id": thread_id})
        assert history.status_code == 200 and history.json()["thread_id"] == thread_id
        answer = await client.post(base + "/stream", json={"workspace_id": workspace, "thread_id": thread_id,
            "question": "Explain this notebook", "page_content": "Owned saved notebook", "expected_revision": 0, "idempotency_key": str(uuid4())})
        assert answer.status_code == 200 and "event: saved" in answer.text and "event: done" in answer.text
        assert len(provider.calls) == 1
        history = (await client.get(base, params={"workspace_id": workspace, "thread_id": thread_id})).json()
        message_id = history["messages"][-1]["id"]
        default = (await client.get(base, params={"workspace_id": workspace})).json()
        assert default["messages"] == []
        payload = {"workspace_id": workspace, "thread_id": thread_id, "message_id": message_id, "operation": "replace",
            "page_hash": digest("Owned saved notebook"), "start": 0, "end": 5, "idempotency_key": str(uuid4())}
        extra = await client.post(base + "/proposals", json={**payload, "replacement": "Client cannot dictate authoritative model output"})
        assert extra.status_code == 422
        proposed = await client.post(base + "/proposals", json=payload)
        assert proposed.status_code == 200 and proposed.json()["status"] == "pending"
        proposal_id = proposed.json()["id"]
        decision = {"workspace_id": workspace, "decision": "accept", "expected_page_hash": payload["page_hash"]}
        accepted = await client.post(base + f"/proposals/{proposal_id}/resolve", json=decision)
        assert accepted.status_code == 200 and accepted.json()["proposal"]["status"] == "accepted"
        assert accepted.json()["page_content"] == provider.answer + " saved notebook"
        replay = await client.post(base + f"/proposals/{proposal_id}/resolve", json=decision)
        assert replay.status_code == 200 and replay.json() == accepted.json()
        forbidden = await client.get(f"/api/v1/study/notebook-assistant/note-{scope.other_note_id}/threads", params={"workspace_id": workspace})
        assert forbidden.status_code == 404
        assert len(provider.calls) == 1


@pytest.mark.asyncio
async def test_http_manual_save_cas_rejects_stale_draft(isolated_scope, provider, monkeypatch):
    import httpx
    from app.api.v1 import memori
    scope = isolated_scope
    app = http_app(scope, monkeypatch, provider)
    app.include_router(memori.router, prefix="/api/v1")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://isolated.invalid") as client:
        params = {"workspace_id": str(scope.workspace_id)}
        path = f"/api/v1/memori/facts/{scope.note_id}/content"
        conflict = await client.patch(path, params=params, json={"content": "Stale draft overwrite", "expected_content_hash": digest("wrong")})
        assert conflict.status_code == 409
        saved = await client.patch(path, params=params, json={"content": "Explicit current owner save", "expected_content_hash": digest("Owned saved notebook")})
        assert saved.status_code == 200 and saved.json()["content"] == "Explicit current owner save"
        stale = await client.patch(path, params=params, json={"content": "Old tab overwrite", "expected_content_hash": digest("Owned saved notebook")})
        assert stale.status_code == 409
        foreign = await client.patch(f"/api/v1/memori/facts/{scope.other_note_id}/content", params=params, json={"content": "Never write this"})
        assert foreign.status_code == 403


@pytest.mark.asyncio
async def test_file_export_validates_image_context_in_actual_nondefault_thread(isolated_scope):
    from app.schemas.document_files import DocumentExportRequest
    from app.services.study.document_file_repository import export_source
    from app.services.study.notebook_context import turn_digest
    from app.services.agentic.adapters.actor_vision import attachment_hash
    scope = isolated_scope
    async with scope.sessions() as db:
        _, thread, first = await seed_answer(scope, db)
        original = await db.get(NotebookAssistantTurn, first.id)
        original.attached_image = "data:image/png;base64,YQ=="
        original.attachment_hash = attachment_hash(original.attached_image)
        await db.flush()
        parent_hash = turn_digest(original)
        followup_id = uuid4()
        db.add(NotebookAssistantTurn(id=followup_id, thread_id=thread.id, revision=2,
            idempotency_hash=digest(str(uuid4())), request_hash=digest("followup"), question="Export followup",
            answer="Followup retaining its own image context", page_hash=digest("Owned saved notebook"),
            model="test-model", provider="test-provider", evidence_json={"context_images": [{"id": str(first.id), "hash": parent_hash}]}))
        row = await db.get(NotebookAssistantThread, thread.id)
        row.revision = 2
        await db.commit()
        body = DocumentExportRequest(workspace_id=scope.workspace_id, source_kind="notebook", page_key=f"note-{scope.note_id}", source_id=followup_id, format="txt")
        content, binding = await export_source(db, scope.user_id, body, session_id=scope.session_id)
        assert content == "Followup retaining its own image context"
        assert binding["notebook_thread_id"] == str(thread.id)
        await db.rollback()
        await db.execute(update(NotebookAssistantTurn).where(NotebookAssistantTurn.id == first.id).values(answer="Changed image context"))
        await db.commit()
        with pytest.raises(NotebookAssistantError) as error:
            await export_source(db, scope.user_id, body, session_id=scope.session_id)
        assert error.value.code == "SOURCE_UNAVAILABLE"
