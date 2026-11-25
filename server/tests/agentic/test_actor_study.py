"""Durable Study preparation, actual Jobs, root/branch/ACL gates; no live model."""
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import AgentDefinition, Document, Job, Message, MessageRole
from app.services.agentic.actor_execution import IndependentAgentExecution
from app.services.agentic.adapters.actor_study import STUDY_TOOL
from app.services.agentic.contracts import ExecutionContext, RunBudget
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.finalizer import AgenticResultFinalizer
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_independent_actors import provider
from tests.agentic.test_structured_source_anchors import source


async def setup(scope, db, grant=True):
    doc, _ = await source(db, scope)
    item = await create(scope, body(config={"capability": "AssistantAgent", "model": "fixture-text",
        "tool_ids": [STUDY_TOOL] if grant else []}))
    joined = await scope.client.post(f"/agents/conversations/{scope.conversation}/members", params=scope.query,
        json={"agent_id": item["id"]})
    assert joined.status_code == 201, joined.text
    snapshot = await AgentDefinitionRepository(db, scope.users[0], scope.workspaces[0]).dispatch_snapshot(
        scope.conversation, UUID(item["id"]), 1)
    return doc, ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0],
        conversation_id=scope.conversation, agent_snapshot=snapshot, model_requested="fixture-text", document_ids=[doc.id],
        workflow_variant="p3")


def action(kind="quiz", **values):
    return {"action": "tool", "tool": STUDY_TOOL, "arguments": {"artifact_type": kind, "title": "QA Study", **values}}


async def run(db, context, question="Create a quiz from the selected sources."):
    runtime = IndependentAgentExecution(db, context=context, question=question,
        budget=RunBudget(max_input_tokens=32000, max_steps=16, max_tool_calls=6))
    events = [row async for row in runtime.stream()]
    return runtime, events


@pytest.mark.asyncio
async def test_study_job_and_answer_publish_atomically_once_without_early_dispatch(agent_scope, db_session, monkeypatch):
    doc, context = await setup(agent_scope, db_session)
    mock = provider(monkeypatch, [action(count=5), {"action": "finish", "content": "The quiz is ready; its answer is 999."}])
    runtime, _ = await run(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    assert "999" not in runtime.result.answer and "prepared" in runtime.result.answer
    assert mock.generate_completion.await_count == 2
    assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == context.workspace_id))
    assert len(runtime.result.study_requests) == 1 and context.workspace_reads
    finalized = await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    job = await db_session.scalar(select(Job).where(Job.workspace_id == context.workspace_id))
    assert job and job.status == "QUEUED" and job.celery_task_id is None
    assert job.config_json["model"] == "fixture-text" and job.config_json["document_ids"] == [str(doc.id)]
    assert job.config_json["count"] == 5 and job.config_json["origin"] == "agent"
    assert finalized.metadata["tool_calls"][0]["result"]["run_id"] == str(job.id)
    again = await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert again.already_finalized
    assert len(list(await db_session.scalars(select(Job.id).where(Job.workspace_id == context.workspace_id)))) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("denied", ["grant", "empty_sources", "explanation", "negated", "wrong_type", "extra_scope"])
async def test_study_needs_actual_grant_explicit_current_command_and_sources(agent_scope, db_session, monkeypatch, denied):
    _, context = await setup(agent_scope, db_session, grant=denied != "grant")
    question = "Create a quiz."
    values = action()
    if denied == "empty_sources":
        context.document_ids = []
    elif denied == "explanation":
        question = "What is a quiz?"
    elif denied == "negated":
        question = "Do not create a quiz."
    elif denied == "wrong_type":
        values = action("flashcards")
    elif denied == "extra_scope":
        values["arguments"]["document_ids"] = []
    mock = provider(monkeypatch, [values, {"action": "finish", "content": "Start with a short practice session."}])
    runtime, _ = await run(db_session, context, question)
    assert not runtime.study_requests
    assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == context.workspace_id))
    assert '"success": false' in str(mock.generate_completion.await_args_list[-1].args[0])


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["archive", "version", "grant", "forged_request", "stop"])
async def test_prepared_study_cannot_publish_after_scope_or_receipt_change(agent_scope, db_session, monkeypatch, change):
    doc, context = await setup(agent_scope, db_session)
    provider(monkeypatch, [action(), {"action": "finish", "content": "Prepared."}])
    runtime, _ = await run(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    if change == "archive":
        await db_session.execute(update(Document).where(Document.id == doc.id).values(status="ARCHIVED"))
    elif change == "version":
        from app.db.models import DocumentVersion
        db_session.add(DocumentVersion(document_id=doc.id, version=99, original_file_key="synthetic-new"))
    elif change == "grant":
        await db_session.execute(update(AgentDefinition).where(AgentDefinition.id == context.agent_snapshot.agent_id)
            .values(current_revision=2))
    elif change == "forged_request":
        runtime.result.study_requests[0]["config"]["model"] = "not-the-authorized-model"
    else:
        from app.services.agentic.lifecycle import stop_independent_run
        await stop_independent_run(db_session, context.run_id, user_id=context.user_id)
    await db_session.commit()
    with pytest.raises(Exception):
        await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
    await db_session.rollback()
    assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == context.workspace_id))


@pytest.mark.asyncio
async def test_repeated_study_preparation_creates_one_job(agent_scope, db_session, monkeypatch):
    _, context = await setup(agent_scope, db_session)
    provider(monkeypatch, [action(count=5.0), action(count=5), {"action": "finish", "content": "Prepared."}])
    runtime, _ = await run(db_session, context)
    assert runtime.result.status == "completed" and len(runtime.study_requests) == 1
    await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert len(list(await db_session.scalars(select(Job.id).where(Job.workspace_id == context.workspace_id)))) == 1


@pytest.mark.asyncio
async def test_edit_study_job_rolls_back_with_answer(agent_scope, db_session, monkeypatch):
    _, context = await setup(agent_scope, db_session)
    target = Message(conversation_id=context.conversation_id, created_by=context.user_id, role=MessageRole.USER, content="Old prompt")
    db_session.add(target)
    await db_session.commit()
    context.request_source, context.edit_target_message_id = "edit_reprocess", target.id
    provider(monkeypatch, [action(), {"action": "finish", "content": "Prepared."}])
    runtime, _ = await run(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    final = await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None, commit=False)
    assert final.message.message_metadata["edit_staged"]
    assert await db_session.scalar(select(Job.id).where(Job.workspace_id == context.workspace_id))
    await db_session.rollback()
    assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == context.workspace_id))


@pytest.mark.asyncio
async def test_same_nonce_across_roots_reuses_durable_job(agent_scope, db_session, monkeypatch):
    _, context = await setup(agent_scope, db_session)
    context.request_idempotency_key = "qa-study-request"
    for index in range(2):
        provider(monkeypatch, [action(count=5), {"action": "finish", "content": "Prepared."}])
        if index:
            context = context.model_copy(update={"run_id": uuid4(), "workspace_reads": []})
        runtime, _ = await run(db_session, context)
        assert runtime.result.status == "completed", runtime.result
        await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
    assert len(list(await db_session.scalars(select(Job.id).where(Job.workspace_id == context.workspace_id)))) == 1


@pytest.mark.asyncio
async def test_failed_peer_preparation_never_queues_study_or_poison_root(agent_scope, db_session, monkeypatch):
    from tests.agentic.test_independent_actors import actors
    doc, _ = await source(db_session, agent_scope)
    definitions, context = await actors(agent_scope, db_session, [STUDY_TOOL])
    context.document_ids = [doc.id]
    mock = provider(monkeypatch, [])
    mock.generate_completion.side_effect = [
        ('{"action":"call_agent","agent_id":"' + definitions[1]["id"] + '","task":"Prepare a quiz"}', "fixture", "fixture-text"),
        (__import__('json').dumps(action()), "fixture", "fixture-text"),
        RuntimeError("fixture peer unavailable"),
        ('{"action":"finish","content":"The requested task could not finish. Try a shorter practice step."}', "fixture", "fixture-text")]
    runtime, _ = await run(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    assert not runtime.study_requests
    await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == context.workspace_id))
