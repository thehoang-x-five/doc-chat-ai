"""Bounded nonblocking exporter. Telemetry failure never retries an AI action."""
from __future__ import annotations

import atexit
from datetime import datetime, timezone
import math
import os
from queue import Empty, Full, Queue
import re
from threading import Event, Lock, Thread
from uuid import uuid4

_HEX = re.compile(r"[0-9a-f]{32}\Z")


def safe_event(value, *, instance_id, started_at):
    from app.services.conversation.turn_observability import ExecutionError, OPERATIONS, SURFACES, _CORRELATION
    required = {"schema_version", "event", "trace_id", "span_id", "parent_span_id", "surface",
                "operation", "status", "error_code", "duration_ms"}
    if set(value) != required or value["schema_version"] != "turn-execution:v1":
        raise ValueError("Invalid telemetry envelope")
    if not _HEX.fullmatch(value["span_id"]) or not _HEX.fullmatch(instance_id):
        raise ValueError("Invalid span identity")
    if not _CORRELATION.fullmatch(value["trace_id"]):
        raise ValueError("Invalid trace identity")
    if value["parent_span_id"] is not None and not _HEX.fullmatch(value["parent_span_id"]):
        raise ValueError("Invalid parent identity")
    if value["surface"] not in SURFACES or value["operation"] not in OPERATIONS:
        raise ValueError("Invalid telemetry labels")
    status, error = value["status"], ExecutionError(value["error_code"])
    started = value["event"] == "execution_started"
    if value["event"] not in {"execution_started", "execution_finished"}:
        raise ValueError("Invalid telemetry event")
    expected = ("running" if started else "succeeded" if error == ExecutionError.NONE else
                "cancelled" if error in {ExecutionError.CANCELLED, ExecutionError.INTERRUPTED} else "failed")
    duration = value["duration_ms"]
    if status != expected or (started and error != ExecutionError.NONE):
        raise ValueError("Invalid execution outcome")
    if type(duration) not in {int, float} or not math.isfinite(duration) or not 0 <= duration <= 86400000:
        raise ValueError("Invalid execution duration")
    if not isinstance(started_at, datetime) or started_at.tzinfo is None:
        raise ValueError("Invalid execution timestamp")
    return {key: value[key] for key in ("span_id", "trace_id", "parent_span_id", "surface", "operation",
        "status", "error_code")} | {"instance_id": instance_id, "started_at": started_at,
            "finished_at": None if started else datetime.now(timezone.utc),
            "duration_ms": None if started else float(duration)}


class PostgresWriter:
    def __init__(self):
        from sqlalchemy import create_engine
        from sqlalchemy.engine import make_url
        from sqlalchemy.pool import NullPool
        from app.core.config import settings
        self.settings = settings
        url = make_url(settings.database_url).set(drivername="postgresql+psycopg2")
        self.engine = create_engine(url, poolclass=NullPool, connect_args={"connect_timeout": 3,
            "options": "-c statement_timeout=3000 -c lock_timeout=1000"})

    def __call__(self, events, health):
        from app.services.conversation.execution_store import maintain_store, persist_batch
        with self.engine.begin() as connection:
            persist_batch(connection, events, health)
            maintain_store(connection, self.settings)

    def close(self):
        self.engine.dispose()


class ExecutionExporter:
    def __init__(self, *, writer_factory=PostgresWriter, capacity=512, interval=10):
        self.instance_id = uuid4().hex
        self.queue = Queue(maxsize=capacity)
        self.dropped = self.write_failures = 0
        self._lock, self._stop = Lock(), Event()
        self._writer_factory, self._interval = writer_factory, interval
        self._thread = Thread(target=self._run, name="ai-execution-export", daemon=True)

    def start(self):
        self._thread.start()

    def offer(self, payload, *, started_at):
        try:
            event = safe_event(payload, instance_id=self.instance_id, started_at=started_at)
            if self._stop.is_set():
                raise ValueError("Exporter closed")
            self.queue.put_nowait(event)
        except (ValueError, TypeError, Full):
            with self._lock:
                self.dropped += 1

    def health(self):
        with self._lock:
            return {"instance_id": self.instance_id, "queued": self.queue.qsize(),
                    "dropped": self.dropped, "write_failures": self.write_failures}

    def _run(self):
        writer = None
        pending, failures = [], 0
        try:
            while not self._stop.is_set() or pending or not self.queue.empty():
                if not pending:
                    try:
                        pending.append(self.queue.get(timeout=min(self._interval, 0.2)))
                    except Empty:
                        pass
                    for _ in range(63):
                        try:
                            pending.append(self.queue.get_nowait())
                        except Empty:
                            break
                try:
                    writer = writer or self._writer_factory()
                    writer(pending, self.health())
                except Exception:
                    with self._lock:
                        self.write_failures += 1
                    failures += 1
                    if failures >= 3 or self._stop.is_set():
                        with self._lock:
                            self.dropped += len(pending)
                        for _ in pending:
                            self.queue.task_done()
                        pending, failures = [], 0
                    self._stop.wait(self._interval)
                else:
                    for _ in pending:
                        self.queue.task_done()
                    pending, failures = [], 0
                    if self.queue.empty():
                        self._stop.wait(self._interval)
        finally:
            if writer is not None and hasattr(writer, "close"):
                try:
                    writer.close()
                except Exception:
                    with self._lock:
                        self.write_failures += 1

    def close(self, timeout=5):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout)
        return not self._thread.is_alive()


_exporter = None
_guard = Lock()


def _after_fork():
    global _exporter, _guard
    _exporter, _guard = None, Lock()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_after_fork)


def get_exporter():
    global _exporter
    from app.core.config import settings
    if not settings.AI_EXECUTION_STORE_ENABLED:
        return None
    with _guard:
        if _exporter is None:
            _exporter = ExecutionExporter()
            _exporter.start()
        return _exporter


def export_event(payload, *, started_at):
    exporter = get_exporter()
    if exporter:
        exporter.offer(payload, started_at=started_at)


def close_exporter():
    if _exporter:
        return _exporter.close()
    return True


atexit.register(close_exporter)
