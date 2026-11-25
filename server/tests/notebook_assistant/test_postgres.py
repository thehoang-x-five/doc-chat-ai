"""Owned PostgreSQL fixtures and provider doubles, never live model calls."""
import asyncio
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select, update

from app.db.models import (
    Conversation, MemoriEntity, MemoriEntityFact, MemoriSession,
    NotebookAssistantThread, NotebookAssistantTurn, RefreshToken, User, WorkspaceUser,
)
from app.schemas.notebook_assistant import NotebookAssistantSend
from app.services.study.notebook_assistant_service import (
    HISTORY_TURNS, NotebookAssistantError, NotebookAssistantService, digest,
)


def data(scope, **updates):
    value = dict(workspace_id=scope.workspace_id, question="Explain the notebook page",
                 page_content="Current notebook text", expected_revision=0, idempotency_key=str(uuid4()))
    value.update(updates)
    return NotebookAssistantSend(**value)


def service(scope, db, provider, **updates):
    value = dict(user_id=scope.user_id, workspace_id=scope.workspace_id, session_id=scope.session_id,
                 page_key=scope.draft_key, manager=provider)
    value.update(updates)
    return NotebookAssistantService(db, **value)


async def assert_no_turn(scope):
    async with scope.sessions() as db:
        assert await db.scalar(select(NotebookAssistantThread.id).where(
            NotebookAssistantThread.workspace_id == scope.workspace_id)) is None


@pytest.mark.asyncio
async def test_history_saved_ids_replay_and_no_chat_or_memory_writes(isolated_scope, provider, caplog):
    import json
    import logging
    caplog.set_level(logging.INFO, logger="app.services.conversation.turn_observability")
    scope, request = isolated_scope, data(isolated_scope)
    async with scope.sessions() as db:
        initial = await service(scope, db, provider).history()
        assert initial.revision == 0 and initial.messages == []
        await db.rollback()
        first = await service(scope, db, provider).send(request)
        row = await db.get(NotebookAssistantTurn, first.messages[1].id)
        completed = [json.loads(record.message) for record in caplog.records
            if record.name == "app.services.conversation.turn_observability"
            and json.loads(record.message)["event"] == "execution_finished"]
        assert completed and {item["surface"] for item in completed} == {"notebook"}
        assert {item["trace_id"] for item in completed} == {row.evidence_json["execution_trace_id"]}
        event_count = len(caplog.records)
        replay = await service(scope, db, provider).send(request)
        assert not any(record.name == "app.services.conversation.turn_observability"
            for record in caplog.records[event_count:])
        assert replay.replayed and first.messages == replay.messages and first.saved_event() == replay.saved_event()
        history = await service(scope, db, provider).history()
        assert history.revision == 1 and history.messages == list(first.messages)
        assert first.page_hash == digest(request.page_content)
        assert len(provider.calls) == 1
        assert await db.scalar(select(func.count()).select_from(Conversation).where(Conversation.workspace_id == scope.workspace_id)) == 0
        assert await db.scalar(select(func.count()).select_from(MemoriEntityFact).join(MemoriEntity).where(MemoriEntity.workspace_id == scope.workspace_id)) == 3
        assert await db.scalar(select(func.count()).select_from(MemoriSession).join(MemoriEntity).where(MemoriEntity.workspace_id == scope.workspace_id)) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [("question", "Different question"), ("page_content", "Changed page"),
    ("selection", "Changed selection"), ("model", "different-model"), ("output_language", "en"), ("expected_revision", 1)])
async def test_changed_fingerprint_conflicts_without_new_model(isolated_scope, provider, field, value):
    scope, request = isolated_scope, data(isolated_scope)
    async with scope.sessions() as db:
        await service(scope, db, provider).send(request)
        with pytest.raises(NotebookAssistantError) as caught:
            await service(scope, db, provider).send(request.model_copy(update={field: value}))
        assert caught.value.code == "IDEMPOTENCY_MISMATCH" and len(provider.calls) == 1


@pytest.mark.asyncio
async def test_bounded_history_retains_old_idempotency_receipt(isolated_scope, provider):
    scope, original = isolated_scope, data(isolated_scope)
    async with scope.sessions() as db:
        first = await service(scope, db, provider).send(original)
        for revision in range(1, HISTORY_TURNS + 2):
            await service(scope, db, provider).send(data(scope, expected_revision=revision))
        history = await service(scope, db, provider).history()
        assert len(history.messages) == HISTORY_TURNS * 2
        assert first.messages[1].id not in {message.id for message in history.messages}
        await db.rollback()
        calls = len(provider.calls)
        replay = await service(scope, db, provider).send(original)
        assert replay.messages == first.messages and replay.revision == first.revision
        assert len(provider.calls) == calls


@pytest.mark.asyncio
async def test_reset_cas_tombstone_and_new_turn(isolated_scope, provider):
    scope, request = isolated_scope, data(isolated_scope)
    async with scope.sessions() as db:
        await service(scope, db, provider).send(request)
        with pytest.raises(NotebookAssistantError) as caught:
            await service(scope, db, provider).reset(0)
        assert caught.value.code == "REVISION_CONFLICT"
        cleared = await service(scope, db, provider).reset(1)
        assert cleared.revision == 2 and cleared.messages == []
        assert (await service(scope, db, provider).history()).messages == []
        await db.rollback()
        with pytest.raises(NotebookAssistantError) as caught:
            await service(scope, db, provider).send(request)
        assert caught.value.code == "IDEMPOTENCY_RESET" and len(provider.calls) == 1
        receipts = list(await db.scalars(select(NotebookAssistantTurn)))
        own = [receipt for receipt in receipts if receipt.idempotency_hash == digest(request.idempotency_key)]
        assert len(own) == 1 and own[0].question is None and own[0].answer is None
        await db.rollback()
        result = await service(scope, db, provider).send(data(scope, expected_revision=2))
        assert result.revision == 3


@pytest.mark.asyncio
async def test_stale_revision_and_reset_empty_are_monotonic(isolated_scope, provider):
    scope = isolated_scope
    async with scope.sessions() as db:
        result = await service(scope, db, provider).reset(0)
        assert result.revision == 1
        with pytest.raises(NotebookAssistantError) as caught:
            await service(scope, db, provider).send(data(scope))
        assert caught.value.code == "REVISION_CONFLICT" and provider.calls == []
        with pytest.raises(NotebookAssistantError):
            await service(scope, db, provider).reset(0)


@pytest.mark.asyncio
async def test_owner_workspace_page_and_saved_fact_isolation(isolated_scope, provider):
    scope = isolated_scope
    async with scope.sessions() as db:
        await service(scope, db, provider, page_key=f"note-{scope.note_id}").send(data(scope))
        for changes in [dict(page_key=scope.draft_key), dict(page_key=f"draft-{uuid4()}"),
                        dict(workspace_id=scope.second_workspace_id),
                        dict(user_id=scope.other_id, session_id=scope.other_session_id)]:
            history = await service(scope, db, provider, **changes).history()
            assert history.messages == [] and history.revision == 0
            await db.rollback()
        for key in [f"note-{scope.other_note_id}", f"note-{scope.memory_id}", "note-2147483647"]:
            with pytest.raises(NotebookAssistantError) as caught:
                await service(scope, db, provider, page_key=key).history()
            assert caught.value.code == "PAGE_UNAVAILABLE"
            await db.rollback()
        with pytest.raises(NotebookAssistantError):
            await service(scope, db, provider, page_key=f"note-{scope.note_id}", workspace_id=scope.second_workspace_id).history()
        assert len(provider.calls) == 1


@pytest.mark.asyncio
async def test_duplicate_concurrent_send_and_reset_share_write_lock(isolated_scope, provider):
    scope, request = isolated_scope, data(isolated_scope)
    entered, release = asyncio.Event(), asyncio.Event()
    async def pause():
        entered.set()
        await release.wait()
    provider.hook = pause
    async with scope.sessions() as first, scope.sessions() as second:
        task = asyncio.create_task(service(scope, first, provider).send(request))
        try:
            await asyncio.wait_for(entered.wait(), 5)
            for operation in [lambda: service(scope, second, provider).send(request),
                              lambda: service(scope, second, provider).send(data(scope)),
                              lambda: service(scope, second, provider).reset(0)]:
                with pytest.raises(NotebookAssistantError) as caught:
                    await operation()
                assert caught.value.code == "THREAD_BUSY"
            assert len(provider.calls) == 1
        finally:
            release.set()
            first_result = await asyncio.wait_for(task, 5)
        replay = await service(scope, second, provider).send(request)
        assert replay.messages == first_result.messages and len(provider.calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("revocation", ["membership", "session", "account", "page", "page_owner"])
async def test_revoke_between_provider_and_publication(isolated_scope, provider, revocation):
    scope = isolated_scope
    async def revoke():
        async with scope.sessions() as control:
            if revocation == "membership":
                statement = delete(WorkspaceUser).where(WorkspaceUser.user_id == scope.user_id, WorkspaceUser.workspace_id == scope.workspace_id)
            elif revocation == "session":
                statement = update(RefreshToken).where(RefreshToken.id == scope.session_id).values(revoked_at=datetime.now(timezone.utc))
            elif revocation == "account":
                statement = update(User).where(User.id == scope.user_id).values(is_active=False)
            elif revocation == "page":
                statement = delete(MemoriEntityFact).where(MemoriEntityFact.id == scope.note_id)
            else:
                # Move the page to a different existing entity, not a conflicting entity identity.
                other_entity = await control.scalar(select(MemoriEntity.id).where(MemoriEntity.external_id == str(scope.other_id), MemoriEntity.workspace_id == scope.workspace_id))
                statement = update(MemoriEntityFact).where(MemoriEntityFact.id == scope.note_id).values(entity_id=other_entity)
            await control.execute(statement)
            await control.commit()
    provider.hook = revoke
    async with scope.sessions() as db:
        with pytest.raises(NotebookAssistantError):
            await service(scope, db, provider, page_key=f"note-{scope.note_id}").send(data(scope))
    assert len(provider.calls) == 1
    await assert_no_turn(scope)


@pytest.mark.asyncio
@pytest.mark.parametrize("revocation", ["membership", "session", "page"])
async def test_publication_lock_rechecks_stale_admission(isolated_scope, provider, monkeypatch, revocation):
    scope = isolated_scope
    async with scope.sessions() as db:
        instance = service(scope, db, provider, page_key=f"note-{scope.note_id}")
        original = instance.authorize
        async def authorize(*, locked=False):
            if locked:
                async with scope.sessions() as control:
                    if revocation == "membership":
                        statement = delete(WorkspaceUser).where(WorkspaceUser.user_id == scope.user_id, WorkspaceUser.workspace_id == scope.workspace_id)
                    elif revocation == "session":
                        statement = update(RefreshToken).where(RefreshToken.id == scope.session_id).values(revoked_at=datetime.now(timezone.utc))
                    else:
                        statement = delete(MemoriEntityFact).where(MemoriEntityFact.id == scope.note_id)
                    await control.execute(statement)
                    await control.commit()
            return await original(locked=locked)
        monkeypatch.setattr(instance, "authorize", authorize)
        with pytest.raises(NotebookAssistantError):
            await instance.send(data(scope))
    await assert_no_turn(scope)


@pytest.mark.asyncio
async def test_cancel_rolls_back_and_releases_advisory_lock(isolated_scope, provider):
    scope = isolated_scope
    entered = asyncio.Event()
    async def pause():
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            return  # A late provider result must still never publish.
    provider.hook = pause
    async with scope.sessions() as first:
        task = asyncio.create_task(service(scope, first, provider).send(data(scope)))
        await asyncio.wait_for(entered.wait(), 5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, 5)
    await assert_no_turn(scope)
    provider.hook = None
    async with scope.sessions() as second:
        result = await service(scope, second, provider).send(data(scope))
        assert result.revision == 1


@pytest.mark.asyncio
async def test_existing_receipt_requires_current_membership(isolated_scope, provider):
    scope, request = isolated_scope, data(isolated_scope)
    async with scope.sessions() as db:
        await service(scope, db, provider).send(request)
    async with scope.sessions() as control:
        await control.execute(delete(WorkspaceUser).where(WorkspaceUser.user_id == scope.user_id, WorkspaceUser.workspace_id == scope.workspace_id))
        await control.commit()
    async with scope.sessions() as db:
        for operation in [lambda: service(scope, db, provider).send(request), lambda: service(scope, db, provider).history(), lambda: service(scope, db, provider).reset(1)]:
            with pytest.raises(NotebookAssistantError):
                await operation()
            await db.rollback()
    assert len(provider.calls) == 1


@pytest.mark.asyncio
async def test_history_snapshot_serializes_with_send_and_reset(isolated_scope, provider, monkeypatch):
    scope = isolated_scope
    entered, release = asyncio.Event(), asyncio.Event()
    async with scope.sessions() as first, scope.sessions() as second:
        await service(scope, first, provider).send(data(scope))
        reader = service(scope, first, provider)
        original = reader._thread
        async def paused_thread():
            thread = await original()
            entered.set()
            await release.wait()
            return thread
        monkeypatch.setattr(reader, "_thread", paused_thread)
        task = asyncio.create_task(reader.history())
        try:
            await asyncio.wait_for(entered.wait(), 5)
            for operation in [lambda: service(scope, second, provider).send(data(scope, expected_revision=1)),
                              lambda: service(scope, second, provider).reset(1)]:
                with pytest.raises(NotebookAssistantError) as caught:
                    await operation()
                assert caught.value.code == "THREAD_BUSY"
                await second.rollback()
            concurrent = await service(scope, second, provider).history()
            assert concurrent.revision == 1 and len(concurrent.messages) == 2
            await second.rollback()
        finally:
            release.set()
            history = await asyncio.wait_for(task, 5)
            await first.rollback()
        assert history.revision == 1 and len(history.messages) == 2
        assert (await service(scope, second, provider).reset(1)).revision == 2
        assert (await service(scope, second, provider).history()).messages == []
