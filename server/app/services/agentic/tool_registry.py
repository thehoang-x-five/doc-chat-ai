"""Typed Tool Registry. Agents receive scope through ExecutionContext only."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal

from jsonschema.validators import validator_for

from app.services.agentic.contracts import ExecutionContext, ToolResult
from app.services.agentic.budget import BudgetExceeded


ToolHandler = Callable[[ExecutionContext, dict[str, Any]], Awaitable[ToolResult]]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    version: str
    risk: Literal["read_only", "write", "destructive", "expensive", "external"]
    timeout_seconds: float
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    handler: ToolHandler

    @property
    def versioned_name(self) -> str:
        return f"{self.name}:{self.version}"


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}
        self._results_by_key: dict[str, ToolResult] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._validators: dict[str, tuple[Any, Any]] = {}

    def register(self, definition: ToolDefinition) -> None:
        if definition.versioned_name in self._tools:
            raise ValueError(f"Tool already registered: {definition.versioned_name}")
        if not math.isfinite(definition.timeout_seconds) or definition.timeout_seconds <= 0:
            raise ValueError("Tool timeout must be finite and positive")
        validators = []
        for schema in (definition.input_schema, definition.output_schema):
            validator = validator_for(schema)
            validator.check_schema(schema)
            validators.append(validator(schema))
        self._tools[definition.versioned_name] = definition
        self._validators[definition.versioned_name] = tuple(validators)

    def definition(self, versioned_name: str) -> ToolDefinition:
        try:
            return self._tools[versioned_name]
        except KeyError as exc:
            raise KeyError(f"Unknown tool: {versioned_name}") from exc

    def has_tool(self, versioned_name: str) -> bool:
        return versioned_name in self._tools

    @staticmethod
    def idempotency_key(
        context: ExecutionContext,
        step_key: str,
        definition: ToolDefinition,
        tool_input: dict[str, Any],
    ) -> str:
        normalized = json.dumps(tool_input, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        scope = json.dumps({"run": str(context.run_id), "user": str(context.user_id),
                            "workspace": str(context.workspace_id), "mode": context.chat_mode,
                            "source_constraint": context.source_constraint,
                            "image_generation_mode": context.image_generation_mode,
                            "attachment_hash": context.attachment_hash,
                            "documents": sorted(str(doc) for doc in context.document_ids) if context.document_ids is not None else None},
                           sort_keys=True, separators=(",", ":"))
        raw = f"{scope}:{step_key}:{definition.versioned_name}:{digest}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    async def execute(
        self,
        versioned_name: str,
        *,
        context: ExecutionContext,
        step_key: str,
        tool_input: dict[str, Any],
        timeout_seconds: float | None = None,
    ) -> tuple[ToolResult, str]:
        from app.services.conversation.turn_observability import execution_span, classify_tool_error
        surface = "group" if context.group_snapshot else "agent" if context.agent_snapshot else context.surface
        with execution_span(surface, "tool", trace_id=str(context.parent_run_id or context.run_id)) as span:
            result, key = await self._execute(versioned_name, context=context, step_key=step_key,
                tool_input=tool_input, timeout_seconds=timeout_seconds)
            if not result.success:
                span.reject(classify_tool_error(result.error_code))
            return result, key

    async def _execute(
        self,
        versioned_name: str,
        *,
        context: ExecutionContext,
        step_key: str,
        tool_input: dict[str, Any],
        timeout_seconds: float | None = None,
    ) -> tuple[ToolResult, str]:
        definition = self.definition(versioned_name)
        from app.services.agentic.dispatch import ensure_dispatch_valid
        await ensure_dispatch_valid(context)
        started = time.perf_counter()
        input_validator, output_validator = self._validators[versioned_name]
        try:
            key = self.idempotency_key(context, step_key, definition, tool_input)
            valid_input = input_validator.is_valid(tool_input)
        except (TypeError, ValueError):
            key = self.idempotency_key(context, step_key, definition, {})
            valid_input = False
        if not valid_input:
            return ToolResult(success=False, error_code="TOOL_INPUT_INVALID",
                              error_message="Tool input does not match its registered schema", retryable=False), key
        from app.services.conversation.action_policy import tool_policy_error
        policy_error = tool_policy_error(context, definition)
        if policy_error:
            return ToolResult(success=False, error_code=policy_error,
                error_message="This action is not permitted for the current delivery", retryable=False), key

        async def execute_once():
            # This is in-process duplicate protection. Durable step leases and
            # side-effect idempotency remain the responsibility of the workflow.
            async with self._locks.setdefault(key, asyncio.Lock()):
                cached = self._results_by_key.get(key)
                if cached is not None:
                    return cached.model_copy(deep=True)
                result = await definition.handler(context, tool_input)
                # Evidence-only tools have no data payload. An object schema
                # may accept that empty payload, but required fields still fail.
                payload = result.data if isinstance(result, ToolResult) else None
                if payload is None and definition.output_schema.get("type") == "object":
                    payload = {}
                if not isinstance(result, ToolResult) or (result.success and not output_validator.is_valid(payload)):
                    return ToolResult(success=False, error_code="TOOL_OUTPUT_INVALID",
                                      error_message="Tool output does not match its registered data schema", retryable=False)
                result.latency_ms = max(result.latency_ms, round((time.perf_counter() - started) * 1000))
                if result.success:
                    self._results_by_key[key] = result.model_copy(deep=True)
                return result

        try:
            result = await asyncio.wait_for(
                execute_once(),
                timeout=min(
                    definition.timeout_seconds,
                    timeout_seconds if timeout_seconds is not None else definition.timeout_seconds,
                ),
            )
            return result, key
        except asyncio.TimeoutError:
            return ToolResult(
                success=False,
                error_code="TOOL_TIMEOUT",
                error_message=f"{definition.versioned_name} exceeded its deadline",
                retryable=True,
                latency_ms=round((time.perf_counter() - started) * 1000),
            ), key
        except BudgetExceeded:
            raise
        except Exception as exc:
            return ToolResult(
                success=False,
                error_code="TOOL_FAILED",
                error_message=f"{definition.versioned_name} failed ({type(exc).__name__})",
                retryable=True,
                latency_ms=round((time.perf_counter() - started) * 1000),
            ), key
