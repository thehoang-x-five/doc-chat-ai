"""Bounded execution telemetry, not publication, billing or answer-quality proof.

Only server-generated correlation IDs and finite labels leave this boundary.
Process metrics are immediate; a separate bounded exporter persists central diagnostics.
"""
from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import time
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from threading import Lock
from uuid import uuid4

from fastapi import HTTPException

logger = logging.getLogger(__name__)
EXECUTION_SCHEMA = "turn-execution:v1"
SURFACES = frozenset({"chat", "agent", "group", "notebook", "study"})
OPERATIONS = frozenset({"completion", "stream", "adapter", "tool"})
LATENCY_BUCKETS = (0.1, 0.5, 1.0, 5.0, 15.0, 30.0, 90.0, 180.0)
_CORRELATION = re.compile(r"(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{3}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\Z")
_current_span: ContextVar[ExecutionSpan | None] = ContextVar("turn_execution_span", default=None)


class ExecutionError(str, Enum):
    NONE = "none"
    CANCELLED = "cancelled"
    INTERRUPTED = "interrupted"
    TIMEOUT = "timeout"
    ACCESS_DENIED = "access_denied"
    MODEL_MISMATCH = "model_mismatch"
    INVALID_REQUEST = "invalid_request"
    BUDGET_EXCEEDED = "budget_exceeded"
    EXECUTION_FAILED = "execution_failed"


def correlation_id(value: str | None = None) -> str:
    # Legacy Chat uses the first twelve UUID characters. Never log arbitrary IDs.
    return value if isinstance(value, str) and _CORRELATION.fullmatch(value) else uuid4().hex


def classify_error(error: BaseException) -> ExecutionError:
    if isinstance(error, asyncio.CancelledError):
        return ExecutionError.CANCELLED
    if isinstance(error, GeneratorExit):
        return ExecutionError.INTERRUPTED
    if isinstance(error, (TimeoutError, asyncio.TimeoutError)):
        return ExecutionError.TIMEOUT
    if isinstance(error, HTTPException):
        if error.status_code == 409 and error.detail == "AGENT_RUN_STOPPED":
            return ExecutionError.CANCELLED
        if error.status_code in {401, 403, 404, 409}:
            return ExecutionError.ACCESS_DENIED
    if isinstance(error, PermissionError):
        return ExecutionError.ACCESS_DENIED
    from app.services.agentic.budget import BudgetExceeded
    if isinstance(error, BudgetExceeded):
        return ExecutionError.BUDGET_EXCEEDED
    if isinstance(error, ValueError):
        if (len(error.args) == 1 and isinstance(error.args[0], str)
                and error.args[0] in {"TURN_MODEL_MISMATCH", "AGENT_MODEL_MISMATCH"}):
            return ExecutionError.MODEL_MISMATCH
        return ExecutionError.INVALID_REQUEST
    return ExecutionError.EXECUTION_FAILED


def classify_tool_error(code: str | None) -> ExecutionError:
    if code == "TOOL_TIMEOUT":
        return ExecutionError.TIMEOUT
    if code in {"TOOL_ACTION_NOT_ALLOWED", "AGENT_TOOL_NOT_GRANTED", "AGENT_IDENTITY_REQUIRED",
                "TOOL_SURFACE_UNAVAILABLE"}:
        return ExecutionError.ACCESS_DENIED
    if code == "TOOL_APPROVAL_REQUIRED":
        return ExecutionError.ACCESS_DENIED
    if code == "TOOL_INPUT_INVALID":
        return ExecutionError.INVALID_REQUEST
    return ExecutionError.EXECUTION_FAILED


@dataclass
class ExecutionSpan:
    trace_id: str
    span_id: str
    parent_span_id: str | None
    surface: str
    operation: str
    error: ExecutionError = ExecutionError.NONE
    started_at: datetime | None = None

    def reject(self, error: ExecutionError) -> None:
        self.error = error


class ExecutionMetrics:
    """Fixed label domains, no per-user records, content or unbounded trace list."""

    def __init__(self) -> None:
        self.instance_id = uuid4().hex
        self._lock = Lock()
        self._active = Counter()
        self._finished = Counter()
        self._buckets = Counter()
        self._seconds = Counter()

    def start(self, surface: str, operation: str) -> None:
        with self._lock:
            self._active[surface, operation] += 1

    def finish(self, span: ExecutionSpan, status: str, seconds: float) -> None:
        key = span.surface, span.operation
        with self._lock:
            self._active[key] -= 1
            self._finished[(*key, status, span.error.value)] += 1
            self._seconds[key] += seconds
            for bucket in LATENCY_BUCKETS:
                if seconds <= bucket:
                    self._buckets[(*key, bucket)] += 1
            self._buckets[(*key, math.inf)] += 1

    def prometheus(self) -> str:
        with self._lock:
            active, finished = dict(self._active), dict(self._finished)
            buckets, seconds = dict(self._buckets), dict(self._seconds)
        lines = ["# HELP thedocai_ai_executions_total Execution outcomes, not published answers or quality.",
                 "# TYPE thedocai_ai_executions_total counter"]
        for (surface, operation, status, error), count in sorted(finished.items()):
            lines.append(f'thedocai_ai_executions_total{{surface="{surface}",operation="{operation}",status="{status}",error="{error}"}} {count}')
        lines.extend(["# HELP thedocai_ai_executions_active In-flight executions in this process.",
                      "# TYPE thedocai_ai_executions_active gauge"])
        for (surface, operation), count in sorted(active.items()):
            lines.append(f'thedocai_ai_executions_active{{surface="{surface}",operation="{operation}"}} {count}')
        lines.extend(["# HELP thedocai_ai_execution_seconds Execution duration in this process.",
                      "# TYPE thedocai_ai_execution_seconds histogram"])
        for (surface, operation), total in sorted(seconds.items()):
            labels = f'surface="{surface}",operation="{operation}"'
            for bucket in (*LATENCY_BUCKETS, math.inf):
                limit = "+Inf" if math.isinf(bucket) else str(bucket)
                lines.append(f'thedocai_ai_execution_seconds_bucket{{{labels},le="{limit}"}} {buckets.get((surface, operation, bucket), 0)}')
            lines.append(f'thedocai_ai_execution_seconds_count{{{labels}}} {buckets[surface, operation, math.inf]}')
            lines.append(f'thedocai_ai_execution_seconds_sum{{{labels}}} {total:.9f}')
        return "\n".join(lines) + "\n"


execution_metrics = ExecutionMetrics()


def _log(span: ExecutionSpan, event: str, status: str, seconds: float = 0) -> None:
    # No exc_info, exception text, tool arguments, page keys, user IDs or content.
    try:
        payload = {"schema_version": EXECUTION_SCHEMA, "event": event,
            "trace_id": span.trace_id, "span_id": span.span_id, "parent_span_id": span.parent_span_id,
            "surface": span.surface, "operation": span.operation, "status": status,
            "error_code": span.error.value, "duration_ms": round(seconds * 1000, 3)}
        logger.info(json.dumps(payload, sort_keys=True), extra={"ai_execution": payload})
        if span.started_at is not None:
            from app.services.conversation.execution_exporter import export_event
            export_event(payload, started_at=span.started_at)
    except Exception:
        # A broken optional logging handler must not replay or abort an AI action.
        pass


@contextmanager
def execution_span(surface: str, operation: str, *, trace_id: str | None = None, bind: bool = True):
    if surface not in SURFACES or operation not in OPERATIONS:
        raise ValueError("Unknown execution labels")
    parent = _current_span.get()
    trace = correlation_id(trace_id) if trace_id is not None else (parent.trace_id if parent else correlation_id())
    span = ExecutionSpan(trace, uuid4().hex,
        parent.span_id if parent and parent.trace_id == trace else None, surface, operation)
    # Async generators yield into caller contexts and may close in another task.
    token = _current_span.set(span) if bind else None
    started = time.monotonic()
    span.started_at = datetime.now(timezone.utc)
    execution_metrics.start(surface, operation)
    _log(span, "execution_started", "running")
    try:
        yield span
    except BaseException as error:
        span.reject(classify_error(error))
        raise
    finally:
        elapsed = max(0.0, time.monotonic() - started)
        status = ("succeeded" if span.error == ExecutionError.NONE else
                  "cancelled" if span.error in {ExecutionError.CANCELLED, ExecutionError.INTERRUPTED} else "failed")
        execution_metrics.finish(span, status, elapsed)
        if token is not None:
            _current_span.reset(token)
        _log(span, "execution_finished", status, elapsed)
