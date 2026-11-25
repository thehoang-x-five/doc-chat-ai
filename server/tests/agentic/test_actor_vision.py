"""Real actor/storage/publication boundaries with deterministic vision providers."""
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import AgentDefinition, AgentRun, Citation, Message, MessageRole
from app.schemas.chat import ChatStreamRequest, MessageCreate
from app.services.agentic.actor_execution import IndependentAgentExecution
from app.services.agentic.adapters.actor_vision import VISION_TOOL, attachment_hash
from app.services.agentic.contracts import ExecutionContext, RunBudget, VerificationResult
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_independent_actors import actors, provider

PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aKz8AAAAASUVORK5CYII="


async def direct(scope, db, grant=True):
    item = await create(scope, body(config={"capability": "AssistantAgent", "model": "fixture-text",
        "tool_ids": [VISION_TOOL] if grant else []}))
    joined = await scope.client.post(f"/agents/conversations/{scope.conversation}/members", params=scope.query,
        json={"agent_id": item["id"]})
    assert joined.status_code == 201, joined.text
    snapshot = await AgentDefinitionRepository(db, scope.users[0], scope.workspaces[0]).dispatch_snapshot(
        scope.conversation, UUID(item["id"]), 1)
    return ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
        model_requested="fixture-text", agent_snapshot=snapshot, workflow_variant="p3")


def critic(monkeypatch):
    async def verify(_self, **kwargs):
        assert any(item.source_type == "image" for item in kwargs["evidence"])
        return VerificationResult(action="accept", claims=[{"claim_id": claim.id, "status": "supported",
            "confidence": .9, "evidence_ids": claim.evidence_ids}
            for claim in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "fixture", "fixture-text"
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)


async def execute(db, context, **budget):
    runtime = IndependentAgentExecution(db, context=context, question="Describe the attached image.",
        attached_image_data=PNG, attached_image_mime_type="image/png", budget=RunBudget(**budget))
    events = [event async for event in runtime.stream()]
    return runtime, events


@pytest.mark.parametrize("schema", [ChatStreamRequest, MessageCreate])
def test_send_edit_accept_media_but_not_malformed_images(schema):
    fields = {"content": "Describe it"} if schema is MessageCreate else {
        "question": "Describe it", "workspace_id": uuid4(), "conversation_id": uuid4()}
    fields.update(agent_id=uuid4(), agent_revision=1, has_image=True, image_data=PNG, image_mime_type="image/png")
    assert schema(**fields).has_image
    assert schema(**{**fields, "image_generation_mode": True}).image_generation_mode
    for invalid in [{"image_data": "https://private.example/a.png"},
                    {"image_mime_type": "image/jpeg"}, {"has_image": False}]:
        with pytest.raises(ValueError):
            schema(**{**fields, **invalid})


@pytest.mark.asyncio
async def test_vision_real_actor_critic_and_publication_preserve_identity_without_raw_checkpoint(agent_scope, db_session, monkeypatch):
    context = await direct(agent_scope, db_session)
    mock = provider(monkeypatch, ["A single white pixel is visible.",
        {"action": "finish", "content": "The image shows a white pixel [1]."}])
    critic(monkeypatch)
    runtime, events = await execute(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    assert mock.generate_completion.await_count == 2
    image_call = mock.generate_completion.await_args_list[0]
    assert image_call.kwargs["model"] == "fixture-text"
    assert image_call.args[0][0]["content"][0]["image_url"]["url"] == "data:image/png;base64," + PNG
    assert runtime.tracker.usage.tool_calls == 1 and runtime.tracker.usage.input_tokens >= 4096
    assert PNG not in json.dumps(mock.generate_completion.await_args_list[1].args[0])
    assert "white pixel" in json.dumps(mock.generate_completion.await_args_list[1].args[0])
    assert context.attachment_hash == attachment_hash(PNG)
    assert runtime.result.source_policy["sources"][0]["origin"] == "image"
    published = await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    again = await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert again.already_finalized and published.message.id == again.message.id
    assert published.citations[0]["modality"] == "image" and not published.citations[0]["chunk_id"]
    assert not await db_session.scalar(select(Citation.id).where(Citation.message_id == published.message.id))
    rows = await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == context.conversation_id))
    assert all(PNG not in json.dumps(row.state_json) for row in rows)
    assert PNG not in json.dumps([event.model_dump(mode="json") for event in events])


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["grant", "input_budget", "provider", "model", "unsafe", "empty", "stop"])
async def test_vision_failure_never_publishes_draft_or_falls_back_to_chat(agent_scope, db_session, monkeypatch, failure):
    context = await direct(agent_scope, db_session, grant=failure != "grant")
    mock = provider(monkeypatch, ["Visible pixel"])
    if failure == "provider":
        mock.generate_completion.side_effect = RuntimeError("capacity unavailable")
    elif failure == "model":
        mock.generate_completion.side_effect = [("Visible pixel", "fixture", "wrong-model")]
    elif failure == "unsafe":
        monkeypatch.setattr("app.services.quality.output_safety.sanitize_output_content", lambda s: ("redacted", ["unsafe"]))
    elif failure == "empty":
        mock.generate_completion.side_effect = [("", "fixture", "fixture-text")]
    elif failure == "stop":
        from app.services.agentic.lifecycle import stop_independent_run
        async def stopped(*args, **kwargs):
            await stop_independent_run(db_session, context.run_id, user_id=context.user_id)
            return "Visible pixel", "fixture", "fixture-text"
        mock.generate_completion.side_effect = stopped
    runtime, events = await execute(db_session, context, **({"max_input_tokens": 1000} if failure == "input_budget" else {}))
    assert runtime.result.status in {"failed", "cancelled"}, runtime.result
    if failure == "input_budget":
        assert runtime.result.error_code == "MAX_INPUT_TOKENS"
    if failure in {"grant", "input_budget"}:
        assert not mock.generate_completion.await_count
    assert not [event for event in events if event.event_type == "agent_message" and event.payload["kind"] == "response"]
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id,
        Message.role == MessageRole.ASSISTANT))


@pytest.mark.asyncio
@pytest.mark.parametrize("tamper", ["context_hash", "image_hash", "excerpt", "stored_observation", "grant"])
async def test_finalizer_rechecks_attachment_and_grant(agent_scope, db_session, monkeypatch, tamper):
    context = await direct(agent_scope, db_session)
    provider(monkeypatch, ["A white pixel.", {"action": "finish", "content": "The image contains a white pixel [1]."}])
    critic(monkeypatch)
    runtime, _ = await execute(db_session, context)
    assert runtime.result.status == "completed", runtime.result.model_dump()
    evidence = runtime.result.evidence[0]
    if tamper == "context_hash":
        context.attachment_hash = "0" * 64
    elif tamper == "image_hash":
        evidence.provenance[0]["image_hash"] = "0" * 64
    elif tamper == "excerpt":
        evidence.excerpt = "Injected observation"
    elif tamper == "stored_observation":
        evidence.excerpt = "Injected observation"
        evidence.content_hash = attachment_hash(f"{context.attachment_hash}:{evidence.excerpt}")
    else:
        await db_session.execute(update(AgentDefinition).where(AgentDefinition.id == context.agent_snapshot.agent_id)
            .values(current_revision=2))
        await db_session.commit()
    with pytest.raises(Exception):
        await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
    await db_session.rollback()
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id,
        Message.role == MessageRole.ASSISTANT))


@pytest.mark.asyncio
async def test_group_ungranted_peer_gets_public_contribution_not_image_bytes(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session, [VISION_TOOL])
    context.agent_snapshot = next(a for a in context.group_snapshot.members if str(a.agent_id) == definitions[1]["id"])
    context.model_requested = "fixture-text"
    mock = provider(monkeypatch, ["A white pixel.",
        {"action": "call_agent", "agent_id": definitions[0]["id"], "task": "Suggest a short next study step."},
        {"action": "finish", "content": "Try a second example."},
        {"kind": "guidance", "content": "Choose a second practice example and compare your observations before moving on."},
        {"safe": True, "useful": True, "source_boundary_clear": True,
         "repeats_verified_content": False, "repeats_team_content": False},
        {"action": "finish", "content": "The attached image shows a white pixel [1]."}])
    critic(monkeypatch)
    runtime, _ = await execute(db_session, context, max_steps=16, max_input_tokens=32000)
    assert runtime.result.status == "completed", runtime.result.model_dump()
    assert mock.generate_completion.await_count == 6
    peer_messages = mock.generate_completion.await_args_list[2].args[0]
    peer = json.loads(peer_messages[1]["content"])
    assert peer["attached_image_available"] is False and peer["evidence"] == []
    assert VISION_TOOL not in json.dumps(peer["available_tools"]) and PNG not in json.dumps(peer_messages)
    assert runtime.tracker.usage.tool_calls == 2  # image observation plus addressed peer
    await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)


@pytest.mark.asyncio
async def test_chat_pipeline_routes_image_to_actual_agent_not_standard_vision(agent_scope, db_session, monkeypatch):
    context = await direct(agent_scope, db_session)
    provider(monkeypatch, ["A white pixel.", {"action": "finish", "content": "The image shows a white pixel [1]."}])
    critic(monkeypatch)
    monkeypatch.setattr("app.services.quality.guardrails_service.GuardrailsService.check_input",
        AsyncMock(return_value=SimpleNamespace(passed=True)))
    events = [event async for event in ChatPipeline(db_session).stream_response(query="Describe the attached image.",
        conversation_id=context.conversation_id, workspace_id=context.workspace_id, request_user_id=context.user_id,
        agent_id=context.agent_snapshot.agent_id, agent_revision=1, has_image=True, image_data=PNG,
        image_mime_type="image/png", model="composer-model-must-not-win")]
    assert not [event.data for event in events if event.type == StreamEventType.ERROR]
    metadata = next(event.data for event in events if event.type == StreamEventType.METADATA)
    assert metadata["responding_agent"]["id"] == str(context.agent_snapshot.agent_id)
    assert metadata["agent_status"] == "completed" and metadata["model"] == "fixture-text"


@pytest.mark.asyncio
async def test_repeat_image_tool_reuses_observation_not_another_provider_call(agent_scope, db_session, monkeypatch):
    context = await direct(agent_scope, db_session)
    mock = provider(monkeypatch, ["A white pixel.", {"action": "tool", "tool": VISION_TOOL},
        {"action": "finish", "content": "The image shows a white pixel [1]."}])
    critic(monkeypatch)
    runtime, _ = await execute(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    assert mock.generate_completion.await_count == 3
    assert runtime.tracker.usage.tool_calls == 2 and len(runtime.evidence) == 1
    assert all(PNG not in json.dumps(call.args[0]) for call in mock.generate_completion.await_args_list[1:])


@pytest.mark.asyncio
async def test_vision_observed_provider_overspend_cannot_publish(agent_scope, db_session, monkeypatch):
    from app.services.infrastructure.ai_providers.manager import current_generation_usage
    context = await direct(agent_scope, db_session)
    mock = provider(monkeypatch, [])
    async def overspent(*args, **kwargs):
        current_generation_usage.get().update(source="provider", input_tokens=33000, output_tokens=10)
        return "A white pixel.", "fixture", "fixture-text"
    mock.generate_completion.side_effect = overspent
    runtime, events = await execute(db_session, context, max_input_tokens=32000)
    assert runtime.result.status == "failed" and runtime.result.error_code == "MAX_INPUT_TOKENS"
    assert runtime.tracker.usage.input_tokens == 33000 and mock.generate_completion.await_count == 1
    assert not [event for event in events if event.event_type == "agent_message"]


@pytest.mark.asyncio
@pytest.mark.parametrize("grant,incomplete,code", [(False, False, "AGENT_IMAGE_NOT_GRANTED"),
    (True, True, "AGENT_IMAGE_INPUT_INVALID")])
async def test_pipeline_media_rejection_precedes_user_persistence_and_provider(
        agent_scope, db_session, monkeypatch, grant, incomplete, code):
    context = await direct(agent_scope, db_session, grant=grant)
    mock = provider(monkeypatch, [])
    events = [event async for event in ChatPipeline(db_session).stream_response(query="Describe the image.",
        conversation_id=context.conversation_id, workspace_id=context.workspace_id, request_user_id=context.user_id,
        agent_id=context.agent_snapshot.agent_id, agent_revision=1, has_image=not incomplete,
        image_data=PNG, image_mime_type="image/png")]
    assert any(event.data.get("code") == code for event in events if event.type == StreamEventType.ERROR)
    assert not mock.generate_completion.await_count
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))


@pytest.mark.asyncio
async def test_vision_edit_finalization_stays_staged_and_rollback_preserves_old_branch(agent_scope, db_session, monkeypatch):
    context = await direct(agent_scope, db_session)
    original = Message(conversation_id=context.conversation_id, created_by=context.user_id, role=MessageRole.USER,
        content="Original request", attached_image="data:image/png;base64," + PNG)
    old_answer = Message(conversation_id=context.conversation_id, created_by=context.user_id, role=MessageRole.ASSISTANT,
        content="Original answer")
    db_session.add_all([original, old_answer])
    await db_session.commit()
    original_id, old_id = original.id, old_answer.id
    context.request_source, context.edit_target_message_id = "edit_reprocess", original_id
    provider(monkeypatch, ["A white pixel.", {"action": "finish", "content": "The image shows a white pixel [1]."}])
    critic(monkeypatch)
    runtime, _ = await execute(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    staged = await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None, commit=False)
    assert staged.message.message_metadata["edit_staged"] is True
    staged_id = staged.message.id
    await db_session.rollback()
    assert await db_session.get(Message, staged_id) is None
    assert (await db_session.get(Message, original_id)).content == "Original request"
    assert (await db_session.get(Message, old_id)).content == "Original answer"


@pytest.mark.asyncio
@pytest.mark.parametrize("succeeds", [True, False])
async def test_real_edit_endpoint_commits_image_and_branch_together_or_preserves_both(
        agent_scope, db_session, monkeypatch, succeeds):
    from app.api.v1 import chat as api
    from app.queue.tasks import memori_tasks
    context = await direct(agent_scope, db_session)
    original = Message(conversation_id=context.conversation_id, created_by=context.user_id, role=MessageRole.USER,
        content="Original request", attached_image="original-stored-image")
    db_session.add(original)
    await db_session.commit()
    original_id = original.id
    old = Message(conversation_id=context.conversation_id, created_by=context.user_id, role=MessageRole.ASSISTANT,
        content="Original answer")
    db_session.add(old)
    await db_session.commit()
    old_id = old.id
    mock = provider(monkeypatch, ["A white pixel.", {"action": "finish", "content": "The image shows a white pixel [1]."}])
    if not succeeds:
        mock.generate_completion.side_effect = RuntimeError("fixture provider unavailable")
    critic(monkeypatch)
    monkeypatch.setattr("app.services.quality.guardrails_service.GuardrailsService.check_input",
        AsyncMock(return_value=SimpleNamespace(passed=True)))
    monkeypatch.setattr(api, "_check_rate_limit", AsyncMock(return_value=(True, "")))
    monkeypatch.setattr(api, "_release_stream", AsyncMock())
    monkeypatch.setattr(api, "_get_cloudcode_account_scope", AsyncMock(return_value=[]))
    monkeypatch.setattr(memori_tasks.create_rolling_summary_task, "delay", lambda *args, **kwargs: None)
    monkeypatch.setattr(memori_tasks.auto_title_conversation_task, "delay", lambda *args, **kwargs: None)
    agent_scope.client._transport.app.include_router(api.router)
    await db_session.rollback()
    response = await agent_scope.client.put(f"/chat/conversations/{context.conversation_id}/messages/{original_id}/edit",
        json={"content": "Describe the image.", "has_image": True, "image_data": PNG, "image_mime_type": "image/png",
            "agent_id": str(context.agent_snapshot.agent_id), "agent_revision": 1})
    assert response.status_code == 200, response.text
    db_session.expire_all()
    target = await db_session.get(Message, original_id)
    if succeeds:
        assert "event: saved" in response.text and "event: done" in response.text, response.text[-2000:]
        assert target.content == "Describe the image." and target.attached_image == "data:image/png;base64," + PNG
        assert await db_session.get(Message, old_id) is None
        answers = list(await db_session.scalars(select(Message).where(Message.conversation_id == context.conversation_id,
            Message.role == MessageRole.ASSISTANT)))
        assert len(answers) == 1 and answers[0].message_metadata["edit_staged"] is False
    else:
        assert "event: error" in response.text
        assert target.content == "Original request" and target.attached_image == "original-stored-image"
        assert (await db_session.get(Message, old_id)).content == "Original answer"
