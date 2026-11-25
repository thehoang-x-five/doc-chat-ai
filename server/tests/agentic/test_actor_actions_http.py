"""Real HTTP and database branch/dispatch boundaries with provider/broker doubles."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import Job, Message, MessageRole
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_actor_study import setup, action
from tests.agentic.test_independent_actors import provider


@pytest.mark.asyncio
@pytest.mark.parametrize("edit,succeeds", [(False, True), (True, True), (True, False)])
async def test_study_dispatch_observes_only_committed_message_and_edit_branch(
        agent_scope, db_session, monkeypatch, edit, succeeds):
    from app.api.v1 import chat as api
    from app.queue.tasks import memori_tasks
    from app.services.study.study_transformation_service import StudyTransformationService
    _, context = await setup(agent_scope, db_session)
    target_id = old_id = None
    if edit:
        original = Message(conversation_id=context.conversation_id, created_by=context.user_id,
            role=MessageRole.USER, content="Original request")
        db_session.add(original)
        await db_session.commit()
        target_id = original.id
        old = Message(conversation_id=context.conversation_id, created_by=context.user_id,
            role=MessageRole.ASSISTANT, content="Original answer")
        db_session.add(old)
        await db_session.commit()
        old_id = old.id
    model = provider(monkeypatch, [action(), {"action": "finish", "content": "Prepared."}])
    if not succeeds:
        model.generate_completion.side_effect = RuntimeError("fixture provider unavailable")
    monkeypatch.setattr("app.services.quality.guardrails_service.GuardrailsService.check_input",
        AsyncMock(return_value=SimpleNamespace(passed=True)))
    monkeypatch.setattr(api, "_check_rate_limit", AsyncMock(return_value=(True, "")))
    monkeypatch.setattr(api, "_release_stream", AsyncMock())
    monkeypatch.setattr(api, "_get_cloudcode_account_scope", AsyncMock(return_value=[]))
    monkeypatch.setattr(memori_tasks.create_rolling_summary_task, "delay", lambda *args, **kwargs: None)
    monkeypatch.setattr(memori_tasks.auto_title_conversation_task, "delay", lambda *args, **kwargs: None)
    dispatched = []
    async def dispatch(_service, *, run_ids, limit):
        # A different connection must see both rows and the final branch before any enqueue.
        async with async_sessionmaker(db_session.bind, expire_on_commit=False)() as observed:
            job = await observed.scalar(select(Job).where(Job.id.in_(run_ids)))
            answer = await observed.scalar(select(Message).where(Message.conversation_id == context.conversation_id,
                Message.role == MessageRole.ASSISTANT))
            assert job and answer and not answer.message_metadata.get("edit_staged")
            if edit:
                assert (await observed.get(Message, target_id)).content == "Create a quiz."
                assert await observed.get(Message, old_id) is None
            dispatched.extend(run_ids)
        return 0
    monkeypatch.setattr(StudyTransformationService, "dispatch_pending", dispatch)
    agent_scope.client._transport.app.include_router(api.router)
    await db_session.rollback()
    fields = {"agent_id": str(context.agent_snapshot.agent_id), "agent_revision": 1,
        "document_ids": [str(item) for item in context.document_ids]}
    if edit:
        response = await agent_scope.client.put(f"/chat/conversations/{context.conversation_id}/messages/{target_id}/edit",
            json={**fields, "content": "Create a quiz."})
    else:
        response = await agent_scope.client.post("/chat/stream", json={**fields, "question": "Create a quiz.",
            "workspace_id": str(context.workspace_id), "conversation_id": str(context.conversation_id)})
    assert response.status_code == 200, response.text
    db_session.expire_all()
    if succeeds:
        assert "event: saved" in response.text and "event: done" in response.text, response.text[-2000:]
        assert len(dispatched) == 1
    else:
        assert "event: error" in response.text and not dispatched
        assert (await db_session.get(Message, target_id)).content == "Original request"
        assert (await db_session.get(Message, old_id)).content == "Original answer"
        assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == context.workspace_id))
