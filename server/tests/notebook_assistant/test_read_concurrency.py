"""Actual isolated SQL sessions: read fan-out must not masquerade as a busy writer."""
import asyncio
from uuid import uuid4

import pytest

from app.schemas.notebook_assistant import NotebookThreadCreate
from app.services.study.notebook_assistant_service import NotebookAssistantError
from app.services.study.notebook_workspace import NotebookWorkspaceService


def service(scope, db, thread_id=None):
    return NotebookWorkspaceService(db, user_id=scope.user_id, workspace_id=scope.workspace_id,
        session_id=scope.session_id, page_key=f"note-{scope.note_id}", thread_id=thread_id)


@pytest.mark.asyncio
async def test_new_thread_history_list_and_proposals_can_overlap(isolated_scope):
    scope = isolated_scope
    async with scope.sessions() as create:
        thread = await service(scope, create).create_thread(NotebookThreadCreate(
            workspace_id=scope.workspace_id, idempotency_key=uuid4()))
    async with scope.sessions() as first, scope.sessions() as second, scope.sessions() as third:
        # Keep all three transactions open, reproducing the UI's read fan-out.
        history, threads, proposals = await asyncio.gather(
            service(scope, first, thread["id"]).history(),
            service(scope, second).threads(),
            service(scope, third, thread["id"]).proposals())
        assert history.thread_id == thread["id"] and history.messages == []
        assert any(row["id"] == thread["id"] for row in threads["items"])
        assert proposals["items"] == []


@pytest.mark.asyncio
async def test_create_waits_briefly_for_metadata_read_then_commits_once(isolated_scope):
    scope = isolated_scope
    async with scope.sessions() as reader, scope.sessions() as writer:
        await service(scope, reader).threads()
        task = asyncio.create_task(service(scope, writer).create_thread(NotebookThreadCreate(
            workspace_id=scope.workspace_id, idempotency_key=uuid4())))
        try:
            await asyncio.sleep(0.08)
            assert not task.done()
            await reader.rollback()
            thread = await asyncio.wait_for(task, 3)
            assert thread["revision"] == 0 and not thread["is_default"]
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)


@pytest.mark.asyncio
async def test_shared_reads_do_not_bypass_active_writer(isolated_scope):
    scope = isolated_scope
    async with scope.sessions() as writer, scope.sessions() as reader:
        await service(scope, writer)._write_lock()
        with pytest.raises(NotebookAssistantError) as error:
            await service(scope, reader).history()
        assert error.value.code == "THREAD_BUSY"
        await reader.rollback()
        await writer.rollback()
        assert (await service(scope, reader).history()).messages == []


@pytest.mark.asyncio
async def test_cancelled_wait_does_not_leak_exclusive_page_lock(isolated_scope):
    scope = isolated_scope
    async with scope.sessions() as reader, scope.sessions() as writer, scope.sessions() as observer:
        await service(scope, reader).threads()
        task = asyncio.create_task(service(scope, writer)._write_lock())
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await writer.rollback()
        assert (await service(scope, observer).history()).messages == []
