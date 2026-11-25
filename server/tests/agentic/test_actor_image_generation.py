"""Explicit image actions, actual durable receipts and atomic Chat publication."""
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.db.models import Message, StudyArtifact
from app.services.agentic.actor_execution import IndependentAgentExecution
from app.services.agentic.adapters.actor_image_generation import IMAGE_TOOL
from app.services.agentic.contracts import ExecutionContext, RunBudget
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.generation.image_generation_service import ImageGenerationResult
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_actor_vision import PNG
from tests.agentic.test_independent_actors import provider


async def setup(scope, db, grant=True):
    item = await create(scope, body(config={"capability": "AssistantAgent", "model": "fixture-text",
        "tool_ids": [IMAGE_TOOL] if grant else []}))
    joined = await scope.client.post(f"/agents/conversations/{scope.conversation}/members", params=scope.query,
        json={"agent_id": item["id"]})
    assert joined.status_code == 201, joined.text
    snapshot = await AgentDefinitionRepository(db, scope.users[0], scope.workspaces[0]).dispatch_snapshot(
        scope.conversation, UUID(item["id"]), 1)
    return ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
        agent_snapshot=snapshot, model_requested="fixture-text", workflow_variant="p3", request_idempotency_key="qa-image-request-v1")


def images(monkeypatch):
    generate = AsyncMock(return_value=ImageGenerationResult(success=True, images=[PNG], prompt="Draw a square.",
        model="fixture-image", provider="fixture-image-provider"))
    monkeypatch.setattr("app.services.generation.image_generation_service.get_image_generation_service",
        lambda: SimpleNamespace(generate=generate))
    return generate


async def execute(db, context, question="Draw a green square.", **kwargs):
    runtime = IndependentAgentExecution(db, context=context, question=question,
        budget=RunBudget(max_input_tokens=32000), image_generation_mode=True, image_model="fixture-image", **kwargs)
    events = [event async for event in runtime.stream()]
    return runtime, events


@pytest.mark.asyncio
async def test_actual_image_action_preserves_actor_and_publishes_persisted_pixels(agent_scope, db_session, monkeypatch):
    context = await setup(agent_scope, db_session)
    generate = images(monkeypatch)
    text = provider(monkeypatch, [])
    runtime, events = await execute(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    assert generate.await_count == 1 and text.generate_completion.await_count == 0
    assert generate.await_args.kwargs["prompt"] == "Draw a green square."
    assert generate.await_args.kwargs["model"] == "fixture-image"
    assert runtime.tracker.usage.tool_calls == 1
    assert runtime.result.generated_images == ["data:image/png;base64," + PNG]
    assert not runtime.result.evidence and not runtime.result.image_generation["billing_reported"]
    assert PNG not in json.dumps([event.model_dump(mode="json") for event in events])
    final = await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert final.message.model == "fixture-image" and final.metadata["responding_agent"]["id"] == str(context.agent_snapshot.agent_id)
    assert json.loads(final.message.attached_image) == runtime.result.generated_images
    assert final.metadata["images"] and final.metadata["is_image_response"] and not final.citations
    again = await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert again.already_finalized and generate.await_count == 1


@pytest.mark.asyncio
async def test_same_request_nonce_replays_completed_image_without_second_charge(agent_scope, db_session, monkeypatch):
    context = await setup(agent_scope, db_session)
    generate = images(monkeypatch)
    provider(monkeypatch, [])
    first, _ = await execute(db_session, context)
    assert first.result.status == "completed", first.result
    await AgenticResultFinalizer(db_session).finalize(result=first.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    next_context = context.model_copy(update={"run_id": uuid4(), "workspace_reads": []})
    second, _ = await execute(db_session, next_context)
    assert second.result.status == "completed", second.result
    assert second.result.image_generation["cached"] is True and generate.await_count == 1
    assert second.result.image_generation["image_operations"] == 0
    await AgenticResultFinalizer(db_session).finalize(result=second.result, context=next_context,
        conversation_id=context.conversation_id, requested_model=None)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["grant", "url", "provider", "stop"])
async def test_image_failures_do_not_publish_or_automatically_retry(agent_scope, db_session, monkeypatch, failure):
    context = await setup(agent_scope, db_session, grant=failure != "grant")
    generate = images(monkeypatch)
    provider(monkeypatch, [])
    if failure == "url":
        generate.return_value.images = ["https://private.example/hidden-image.png"]
    elif failure == "provider":
        generate.side_effect = RuntimeError("provider capacity unavailable")
    elif failure == "stop":
        from app.services.agentic.lifecycle import stop_independent_run
        async def stopped(**kwargs):
            await stop_independent_run(db_session, context.run_id, user_id=context.user_id)
            return ImageGenerationResult(success=True, images=[PNG], prompt=kwargs["prompt"], model="fixture-image", provider="fixture")
        generate.side_effect = stopped
    runtime, events = await execute(db_session, context)
    assert runtime.result.status in {"failed", "cancelled"}, runtime.result
    assert generate.await_count == (0 if failure == "grant" else 1)
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))
    assert not [event for event in events if event.event_type == "agent_message"]
    if failure != "grant":
        artifact = await db_session.scalar(select(StudyArtifact).where(StudyArtifact.workspace_id == context.workspace_id))
        assert artifact.meta_json["status"] == "started" and "images" not in artifact.meta_json
        if failure != "stop":
            retry_context = context.model_copy(update={"run_id": uuid4(), "workspace_reads": []})
            retry, _ = await execute(db_session, retry_context)
            assert retry.result.status == "failed" and generate.await_count == 1


@pytest.mark.asyncio
async def test_same_nonce_different_prompt_is_conflict_not_another_generation(agent_scope, db_session, monkeypatch):
    context = await setup(agent_scope, db_session)
    generate = images(monkeypatch)
    first, _ = await execute(db_session, context)
    assert first.result.status == "completed"
    next_context = context.model_copy(update={"run_id": uuid4(), "workspace_reads": []})
    second, _ = await execute(db_session, next_context, question="Draw a different image.")
    assert second.result.status == "failed" and second.result.error_code == "AGENT_IMAGE_IDEMPOTENCY_CONFLICT"
    assert generate.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("tamper", ["pixels", "receipt", "mode", "model"])
async def test_generated_image_publication_rechecks_artifact_receipt(agent_scope, db_session, monkeypatch, tamper):
    context = await setup(agent_scope, db_session)
    images(monkeypatch)
    runtime, _ = await execute(db_session, context)
    assert runtime.result.status == "completed", runtime.result
    if tamper == "pixels":
        runtime.result.generated_images = ["data:image/png;base64,injected"]
    elif tamper == "receipt":
        context.workspace_reads.clear()
    elif tamper == "mode":
        context.image_generation_mode = False
    else:
        context.image_model_requested = "injected-model"
    with pytest.raises(Exception):
        await AgenticResultFinalizer(db_session).finalize(result=runtime.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
    await db_session.rollback()
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))


@pytest.mark.asyncio
@pytest.mark.parametrize("group,grant", [(False, True), (False, False), (True, True), (True, False)])
async def test_real_pipeline_image_action_checks_actual_recipient_not_peer_grants(
        agent_scope, db_session, monkeypatch, group, grant):
    from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType
    from tests.agentic.test_independent_actors import actors
    from app.services.agentic.definitions import AgentDefinitionRepository
    if group:
        definitions, context = await actors(agent_scope, db_session, [IMAGE_TOOL])
        # Only Beta has the grant. Default group recipient Alpha must not inherit it.
        snapshot = await AgentDefinitionRepository(db_session, context.user_id, context.workspace_id).dispatch_snapshot(
            context.conversation_id, UUID(definitions[1 if grant else 0]["id"]), 1)
    else:
        context = await setup(agent_scope, db_session, grant=grant)
        snapshot = context.agent_snapshot
    generate = images(monkeypatch)
    provider(monkeypatch, [])
    monkeypatch.setattr("app.services.quality.guardrails_service.GuardrailsService.check_input",
        AsyncMock(return_value=SimpleNamespace(passed=True)))
    events = [event async for event in ChatPipeline(db_session).stream_response(query="Draw a green square.",
        conversation_id=context.conversation_id, workspace_id=context.workspace_id, request_user_id=context.user_id,
        agent_id=snapshot.agent_id, agent_revision=1, model="fixture-image", image_generation_mode=True)]
    errors = [event.data for event in events if event.type == StreamEventType.ERROR]
    if grant:
        assert not errors, errors
        meta = next(event.data for event in events if event.type == StreamEventType.METADATA)
        assert meta["model"] == "fixture-image" and meta["responding_agent"]["id"] == str(snapshot.agent_id)
        assert meta["images"] and meta["image_generation"]["private_context_forwarded"] is False
        assert generate.await_count == 1
    else:
        assert any(error.get("code") == "AGENT_IMAGE_GENERATION_NOT_GRANTED" for error in errors), errors
        assert generate.await_count == 0
        assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))
