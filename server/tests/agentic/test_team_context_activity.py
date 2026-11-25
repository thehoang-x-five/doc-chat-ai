"""Real scoped storage and provider doubles for linked team work and activity."""
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import ConversationSummary, Message, WorkflowOutbox
from app.services.agentic.chat_context import history_anchor, public_chat_context, public_work_context
from app.services.conversation.rolling_summary_service import summary_lineage
from app.services.conversation.rolling_summary_service import RollingSummaryService
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_chat_actor_context import message
from tests.agentic.test_independent_actors import actors, provider, run


@pytest.mark.asyncio
async def test_tool_progress_reports_only_granted_identifier_and_task_link(agent_scope, db_session, monkeypatch):
    from app.services.agentic.contracts import ToolResult
    from tests.test_source_constraint import _register_result
    definitions, context = await actors(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools",
        _register_result(ToolResult(success=True, data={"private": "PRIVATE-TOOL-RESULT"}), []))
    provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Suggest a practice step"},
        {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "PRIVATE-QUERY"}},
        {"action": "finish", "content": "Practice with a short example."},
        {"action": "finish", "content": "Start with the practice example."}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    progress = [event.payload for event in events if event.event_type == "agent_activity"]
    tools = [row for row in progress if row["state"] == "tool"]
    request = next(row for row in execution.result.collaboration if row["kind"] == "request")
    assert len(tools) == 1 and tools[0]["tool"] == "search_multimodal_evidence:v2"
    assert tools[0]["task_id"] == request["id"]
    assert all(marker not in json.dumps(progress) for marker in
        ["PRIVATE-QUERY", "PRIVATE-TOOL-RESULT", "ONLY-Alpha", "MEMORY-Beta", "arguments"])


@pytest.mark.asyncio
async def test_next_peer_builds_on_actual_completed_public_work(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "First contribution"},
        {"action": "finish", "content": "PUBLIC PEER FINDING"},
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Refine the finding"},
        {"action": "finish", "content": "Refined contribution"},
        {"action": "finish", "content": "Team synthesis"}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    prompt = mock.generate_completion.await_args_list[3].args[0]
    inbox = json.loads(prompt[1]["content"])
    assert "PUBLIC PEER FINDING" in json.dumps(json.loads(prompt[-1]["content"])["team_reply"]["completed_public_work"])
    assert all(value not in json.dumps(inbox) for value in ["ONLY-Alpha", "MEMORY-Alpha"])
    activity = [event for event in events if event.event_type == "agent_activity"]
    assert activity and all(event.run_id == context.run_id for event in activity)
    assert [event.payload["state"] for event in activity][:3] == ["thinking", "waiting_peer", "thinking"]
    assert len({event.sequence for event in events}) == len(events)
    persisted = list(await db_session.scalars(select(WorkflowOutbox).where(WorkflowOutbox.run_id == context.run_id,
        WorkflowOutbox.event_type == "agent_activity")))
    assert len(persisted) == len(activity)
    requests = [row for row in execution.result.collaboration if row["kind"] == "request"]
    replies = [row for row in execution.result.collaboration if row["kind"] == "response"]
    assert len(requests) == len(replies) and requests
    for request, reply in zip(requests, replies):
        assert reply["reply_to"] == request["id"]
        assert reply["recipient_id"] == request["author"]["id"]
        child_events = [event for event in activity if event.payload["actor_run_id"] == reply["actor_run_id"]]
        assert child_events and all(event.payload["task_id"] == request["id"] for event in child_events)
        assert all("task" not in event.payload and "arguments" not in event.payload for event in child_events)


@pytest.mark.asyncio
async def test_shared_ledger_never_copies_private_or_unknown_author_data(agent_scope, db_session):
    definitions, context = await actors(agent_scope, db_session)
    rows = [{"kind": "response", "author": {"id": definitions[1]["id"]}, "content": "Useful [55]"},
        {"kind": "tool", "author": {"id": definitions[1]["id"]}, "content": "PRIVATE TOOL"},
        {"kind": "response", "author": {"id": str(uuid4())}, "content": "FOREIGN AGENT"}]
    text = json.dumps(public_work_context(rows, context))
    assert "Useful" in text and all(value not in text for value in ["[55]", "PRIVATE TOOL", "FOREIGN AGENT"])


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["none", "legacy", "edit", "deleted", "future", "foreign"])
async def test_actor_uses_only_source_verified_summary(agent_scope, db_session, change):
    _, context = await actors(agent_scope, db_session)
    first = await message(db_session, agent_scope, "Original public input", -3)
    second = await message(db_session, agent_scope, "Original answer", -2)
    target = await message(db_session, agent_scope, "Current question", -1)
    rows = [first, second]
    if change == "future":
        rows.append(target)
    if change == "foreign":
        first.created_by = agent_scope.users[1]
        await db_session.commit()
    db_session.add(ConversationSummary(conversation_id=context.conversation_id, summary_text="SUMMARY SECRET MARKER",
        version=1, is_latest=True, messages_summarized=len(rows),
        meta_json={} if change == "legacy" else {"source_lineage": summary_lineage(rows)}))
    await db_session.commit()
    if change == "edit":
        await db_session.execute(update(Message).where(Message.id == first.id).values(content="Changed"))
        await db_session.commit()
    if change == "deleted":
        await db_session.delete(first)
        await db_session.commit()
    context.request_message_id = target.id
    anchor = await history_anchor(db_session, context)
    text = await public_chat_context(db_session, context, anchor)
    assert ("SUMMARY SECRET MARKER" in text) == (change == "none")
    context.request_source = "edit_reprocess"
    assert "SUMMARY SECRET MARKER" not in await public_chat_context(db_session, context, anchor)


@pytest.mark.asyncio
async def test_new_summary_does_not_inherit_unverified_legacy_context(agent_scope, db_session, monkeypatch):
    await message(db_session, agent_scope, "Current source one", -2)
    await message(db_session, agent_scope, "Current source two", -1)
    db_session.add(ConversationSummary(conversation_id=agent_scope.conversation, summary_text="OBSOLETE SUMMARY POISON",
        version=1, is_latest=True, messages_summarized=2, meta_json={}))
    await db_session.commit()
    llm = SimpleNamespace(_generate_answer_with_fallback=AsyncMock(return_value=("Fresh safe summary",)))
    service = RollingSummaryService(db_session)
    monkeypatch.setattr(service, "_get_llm_provider", AsyncMock(return_value=llm))
    assert await service.create_new_version(agent_scope.conversation, force=True) == "Fresh safe summary"
    prompt = llm._generate_answer_with_fallback.await_args.kwargs["question"]
    assert "Current source one" in prompt and "OBSOLETE SUMMARY POISON" not in prompt
    latest = await service._get_latest_summary(agent_scope.conversation)
    assert latest.version == 2 and latest.meta_json["source_lineage"]


@pytest.mark.asyncio
@pytest.mark.parametrize("surface", ["chat", "agent", "group"])
async def test_personal_extraction_hook_is_only_for_ordinary_chat(agent_scope, db_session, monkeypatch, surface):
    from app.queue.tasks import memori_tasks
    from app.services.conversation.chat_pipeline import ChatPipeline
    summary, title, extraction = MagicMock(), MagicMock(), MagicMock()
    monkeypatch.setattr(memori_tasks.create_rolling_summary_task, "delay", summary)
    monkeypatch.setattr(memori_tasks.auto_title_conversation_task, "delay", title)
    monkeypatch.setattr(memori_tasks.extract_memori_facts_task, "delay", extraction)
    pipeline = ChatPipeline(db_session)
    pipeline._current_user_content = "Durable preference"
    pipeline._current_user_message_id = uuid4()
    pipeline._memory_extraction_context = (agent_scope.conversation, agent_scope.workspaces[0], agent_scope.users[0])
    pipeline._dispatch_snapshot = object() if surface == "agent" else None
    pipeline._group_snapshot = object() if surface == "group" else None
    monkeypatch.setattr(pipeline, "_has_memory_signal", lambda _: True)
    assistant = SimpleNamespace(id=uuid4(), provider="fixture", model="fixture-text", latency_ms=1, message_metadata={})
    event = await pipeline._emit_saved_and_schedule_summary(assistant, agent_scope.conversation)
    assert event.type.value == "saved" and summary.call_count == 1
    assert extraction.call_count == (1 if surface == "chat" else 0)
