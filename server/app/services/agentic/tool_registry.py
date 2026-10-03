"""Typed Tool Registry. Agents receive scope through ExecutionContext only."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal

from app.services.agentic.contracts import ExecutionContext, ToolResult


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

    def register(self, definition: ToolDefinition) -> None:
        if definition.versioned_name in self._tools:
            raise ValueError(f"Tool already registered: {definition.versioned_name}")
        self._tools[definition.versioned_name] = definition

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
        normalized = json.dumps(tool_input, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        raw = f"{context.run_id}:{step_key}:{definition.versioned_name}:{digest}"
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
        definition = self.definition(versioned_name)
        started = time.perf_counter()
        key = self.idempotency_key(context, step_key, definition, tool_input)
        cached = self._results_by_key.get(key)
        if cached is not None:
            return cached.model_copy(deep=True), key
        try:
            result = await asyncio.wait_for(
                definition.handler(context, tool_input),
                timeout=min(
                    definition.timeout_seconds,
                    timeout_seconds if timeout_seconds is not None else definition.timeout_seconds,
                ),
            )
            result.latency_ms = max(result.latency_ms, round((time.perf_counter() - started) * 1000))
            self._results_by_key[key] = result.model_copy(deep=True)
            return result, key
        except asyncio.TimeoutError:
            return ToolResult(
                success=False,
                error_code="TOOL_TIMEOUT",
                error_message=f"{definition.versioned_name} exceeded its deadline",
                retryable=True,
                latency_ms=round((time.perf_counter() - started) * 1000),
            ), key
        except Exception as exc:
            return ToolResult(
                success=False,
                error_code="TOOL_FAILED",
                error_message=str(exc)[:500],
                retryable=True,
                latency_ms=round((time.perf_counter() - started) * 1000),
            ), key
