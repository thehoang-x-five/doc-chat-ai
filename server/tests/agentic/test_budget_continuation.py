"""Bounded user-turn handoff, not autonomous or private-session resume."""
import json
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.db.models import AgentRun, Document, Message, MessageRole
from app.services.agentic.actor_execution import AgentActor
from app.services.agentic.budget import BudgetExceeded
from app.services.agentic.contracts import Evidence, ToolResult, VerificationResult
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agents.critic_agent import CriticVerificationAgent
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run


async def partial_run(scope, db, monkeypatch, *, source=False, reason="MAX_INPUT_TOKENS", overspent=False, edit=False):
    definitions, context = await actors(scope, db, ["search_multimodal_evidence:v2"] if source else [])
    question = "According to the source, check the count then review it" if source else "Design an exercise then review it"
    original = Message(conversation_id=scope.conversation, created_by=context.user_id,
        role=MessageRole.USER, content=question)
    db.add(original)
    await db.commit()
    context.request_message_id = original.id
    if edit:
        context.request_source = "edit_reprocess"
        context.edit_target_message_id = original.id
        context.request_message_id = None
    document = None
    outputs = [{"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Read the count" if source else "Design an exercise"}]
    if source:
        from tests.test_source_constraint import _register_result
        document = Document(workspace_id=context.workspace_id, created_by=context.user_id,
            title="Count fixture", source="text", doc_type="text", status="READY")
        db.add(document)
        await db.commit()
        context.document_ids = [document.id]
        evidence = Evidence(document_id=document.id, excerpt="The count is 24.", title=document.title,
            content_hash="fixture", access_scope="fixture", tool_name="fixture", tool_version="v1")
        monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools",
            _register_result(ToolResult(success=True, evidence=[evidence]), []))
        outputs += [{"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "count"}}]

        async def verify(_self, **kwargs):
            return VerificationResult(action="accept", claims=[{"claim_id": claim.id, "status": "supported",
                "confidence": .9, "evidence_ids": claim.evidence_ids}
                for claim in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "fixture", "fixture-text"

        monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    outputs += [{"action": "finish", "content": "The count is 24 [1]." if source else "PUBLIC-COMPLETED: test an empty list."}]
    model = provider(monkeypatch, outputs)
    generate = AgentActor.generate

    async def exhausted(actor):
        if not actor.ancestors and actor.sequence >= 1:
            actor.history.append({"role": "assistant", "content": "SECRET-INTERRUPTED-UNREVIEWED"})
            if overspent:
                actor.runtime.tracker.usage.input_tokens = 32001
            raise BudgetExceeded(reason)
        return await generate(actor)

    monkeypatch.setattr(AgentActor, "generate", exhausted)
    execution, _ = await run(db, context, question, max_steps=16, max_input_tokens=32000, max_output_tokens=10000)
    monkeypatch.setattr(AgentActor, "generate", generate)
    return context, execution, model, document


@pytest.mark.asyncio
async def test_budget_handoff_publishes_once_and_new_user_turn_sees_only_public_work(agent_scope, db_session, monkeypatch):
    context, execution, model, _ = await partial_run(agent_scope, db_session, monkeypatch)
    result = execution.result
    assert result.status == "completed" and result.continuation.requires_user_turn
    assert result.usage["input_tokens"] <= 32000 and model.generate_completion.await_count == 2
    assert "SECRET-INTERRUPTED" not in result.answer and not result.source_policy
    assert not execution.open_children
    assert all(row.status in {"completed", "failed"} for row in await db_session.scalars(
        select(AgentRun).where(AgentRun.conversation_id == context.conversation_id, AgentRun.id != context.run_id)))
    finalizer = AgenticResultFinalizer(db_session)
    published = await finalizer.finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    again = await finalizer.finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert published.message.id == again.message.id
    assert published.metadata["continuation"]["reason"] == "input_budget"
    assert not published.citations and published.metadata["provider"] == "runtime"
    # No automatic new run/call. A new USER message is the continuation boundary.
    next_question = Message(conversation_id=context.conversation_id, created_by=context.user_id,
        role=MessageRole.USER, content="Tiếp tục phần còn lại")
    db_session.add(next_question)
    await db_session.commit()
    next_context = context.model_copy(update={"run_id": uuid4(), "request_message_id": next_question.id,
        "context_reads": [], "memory_read_revisions": {}})
    next_model = provider(monkeypatch, [{"action": "finish", "content": "Next, compare the empty-list result with one item."}])
    second, _ = await run(db_session, next_context, next_question.content, max_input_tokens=32000)
    assert second.result.status == "completed" and second.result.continuation is None
    prompt = json.dumps(next_model.generate_completion.await_args_list[0].args[0])
    assert "PUBLIC-COMPLETED" in prompt and "unfinished work" in prompt
    tail = json.loads(next_model.generate_completion.await_args_list[0].args[0][-1]["content"])["team_reply"]
    assert tail["completed_public_work"][0]["content"] == "PUBLIC-COMPLETED: test an empty list."
    inbox = json.loads(next_model.generate_completion.await_args_list[0].args[0][1]["content"])
    assert inbox["team"]["original_goal"] == "Design an exercise then review it"
    assert any(row["kind"] == "goal" and row["source_id"] == str(context.request_message_id)
        for row in second.result.context_usage["items"])
    assert prompt.count("PUBLIC-COMPLETED") == 1
    assert "SECRET-INTERRUPTED" not in prompt and "ONLY-Beta" not in prompt and "MEMORY-Beta" not in prompt
    from app.services.conversation.context_service import ContextScope, ContextService
    service = ContextService(db_session)
    bundle = await service.build(ContextScope(context.user_id, context.workspace_id, context.conversation_id, "group"),
        "continue", members=context.group_snapshot.members)
    assert bundle.continuation_work
    saved = await db_session.get(Message, published.message.id)
    saved.message_metadata = {**saved.message_metadata, "continuation": {**saved.message_metadata["continuation"],
        "requires_user_turn": False}}
    await db_session.commit()
    from fastapi import HTTPException
    with pytest.raises(HTTPException):
        await service.validate(bundle, lock=True)


@pytest.mark.asyncio
@pytest.mark.parametrize("reason,overspent", [("MAX_AGENT_STEPS", False), ("AGENT_TIMEOUT", False),
    ("MAX_INPUT_TOKENS", True)])
async def test_other_failures_and_observed_overspend_are_not_masked_as_handoff(agent_scope, db_session, monkeypatch,
        reason, overspent):
    _, execution, _, _ = await partial_run(agent_scope, db_session, monkeypatch, reason=reason, overspent=overspent)
    assert execution.result.status == "failed" and execution.result.continuation is None
    assert execution.result.error_code == reason


@pytest.mark.asyncio
async def test_edit_handoff_stays_staged_and_rollback_leaves_no_published_message(agent_scope, db_session, monkeypatch):
    context, execution, _, _ = await partial_run(agent_scope, db_session, monkeypatch, edit=True)
    assert execution.result.continuation.source_user_message_id == context.edit_target_message_id
    staged = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=context.conversation_id, requested_model=None, commit=False)
    assert staged.message.id is not None
    await db_session.rollback()
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id,
        Message.role == MessageRole.ASSISTANT))
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert root.status == "running" and root.response_message_id is None


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["archive", "stop", "forged_exchange", "forged_answer", "forged_goal"])
async def test_handoff_revalidates_public_sources_stop_and_exchange_receipts(agent_scope, db_session, monkeypatch, change):
    context, execution, _, document = await partial_run(agent_scope, db_session, monkeypatch, source=True)
    assert execution.result.continuation is not None, execution.result
    if change == "archive":
        document.status = "ARCHIVED"
    elif change == "stop":
        root = await db_session.get(AgentRun, context.run_id)
        root.status = "cancelled"
    elif change == "forged_exchange":
        execution.result.continuation.completed_exchange_ids = [uuid4()]
    elif change == "forged_answer":
        execution.result.answer = "Unreviewed source claim without a citation."
    else:
        execution.result.continuation.goal_message_id = uuid4()
    await db_session.commit()
    with pytest.raises((ValueError, RuntimeError)):
        await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
    await db_session.rollback()
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id,
        Message.role == MessageRole.ASSISTANT))
