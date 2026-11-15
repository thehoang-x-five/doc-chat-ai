"""Actor history must follow the public Chat branch, including edit rollback."""
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import delete, select, update

from app.db.models import AgentRun, Message, MessageRole
from app.db.models import StudyArtifact
from app.services.agentic.chat_context import history_anchor, public_chat_context
from app.services.agentic.finalizer import AgenticResultFinalizer
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run


async def message(db, scope, content, offset=0, *, role=MessageRole.USER, user=None, metadata=None):
    row = Message(conversation_id=scope.conversation, created_by=user or scope.users[0], role=role,
        content=content, created_at=datetime.now(timezone.utc) + timedelta(minutes=offset),
        message_metadata=metadata or {})
    db.add(row)
    await db.commit()
    return row


@pytest.mark.asyncio
async def test_group_peer_sees_public_branch_and_addressed_task_not_private_trace(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    definitions, context = await actors(scope, db_session)
    await message(db_session, scope, "PUBLIC PREVIOUS TOPIC [91]", -5)
    await message(db_session, scope, "FOREIGN USER PRIVATE", -4, user=scope.users[1])
    await message(db_session, scope, "BLOCKED INPUT", -3, metadata={"input_blocked": True})
    await message(db_session, scope, "UNPUBLISHED EDIT", -2, metadata={"edit_staged": True})
    current = await message(db_session, scope, "Current request", -1)
    await message(db_session, scope, "FUTURE BRANCH", 1)
    context.request_message_id = current.id
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Prepare one exercise"},
        {"action": "finish", "content": "One exercise."}, {"action": "finish", "content": "Practice it."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    leader = json.loads(mock.generate_completion.await_args_list[0].args[0][1]["content"])
    peer = json.loads(mock.generate_completion.await_args_list[1].args[0][1]["content"])
    assert "PUBLIC PREVIOUS TOPIC" in leader["conversation_context"]
    assert all(text not in leader["conversation_context"] for text in ["[91]", "FOREIGN", "BLOCKED", "UNPUBLISHED", "FUTURE", "Current request"])
    assert "PUBLIC PREVIOUS TOPIC" in peer["conversation_context"] and peer["task"] == "Prepare one exercise"
    assert all(text not in json.dumps(peer) for text in ["MEMORY-Alpha", "ONLY-Alpha", "FOREIGN USER PRIVATE", "FUTURE BRANCH"])
    assert peer["team"]["role"] == "member" and peer["team"]["coordinator"]["id"] == definitions[0]["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["unpublished", "deleted", "staged", "future", "failed"])
async def test_private_actor_history_requires_surviving_published_parent(agent_scope, db_session, monkeypatch, state):
    scope = agent_scope
    _, context = await actors(scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "OLD PRIVATE ACTOR TRACE"}])
    first, _ = await run(db_session, context, question="PRIVATE OLD TASK")
    assert first.result.status == "completed"
    if state != "unpublished":
        published = await AgenticResultFinalizer(db_session).finalize(result=first.result, context=context,
            conversation_id=scope.conversation, requested_model=None)
        if state == "deleted":
            await db_session.execute(delete(Message).where(Message.id == published.message.id))
        elif state == "staged":
            await db_session.execute(update(Message).where(Message.id == published.message.id).values(message_metadata={"edit_staged": True}))
        elif state == "failed":
            await db_session.execute(update(AgentRun).where(AgentRun.id == context.run_id).values(status="failed"))
        await db_session.commit()
    target = await message(db_session, scope, "Replacement request", -10 if state == "future" else 1)
    context = context.model_copy(update={"run_id": uuid4(), "request_source": "edit_reprocess",
        "request_message_id": target.id, "edit_target_message_id": target.id})
    mock = provider(monkeypatch, [{"action": "finish", "content": "Fresh response."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    assert "PRIVATE OLD TASK" not in json.dumps(mock.generate_completion.await_args.args[0])
    # An already-published answer is still public Chat history, even if a
    # deliberately corrupt fixture later changes the parent's status.
    prompt = mock.generate_completion.await_args.args[0]
    assert "OLD PRIVATE ACTOR TRACE" not in json.dumps(prompt[2:] if state == "failed" else prompt)


@pytest.mark.asyncio
async def test_edit_missing_or_foreign_boundary_fails_before_provider(agent_scope, db_session, monkeypatch):
    _, context = await actors(agent_scope, db_session)
    target = await message(db_session, agent_scope, "Other principal", user=agent_scope.users[1])
    context = context.model_copy(update={"request_source": "edit_reprocess", "edit_target_message_id": target.id})
    mock = provider(monkeypatch, [])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "failed"
    assert mock.generate_completion.await_count == 0
    assert not await db_session.scalar(select(Message.id).where(Message.role == MessageRole.ASSISTANT,
        Message.conversation_id == context.conversation_id))


@pytest.mark.asyncio
async def test_shared_context_helper_uses_same_edit_cutoff_as_actor(agent_scope, db_session):
    _, context = await actors(agent_scope, db_session)
    await message(db_session, agent_scope, "BEFORE TARGET", -2)
    target = await message(db_session, agent_scope, "TARGET OLD CONTENT", -1)
    await message(db_session, agent_scope, "AFTER TARGET", 0)
    context = context.model_copy(update={"request_source": "edit_reprocess", "edit_target_message_id": target.id})
    anchor = await history_anchor(db_session, context)
    text = await public_chat_context(db_session, context, anchor)
    assert text == "USER: BEFORE TARGET" or text == "user: BEFORE TARGET"


@pytest.mark.asyncio
async def test_chat_and_actor_outputs_share_redaction_before_events_and_draft_storage(agent_scope, db_session, monkeypatch):
    from app.services.conversation.chat_pipeline import ChatPipeline
    from app.services.quality.output_safety import sanitize_output_content
    secret = "ghp_" + "A" * 24
    unsafe = f"Contact example@example.test, 0901234567, {secret}. Cost 1.000.000.000."
    safe, _ = sanitize_output_content(unsafe)
    assert ChatPipeline(db_session)._sanitize_output_content(unsafe)[0] == safe
    definitions, context = await actors(agent_scope, db_session, ["create_text_file:v1"])
    provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": unsafe},
        {"action": "tool", "tool": "create_text_file:v1", "arguments": {"filename": "safe.md", "content": unsafe}},
        {"action": "finish", "content": unsafe}, {"action": "finish", "content": unsafe}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    assert execution.result.answer == "**Additional AI knowledge**\n\n" + safe and "1.000.000.000" in safe
    assert execution.result.source_policy["basis"] == "background"
    public = json.dumps([event.model_dump(mode="json") for event in events])
    assert all(value not in public for value in [secret, "example@example.test", "0901234567"])
    artifact = await db_session.scalar(select(StudyArtifact).where(StudyArtifact.workspace_id == agent_scope.workspaces[0]))
    assert artifact.content_markdown == safe and artifact.meta_json["output_safety"]


def test_secret_only_response_is_redacted_without_needing_another_warning():
    from app.services.quality.output_safety import sanitize_output_content
    text, warnings = sanitize_output_content("ghp_" + "B" * 24)
    assert text == "[REDACTED_SECRET]" and warnings[0]["type"] == "secret_leak"
