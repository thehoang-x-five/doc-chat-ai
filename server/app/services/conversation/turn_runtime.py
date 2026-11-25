"""Shared turn execution primitives; capabilities own their scoped domain state.

Sharing this runtime never grants tools, shares an actor's history, or publishes
an answer. Chat, research, actors and Notebook retain their publication contracts.
"""
from __future__ import annotations

import asyncio
import math
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal, TypeVar
from uuid import UUID

from app.services.infrastructure.ai_providers.manager import normalize_requested_model
from app.services.quality.output_safety import sanitize_output_content
from app.services.conversation.turn_observability import correlation_id, execution_span

RUNTIME_VERSION = "shared-turn:v1"
TurnSurface = Literal["chat", "agent", "group", "notebook", "study"]
TurnCapability = Literal["standard", "research", "independent", "notebook"]
T = TypeVar("T")


def matches_requested_model(requested: str | None, actual: str, provider: str) -> bool:
    """Accept documented display/upstream aliases, never a different model tier."""
    selected = normalize_requested_model(requested)
    if selected is None or selected == actual:
        return True
    if getattr(provider, "value", provider) == "cloudcode":
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import cloudcode_upstream_id
        return cloudcode_upstream_id(selected) == cloudcode_upstream_id(actual)
    return False


async def bounded_turn_stream(
    stream: Any, *, first_token_seconds: float, idle_seconds: float,
    check: Callable[[], Awaitable[None]] | None = None,
    total_seconds: float | None = None,
) -> AsyncIterator[Any]:
    """Close every iterator on completion, cancellation, timeout or scope loss."""
    for deadline in (first_token_seconds, idle_seconds, total_seconds):
        if deadline is not None and (not math.isfinite(deadline) or deadline <= 0):
            raise ValueError("Turn deadline must be finite and positive")
    iterator = stream.__aiter__()
    expires = time.monotonic() + total_seconds if total_seconds is not None else None
    first = True
    try:
        while True:
            if check:
                await check()
            timeout = first_token_seconds if first else idle_seconds
            if expires is not None:
                remaining = expires - time.monotonic()
                if remaining <= 0:
                    raise asyncio.TimeoutError("Turn exceeded its absolute deadline")
                timeout = min(timeout, remaining)
            item_expires = time.monotonic() + timeout
            try:
                item = await asyncio.wait_for(iterator.__anext__(), timeout)
            except StopAsyncIteration:
                break
            if time.monotonic() >= item_expires:
                raise asyncio.TimeoutError("Provider returned an expired stream item")
            if check:
                await check()
            if expires is not None and time.monotonic() >= expires:
                raise asyncio.TimeoutError("Turn exceeded its absolute deadline")
            first = False
            yield item
    finally:
        close = getattr(iterator, "aclose", None)
        if callable(close):
            try:
                await asyncio.wait_for(close(), timeout=2.0)
            except Exception:
                pass


@dataclass(frozen=True)
class TurnScope:
    user_id: UUID
    workspace_id: UUID
    surface: TurnSurface = "chat"
    conversation_id: UUID | None = None
    actor_id: UUID | None = None
    resource_key: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.user_id, UUID) or not isinstance(self.workspace_id, UUID):
            raise ValueError("A turn requires an authenticated user and workspace")
        if self.surface not in {"chat", "agent", "group", "notebook", "study"}:
            raise ValueError("Unknown turn surface")
        if self.actor_id is not None and self.surface not in {"agent", "group"}:
            raise ValueError("Actor identity is only valid in an Agent delivery")
        if self.surface == "notebook" and not self.resource_key:
            raise ValueError("Notebook turns require a page key")


def select_turn_capability(
    *, agent_selected: bool = False, group_selected: bool = False,
    source_only: bool = False, research_requested: bool = False,
    study_requested: bool = False, image_generation: bool = False,
) -> TurnCapability:
    """Choose a capability, not a product mode or a fixed multi-Agent role chain."""
    if agent_selected or group_selected:
        return "independent"
    if source_only or (research_requested and not study_requested and not image_generation):
        return "research"
    return "standard"


class TurnRuntime:
    """Per-delivery provider execution with explicit identity and scope fences."""

    def __init__(
        self, scope: TurnScope, *, manager: Any = None,
        validate: Callable[[], Awaitable[None]] | None = None,
        cancelled: Callable[[], bool] | None = None,
        trace_id: str | None = None,
    ) -> None:
        self.scope = scope
        self._manager = manager
        self._validate = validate
        self._cancelled = cancelled
        self.trace_id = correlation_id(trace_id)

    async def check(self) -> None:
        if self._cancelled and self._cancelled():
            raise asyncio.CancelledError()
        if self._validate:
            await self._validate()
        if self._cancelled and self._cancelled():
            raise asyncio.CancelledError()

    async def execute(self, capability: AsyncIterator[T]) -> AsyncIterator[T]:
        """Host a domain capability without taking ownership of its private state."""
        try:
            await self.check()
            async for event in capability:
                await self.check()
                yield event
        finally:
            close = getattr(capability, "aclose", None)
            if callable(close):
                await close()

    @staticmethod
    def _deadline(value: float) -> float:
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Turn deadline must be finite and positive")
        return value

    def manager(self):
        if self._manager is not None:
            return self._manager
        from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager
        return get_ai_provider_manager()

    async def invoke(self, operation: Callable[[], Awaitable[T]], *, timeout_seconds: float) -> T:
        """Adapt non-chat providers without duplicating admission/deadline policy."""
        with execution_span(self.scope.surface, "adapter", trace_id=self.trace_id):
            return await self._invoke(operation, timeout_seconds=timeout_seconds)

    async def _invoke(self, operation: Callable[[], Awaitable[T]], *, timeout_seconds: float) -> T:
        timeout = self._deadline(timeout_seconds)
        await self.check()
        expires = time.monotonic() + timeout
        result = await asyncio.wait_for(operation(), timeout=timeout)
        if time.monotonic() >= expires:
            raise asyncio.TimeoutError("Provider returned an expired completion")
        await self.check()
        if time.monotonic() >= expires:
            raise asyncio.TimeoutError("Completion exceeded its deadline before release")
        return result

    async def completion(
        self, messages: list[dict[str, Any]], *, model: str | None = None,
        temperature: float = 0.2, max_tokens: int = 4096,
        timeout_seconds: float = 90.0, strict_model: bool = True,
    ) -> tuple[str, str, str]:
        with execution_span(self.scope.surface, "completion", trace_id=self.trace_id):
            timeout = self._deadline(timeout_seconds)
            if max_tokens < 1:
                raise ValueError("A completion requires a positive output budget")
            requested = normalize_requested_model(model)
            result = await self._invoke(lambda: self.manager().generate_completion(
                messages, model=requested, user_id=str(self.scope.user_id),
                temperature=temperature, max_tokens=max_tokens,
            ), timeout_seconds=timeout)
            content, provider, actual_model = result
            if strict_model and not matches_requested_model(requested, actual_model, provider):
                raise ValueError("TURN_MODEL_MISMATCH")
            return content, provider, actual_model

    async def completion_stream(
        self, messages: list[dict[str, Any]], *, model: str | None = None,
        temperature: float = 0.2, max_tokens: int = 4096,
        first_token_seconds: float = 90.0, idle_seconds: float = 30.0,
        total_seconds: float | None = None,
    ) -> AsyncIterator[Any]:
        async def provider_stream():
            stream = self.manager().stream_chat_completion(
                messages=messages, model=normalize_requested_model(model),
                user_id=str(self.scope.user_id), temperature=temperature, max_tokens=max_tokens,
            )
            try:
                async for item in stream:
                    yield item
            finally:
                close = getattr(stream, "aclose", None)
                if callable(close):
                    await close()

        stream = self.bounded_stream(
            provider_stream(), first_token_seconds=first_token_seconds, idle_seconds=idle_seconds,
            total_seconds=total_seconds,
        )
        try:
            async for item in stream:
                yield item
        finally:
            await stream.aclose()

    async def bounded_stream(
        self, stream: Any, *, first_token_seconds: float, idle_seconds: float,
        total_seconds: float | None = None,
    ) -> AsyncIterator[Any]:
        with execution_span(self.scope.surface, "stream", trace_id=self.trace_id, bind=False):
            iterator = bounded_turn_stream(
                stream, first_token_seconds=first_token_seconds,
                idle_seconds=idle_seconds, total_seconds=total_seconds, check=self.check,
            )
            try:
                async for item in iterator:
                    yield item
            finally:
                await iterator.aclose()

    @staticmethod
    def safe_output(content: str) -> tuple[str, list[dict[str, Any]]]:
        return sanitize_output_content(content)
