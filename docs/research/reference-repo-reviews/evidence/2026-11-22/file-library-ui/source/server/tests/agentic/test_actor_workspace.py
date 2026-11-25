"""Native workspace tools: actual PostgreSQL/ACL/branch gates, provider doubles."""
import json
import asyncio
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import delete, select, update

from app.db.models import AgentRun, Chunk, Conversation, Document, DocumentVersion, Message, MessageRole, StudyArtifact, WorkflowOutbox
from app.services.agentic.actor_execution import AgentActor, IndependentAgentExecution
from app.services.agentic.adapters.actor_workspace import register_actor_workspace_tools, validate_workspace_reads, WORKSPACE_TOOLS
from app.services.agentic.contracts import RunBudget
from app.services.agentic.dispatch import ensure_dispatch_valid
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.tool_registry import ToolRegistry
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run
from tests.agentic.test_structured_source_anchors import source


async def setup(scope, db):
    definitions, context = await actors(scope, db, sorted(WORKSPACE_TOOLS))
    context.agent_snapshot = next(row for row in context.group_snapshot.members if str(row.agent_id) == definitions[1]["id"])
    registry = ToolRegistry()
    register_actor_workspace_tools(registry, db)
    return context, registry


async def invoke(registry, context, name, values=None):
    result, _ = await registry.execute(name + ":v1", context=context, step_key=str(uuid4()), tool_input=values or {})
    return result


async def draft(db, context, *, room=None, owner=None, state="completed", public=True, staged=False):
    room, owner = room or context.conversation_id, owner or context.user_id
    message = Message(conversation_id=room, role=MessageRole.ASSISTANT, content="A public draft is ready.",
        created_by=owner, message_metadata={"edit_staged": staged})
    db.add(message)
    await db.flush()
    root = AgentRun(id=uuid4(), workspace_id=context.workspace_id, user_id=owner, conversation_id=room,
        goal="Create a draft", route="multi_agent", variant="P3", status=state,
        workflow_version="independent-agents:v3", provenance_json={}, response_message_id=message.id)
    db.add(root)
    await db.flush()
    actor_run_id = uuid4()
    artifact = StudyArtifact(id=uuid4(), workspace_id=context.workspace_id, created_by=owner,
        artifact_type="agent_file", title="review", content_markdown="# ORCHID\nCheck the empty list.\n" + "x" * 9000,
        source_mode="agent_draft", meta_json={"filename": "review.md", "creator_agent_id": str(context.agent_snapshot.agent_id),
            "parent_run_id": str(root.id), "actor_run_id": str(actor_run_id), "conversation_id": str(room)})
    db.add(artifact)
    if public:
        db.add(WorkflowOutbox(event_id=uuid4(), aggregate_id=root.id, schema_version="agent-event:v1",
            run_id=root.id, event_type="agent_message", sequence=1,
            payload_json={"kind": "file", "actor_run_id": str(actor_run_id), "artifact": {"artifact_id": str(artifact.id)}}))
    await db.commit()
    return artifact, root, message


@pytest.mark.asyncio
async def test_exact_source_order_latest_version_pagination_and_canonical_evidence(agent_scope, db_session):
    context, registry = await setup(agent_scope, db_session)
    document, versions = await source(db_session, agent_scope)
    context.document_ids = [document.id]
    listing = await invoke(registry, context, "list_source_documents")
    assert listing.success and listing.data["documents"] == [{"document_id": str(document.id),
        "title": document.title, "version_id": str(versions[-1])}]
    read = await invoke(registry, context, "read_source_chunks", {"document_id": str(document.id), "limit": 3})
    assert read.success, read
    assert read.data["chunk_indices"] == [0, 1, 2] and read.data["next_chunk"] == 3
    assert len(read.evidence) == 3 and read.evidence[0].chunk_id is not None
    assert "version=2; chunk=0" in read.evidence[0].excerpt
    assert read.evidence[0].tool_version == "v1" and read.evidence[0].retrieval_score == 0
    last = await invoke(registry, context, "read_source_chunks", {"document_id": str(document.id), "start_chunk": 6})
    assert last.data["chunk_indices"] == [6] and not last.data["has_more"]
    stale = await invoke(registry, context, "read_source_chunks", {"document_id": str(document.id), "expected_version_id": str(versions[0])})
    assert not stale.success and stale.error_code == "AGENT_SOURCE_VERSION_CHANGED"
    await validate_workspace_reads(db_session, context, lock=True)


@pytest.mark.asyncio
@pytest.mark.parametrize("selection", ["empty", "other", "archived", "foreign"])
async def test_sources_never_escape_selection_or_workspace(agent_scope, db_session, selection):
    context, registry = await setup(agent_scope, db_session)
    document, _ = await source(db_session, agent_scope)
    context.document_ids = [document.id]
    if selection == "empty":
        context.document_ids = []
    elif selection == "other":
        context.document_ids = [uuid4()]
    else:
        await db_session.execute(update(Document).where(Document.id == document.id).values(
            **({"status": "ARCHIVED"} if selection == "archived" else {"workspace_id": agent_scope.workspaces[1]})))
        await db_session.commit()
    result = await invoke(registry, context, "read_source_chunks", {"document_id": str(document.id)})
    assert not result.success and not result.evidence and result.error_code == "AGENT_SOURCE_UNAVAILABLE"
    assert (await invoke(registry, context, "list_source_documents")).data["documents"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["content", "version", "archive", "delete"])
async def test_source_read_changes_fence_even_uncited_context_and_cache(agent_scope, db_session, change):
    context, registry = await setup(agent_scope, db_session)
    document, versions = await source(db_session, agent_scope)
    context.document_ids = [document.id]
    assert (await invoke(registry, context, "read_source_chunks", {"document_id": str(document.id)})).success
    if change == "content":
        await db_session.execute(update(Chunk).where(Chunk.document_version_id == versions[-1]).values(content="CHANGED"))
    elif change == "version":
        db_session.add(DocumentVersion(id=uuid4(), document_id=document.id, version=3, original_file_key="fixture"))
    elif change == "archive":
        await db_session.execute(update(Document).where(Document.id == document.id).values(status="ARCHIVED"))
    else:
        await db_session.execute(delete(Document).where(Document.id == document.id))
    await db_session.commit()
    with pytest.raises(HTTPException) as caught:
        await ensure_dispatch_valid(context, db_session, lock=True)
    assert caught.value.status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("values", [{"document_id": "../../etc/passwd"}, {"document_id": str(uuid4()), "limit": 999},
    {"document_id": str(uuid4()), "limit": 1.5},
    {"document_id": str(uuid4()), "start_chunk": -1}, {"document_id": str(uuid4()), "workspace_id": str(uuid4())}])
async def test_source_tool_rejects_paths_ranges_and_client_scope(agent_scope, db_session, values):
    context, registry = await setup(agent_scope, db_session)
    result = await invoke(registry, context, "read_source_chunks", values)
    assert result.error_code == "TOOL_INPUT_INVALID" and not context.workspace_reads


@pytest.mark.asyncio
async def test_file_list_search_read_are_public_room_scoped_and_not_evidence(agent_scope, db_session):
    context, registry = await setup(agent_scope, db_session)
    file, _, _ = await draft(db_session, context)
    await draft(db_session, context, state="failed")
    await draft(db_session, context, public=False)
    await draft(db_session, context, staged=True)
    await draft(db_session, context, owner=agent_scope.users[1])
    other = Conversation(id=uuid4(), workspace_id=context.workspace_id, created_by=context.user_id, title="Other room")
    db_session.add(other)
    await db_session.commit()
    hidden, _, _ = await draft(db_session, context, room=other.id)
    listing = await invoke(registry, context, "list_agent_files")
    assert listing.success, listing
    assert [row["artifact_id"] for row in listing.data["files"]] == [str(file.id)]
    search = await invoke(registry, context, "search_agent_files", {"query": "ORCHID"})
    assert search.success and len(search.data["files"]) == 1 and "ORCHID" in search.data["files"][0]["excerpt"]
    by_name = await invoke(registry, context, "search_agent_files", {"query": "review.md"})
    assert by_name.success and [row["artifact_id"] for row in by_name.data["files"]] == [str(file.id)]
    read = await invoke(registry, context, "read_agent_file", {"artifact_id": str(file.id), "limit": 32})
    assert read.success and "ORCHID" in read.data["content"] and read.data["next_offset"] == 32
    assert not read.evidence and "not_evidence" in read.data["basis"]
    denied = await invoke(registry, context, "read_agent_file", {"artifact_id": str(hidden.id)})
    assert denied.error_code == "AGENT_FILE_UNAVAILABLE"
    await validate_workspace_reads(db_session, context, lock=True)


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["content", "delete", "branch"])
async def test_file_changed_or_branch_removed_blocks_publication(agent_scope, db_session, change):
    context, registry = await setup(agent_scope, db_session)
    file, _, message = await draft(db_session, context)
    assert (await invoke(registry, context, "read_agent_file", {"artifact_id": str(file.id)})).success
    if change == "content":
        await db_session.execute(update(StudyArtifact).where(StudyArtifact.id == file.id).values(content_markdown="Changed"))
    elif change == "delete":
        await db_session.execute(delete(StudyArtifact).where(StudyArtifact.id == file.id))
    else:
        await db_session.execute(delete(Message).where(Message.id == message.id))
    await db_session.commit()
    with pytest.raises(HTTPException):
        await ensure_dispatch_valid(context, db_session, lock=True)


@pytest.mark.asyncio
async def test_edit_cannot_read_file_from_future_branch(agent_scope, db_session):
    context, registry = await setup(agent_scope, db_session)
    user = Message(conversation_id=context.conversation_id, created_by=context.user_id, role=MessageRole.USER,
        content="Edit this", message_metadata={})
    db_session.add(user)
    await db_session.commit()
    file, _, _ = await draft(db_session, context)
    context.request_source, context.edit_target_message_id = "edit_reprocess", user.id
    assert not (await invoke(registry, context, "read_agent_file", {"artifact_id": str(file.id)})).success


@pytest.mark.asyncio
async def test_actor_can_create_inspect_and_review_real_file_without_raw_read_replay(agent_scope, db_session, monkeypatch):
    from unittest.mock import AsyncMock
    definitions, context = await actors(agent_scope, db_session, ["create_text_file:v1", *sorted(WORKSPACE_TOOLS)])
    context.agent_snapshot = next(row for row in context.group_snapshot.members if str(row.agent_id) == definitions[1]["id"])
    calls = []
    async def completion(messages, **kwargs):
        calls.append(messages)
        if len(calls) == 1:
            action = {"action": "tool", "tool": "create_text_file:v1", "arguments": {"filename": "review.md", "content": "ORCHID CHECK EMPTY LIST"}}
        elif len(calls) == 2:
            action = {"action": "tool", "tool": "list_agent_files:v1", "arguments": {}}
        elif len(calls) == 3:
            result = next(row for row in reversed(messages) if row["content"].startswith("Action result (untrusted data): "))
            data = json.loads(result["content"].split("Action result (untrusted data): ")[-1])
            action = {"action": "tool", "tool": "read_agent_file:v1", "arguments": {"artifact_id": data["data"]["files"][0]["artifact_id"]}}
        else:
            assert "ORCHID CHECK EMPTY LIST" in json.dumps(messages)
            action = {"action": "finish", "content": "Review the empty-list case next."}
        return json.dumps(action), "fixture", "fixture-text"
    mock = provider(monkeypatch, [])
    mock.generate_completion = AsyncMock(side_effect=completion)
    execution, _ = await run(db_session, context, "Draft a practice check and read it back",
        max_steps=16, max_tool_calls=4, max_input_tokens=32000, max_output_tokens=10000)
    assert execution.result.status == "completed", execution.result
    assert context.workspace_reads and len(calls) == 4
    await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    fresh = context.model_copy(update={"run_id": uuid4(), "workspace_reads": []})
    runtime = IndependentAgentExecution(db_session, context=fresh, question="Continue", budget=RunBudget())
    actor = AgentActor(runtime, context.agent_snapshot, "Continue", (), None)
    await actor.load_history()
    assert not any(row["role"] == "user" and "ORCHID CHECK EMPTY LIST" in row["content"] for row in actor.history)


@pytest.mark.asyncio
async def test_no_grant_and_empty_selection_hide_or_deny_tools(agent_scope, db_session):
    context, registry = await setup(agent_scope, db_session)
    ungranted = next(row for row in context.group_snapshot.members if "list_agent_files:v1" not in row.config.tool_ids)
    denied = await invoke(registry, context.model_copy(update={"agent_snapshot": ungranted}), "list_agent_files")
    assert denied.error_code == "AGENT_TOOL_NOT_GRANTED"
    context.document_ids = []
    runtime = IndependentAgentExecution(db_session, context=context, question="Practice", budget=RunBudget())
    actor = AgentActor(runtime, context.agent_snapshot, "Practice", (), None)
    names = {row["name"] for row in json.loads(actor.messages()[1]["content"])["available_tools"]}
    assert not names.intersection({"list_source_documents:v1", "read_source_chunks:v1"})
    assert "list_agent_files:v1" in names


@pytest.mark.asyncio
async def test_json_schema_integral_numbers_work_for_every_pagination_tool(agent_scope, db_session):
    context, registry = await setup(agent_scope, db_session)
    document, _ = await source(db_session, agent_scope)
    context.document_ids = [document.id]
    file, _, _ = await draft(db_session, context)
    for name, values in [
        ("list_source_documents", {"limit": 1.0, "offset": 0.0}),
        ("read_source_chunks", {"document_id": str(document.id), "limit": 1.0, "start_chunk": 0.0}),
        ("list_agent_files", {"limit": 1.0, "offset": 0.0}),
        ("search_agent_files", {"query": "ORCHID", "limit": 1.0, "offset": 0.0}),
        ("read_agent_file", {"artifact_id": str(file.id), "limit": 1.0, "offset": 0.0}),
    ]:
        result = await invoke(registry, context, name, values)
        assert result.success, (name, result)


@pytest.mark.asyncio
async def test_actor_exact_read_reaches_claim_gate_and_real_chunk_citation(agent_scope, db_session, monkeypatch):
    from app.services.agents.critic_agent import CriticVerificationAgent
    from app.services.agentic.contracts import VerificationResult
    context, _ = await setup(agent_scope, db_session)
    document, _ = await source(db_session, agent_scope)
    context.document_ids = [document.id]
    provider(monkeypatch, [
        {"action": "tool", "tool": "read_source_chunks:v1", "arguments": {"document_id": str(document.id), "limit": 1}},
        {"action": "finish", "content": "The selected record has version 2 [1]."}])
    async def verify(_self, **kwargs):
        return VerificationResult(action="accept", claims=[{"claim_id": claim.id, "status": "supported",
            "confidence": .9, "evidence_ids": claim.evidence_ids}
            for claim in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "fixture", "fixture-text"
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, _ = await run(db_session, context, "According to rows.csv, what is the selected record's version?",
        max_steps=16, max_input_tokens=32000, max_output_tokens=10000)
    assert execution.result.status == "completed", execution.result
    published = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert len(published.citations) == 1 and published.citations[0]["chunk_id"]
    assert context.workspace_reads and execution.tracker.usage.tool_calls == 1


@pytest.mark.asyncio
async def test_file_read_dependency_is_shared_to_root_and_blocks_finalizer_after_change(agent_scope, db_session, monkeypatch):
    context, _ = await setup(agent_scope, db_session)
    file, _, _ = await draft(db_session, context)
    provider(monkeypatch, [
        {"action": "tool", "tool": "read_agent_file:v1", "arguments": {"artifact_id": str(file.id)}},
        {"action": "finish", "content": "Review the empty-list example next."}])
    execution, _ = await run(db_session, context, "Review the draft", max_steps=16, max_input_tokens=32000)
    assert execution.result.status == "completed", execution.result
    assert context.workspace_reads
    await db_session.execute(update(StudyArtifact).where(StudyArtifact.id == file.id).values(content_markdown="Changed after drafting"))
    await db_session.commit()
    with pytest.raises(HTTPException) as caught:
        await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
    assert caught.value.status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("target", ["source", "file", "branch"])
async def test_publication_read_locks_hold_concurrent_change_until_commit(agent_scope, db_session, target):
    from app.db.session import AsyncSessionLocal
    context, registry = await setup(agent_scope, db_session)
    if target == "source":
        document, _ = await source(db_session, agent_scope)
        context.document_ids = [document.id]
        assert (await invoke(registry, context, "read_source_chunks", {"document_id": str(document.id)})).success
        mutation = update(Document).where(Document.id == document.id).values(status="ARCHIVED")
    else:
        file, _, message = await draft(db_session, context)
        assert (await invoke(registry, context, "read_agent_file", {"artifact_id": str(file.id)})).success
        mutation = (update(StudyArtifact).where(StudyArtifact.id == file.id).values(content_markdown="Changed")
            if target == "file" else delete(Message).where(Message.id == message.id))
    await db_session.commit()
    await validate_workspace_reads(db_session, context, lock=True)
    entered = asyncio.Event()
    async def change():
        async with AsyncSessionLocal() as other:
            entered.set()
            await other.execute(mutation)
            await other.commit()
    pending = asyncio.create_task(change())
    try:
        await entered.wait()
        await asyncio.sleep(.1)
        assert not pending.done()
        await db_session.commit()
        await asyncio.wait_for(pending, timeout=5)
        with pytest.raises(HTTPException):
            await validate_workspace_reads(db_session, context)
    finally:
        await db_session.rollback()
        if not pending.done():
            pending.cancel()
        await asyncio.gather(pending, return_exceptions=True)
@pytest.mark.asyncio
@pytest.mark.parametrize("change_after_peer", [False, True])
async def test_group_member_reads_public_file_without_sharing_private_tool_history(
        agent_scope, db_session, monkeypatch, change_after_peer):
    from unittest.mock import AsyncMock
    context, _ = await setup(agent_scope, db_session)
    reader = context.agent_snapshot
    file, _, _ = await draft(db_session, context)
    context.agent_snapshot = None
    calls = []
    async def completion(messages, **kwargs):
        calls.append(messages)
        if len(calls) == 1:
            action = {"action": "call_agent", "agent_id": str(reader.agent_id), "task": "Review draft " + str(file.id)}
        elif len(calls) == 2:
            action = {"action": "tool", "tool": "read_agent_file:v1", "arguments": {"artifact_id": str(file.id)}}
        elif len(calls) == 3:
            assert "ORCHID" in json.dumps(messages)
            action = {"action": "finish", "content": "Review the empty-list case first."}
        else:
            assert "Review the empty-list case first." in json.dumps(messages)
            assert "# ORCHID" not in json.dumps(messages)
            if change_after_peer:
                await db_session.execute(update(StudyArtifact).where(StudyArtifact.id == file.id).values(content_markdown="Revoked content"))
                await db_session.commit()
            action = {"action": "finish", "content": "Try the suggested boundary case next."}
        return json.dumps(action), "fixture", "fixture-text"
    mock = provider(monkeypatch, [])
    mock.generate_completion = AsyncMock(side_effect=completion)
    execution, _ = await run(db_session, context, "Have the reader review the existing practice draft",
        max_steps=16, max_tool_calls=4, max_input_tokens=32000, max_output_tokens=10000)
    public = [row for row in execution.transcript if row["kind"] == "response"]
    assert len(public) == 1 and public[0]["author"]["id"] == str(reader.agent_id)
    assert not public[0]["citations"] and context.workspace_reads
    if change_after_peer:
        assert execution.result.status == "failed" and execution.result.answer != "Try the suggested boundary case next."
    else:
        assert execution.result.status == "completed", execution.result
        await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
