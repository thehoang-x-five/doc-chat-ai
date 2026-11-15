"""Shared execution policy, not live-model quality or durable-resume acceptance."""
import asyncio
from dataclasses import FrozenInstanceError
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services.conversation.turn_runtime import (
    TurnRuntime, TurnScope, bounded_turn_stream, matches_requested_model, select_turn_capability,
)


def scope(surface="chat", **kwargs):
    return TurnScope(user_id=uuid4(), workspace_id=uuid4(), surface=surface,
                     **({"resource_key": "draft-test"} if surface == "notebook" else {}), **kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize("surface", ["chat", "agent", "group", "notebook"])
async def test_all_surfaces_use_same_provider_policy_with_separate_scopes(surface):
    identity = scope(surface)
    check = AsyncMock()
    manager = SimpleNamespace(generate_completion=AsyncMock(return_value=("answer", "fixture", "chosen")))
    runtime = TurnRuntime(identity, manager=manager, validate=check)
    messages = [{"role": "user", "content": "question"}]
    assert await runtime.completion(messages, model="chosen") == ("answer", "fixture", "chosen")
    assert check.await_count == 2
    assert manager.generate_completion.await_args.args[0] is messages
    assert manager.generate_completion.await_args.kwargs["user_id"] == str(identity.user_id)
    assert manager.generate_completion.await_args.kwargs["model"] == "chosen"
    with pytest.raises(FrozenInstanceError):
        identity.workspace_id = uuid4()


@pytest.mark.asyncio
async def test_auto_normalizes_but_manual_model_cannot_silently_fallback():
    manager = SimpleNamespace(generate_completion=AsyncMock(return_value=("answer", "fixture", "other")))
    runtime = TurnRuntime(scope(), manager=manager)
    await runtime.completion([], model=" Auto ")
    assert manager.generate_completion.await_args.kwargs["model"] is None
    with pytest.raises(ValueError, match="TURN_MODEL_MISMATCH"):
        await runtime.completion([], model="chosen")
    assert manager.generate_completion.await_count == 2


@pytest.mark.asyncio
async def test_revocation_after_provider_prevents_return():
    check = AsyncMock(side_effect=[None, PermissionError("scope revoked")])
    manager = SimpleNamespace(generate_completion=AsyncMock(return_value=("private", "fixture", "auto")))
    with pytest.raises(PermissionError):
        await TurnRuntime(scope(), manager=manager, validate=check).completion([])


@pytest.mark.asyncio
async def test_pre_cancel_does_not_call_provider_and_post_cancel_does_not_return():
    cancelled = False

    async def generate(*args, **kwargs):
        nonlocal cancelled
        cancelled = True
        return "late", "fixture", "auto"

    manager = SimpleNamespace(generate_completion=AsyncMock(side_effect=generate))
    runtime = TurnRuntime(scope(), manager=manager, cancelled=lambda: cancelled)
    with pytest.raises(asyncio.CancelledError):
        await runtime.completion([])
    with pytest.raises(asyncio.CancelledError):
        await runtime.completion([])
    assert manager.generate_completion.await_count == 1


@pytest.mark.asyncio
async def test_completion_deadline_cancels_provider_coroutine():
    closed = asyncio.Event()

    async def generate(*args, **kwargs):
        try:
            await asyncio.sleep(10)
        finally:
            closed.set()

    runtime = TurnRuntime(scope(), manager=SimpleNamespace(generate_completion=generate))
    with pytest.raises(asyncio.TimeoutError):
        await runtime.completion([], timeout_seconds=0.01)
    assert closed.is_set()


@pytest.mark.asyncio
async def test_provider_suppressing_timeout_cannot_return_late_completion():
    async def generate(*args, **kwargs):
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            return "too late", "fixture", "auto"

    runtime = TurnRuntime(scope(), manager=SimpleNamespace(generate_completion=generate))
    with pytest.raises(asyncio.TimeoutError):
        await runtime.completion([], timeout_seconds=0.01)


@pytest.mark.asyncio
async def test_provider_suppressing_timeout_cannot_emit_late_stream_item():
    async def generate():
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            yield "too late"

    with pytest.raises(asyncio.TimeoutError):
        async for _ in bounded_turn_stream(generate(), first_token_seconds=0.01, idle_seconds=0.01):
            pytest.fail("An expired stream item must not be emitted")


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["first", "idle", "total", "scope"])
async def test_stream_deadlines_and_scope_loss_close_iterator(kind):
    closed = False
    count = 0

    async def check():
        nonlocal count
        count += 1
        if kind == "scope" and count > 2:
            raise PermissionError("revoked")

    async def generate():
        nonlocal closed
        try:
            if kind == "first":
                await asyncio.sleep(1)
            yield "first"
            if kind == "idle":
                await asyncio.sleep(1)
            while True:
                await asyncio.sleep(0.01)
                yield "next"
        finally:
            closed = True

    error = PermissionError if kind == "scope" else asyncio.TimeoutError
    with pytest.raises(error):
        async for _ in bounded_turn_stream(generate(), check=check,
            first_token_seconds=0.02, idle_seconds=0.02,
            total_seconds=0.05 if kind == "total" else None):
            pass
    assert closed


@pytest.mark.asyncio
async def test_common_host_closes_capability_and_does_not_share_state():
    closed = []

    async def capability(name):
        try:
            yield {"name": name}
        finally:
            closed.append(name)

    a, b = TurnRuntime(scope()), TurnRuntime(scope("notebook"))
    stream = a.execute(capability("chat"))
    assert await anext(stream) == {"name": "chat"}
    await stream.aclose()
    assert [item async for item in b.execute(capability("notebook"))] == [{"name": "notebook"}]
    assert closed == ["chat", "notebook"]
    assert a.scope != b.scope


@pytest.mark.parametrize("arguments,expected", [
    ({}, "standard"), ({"research_requested": True}, "research"),
    ({"research_requested": True, "study_requested": True}, "standard"),
    ({"research_requested": True, "image_generation": True}, "standard"),
    ({"source_only": True, "study_requested": True}, "research"),
    ({"agent_selected": True, "research_requested": True}, "independent"),
    ({"group_selected": True, "source_only": True}, "independent"),
])
def test_routing_selects_capability_without_fixed_role_chain(arguments, expected):
    assert select_turn_capability(**arguments) == expected


def test_scope_rejects_implicit_identity_and_does_not_grant_actor_tools():
    with pytest.raises(ValueError):
        TurnScope(user_id=None, workspace_id=uuid4())
    with pytest.raises(ValueError):
        scope(actor_id=uuid4())
    with pytest.raises(ValueError):
        TurnScope(user_id=uuid4(), workspace_id=uuid4(), surface="notebook")
    assert not hasattr(scope("group", actor_id=uuid4()), "tool_ids")


def test_full_output_safety_handles_secrets_split_between_chunks():
    content = "email: example" + "@example.test token: ghp_" + "A" * 36
    safe, warnings = TurnRuntime.safe_output(content)
    assert "example@example.test" not in safe and "ghp_" + "A" * 36 not in safe
    assert warnings


@pytest.mark.parametrize("requested,actual,provider,expected", [
    ("gemini-3.1-pro", "gemini-pro-agent", "cloudcode", True),
    ("gemini-3.1-pro-high", "gemini-pro-agent", "cloudcode", True),
    ("claude-opus-4-6", "claude-opus-4-6-thinking", "cloudcode", True),
    ("gemini-3.1-pro", "gemini-pro-agent", "other-provider", False),
    ("gemini-3.1-pro-low", "gemini-pro-agent", "cloudcode", False),
    ("claude-sonnet-4-6", "claude-opus-4-6-thinking", "cloudcode", False),
    ("unknown-model", "gemini-pro-agent", "cloudcode", False),
    (None, "any-auto-result", "fixture", True),
])
def test_provider_aliases_are_canonical_not_silent_model_substitutions(requested, actual, provider, expected):
    assert matches_requested_model(requested, actual, provider) is expected


@pytest.mark.asyncio
async def test_completion_accepts_documented_cloudcode_display_alias():
    manager = SimpleNamespace(generate_completion=AsyncMock(return_value=("answer", "cloudcode", "gemini-pro-agent")))
    assert (await TurnRuntime(scope("notebook"), manager=manager).completion([], model="gemini-3.1-pro"))[2] == "gemini-pro-agent"
