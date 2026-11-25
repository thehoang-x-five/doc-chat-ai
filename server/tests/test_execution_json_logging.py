"""Actual production formatter and request correlation safety; no business writes."""
import asyncio
import json
import logging
import sys
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import FastAPI

from app.middleware.logging import (
    CorrelationIDFilter, JsonLogFormatter, RequestLoggingMiddleware,
    correlation_id_var, get_correlation_id, safe_request_correlation_id,
)
from app.services.conversation import turn_observability as telemetry


@pytest.mark.parametrize("message", ['quoted "message"', "first\nsecond\rthird", "path\\secret", "Tiếng Việt"])
def test_production_formatter_always_emits_one_parseable_json_line(message):
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "%s", (message,), None)
    CorrelationIDFilter().filter(record)
    encoded = JsonLogFormatter().format(record)
    assert len(encoded.splitlines()) == 1
    assert json.loads(encoded)["message"] == message


def test_production_exception_metadata_does_not_append_secret_traceback():
    try:
        raise ValueError("SECRET-token")
    except ValueError:
        record = logging.LogRecord("test", logging.ERROR, __file__, 1, "Action failed", (), sys.exc_info())
    encoded = JsonLogFormatter().format(record)
    assert json.loads(encoded)["error_type"] == "ValueError"
    assert "SECRET" not in encoded and "Traceback" not in encoded


def test_real_execution_event_stays_structured_after_production_formatting(caplog, monkeypatch):
    monkeypatch.setattr(telemetry, "execution_metrics", telemetry.ExecutionMetrics())
    caplog.set_level(logging.INFO, logger=telemetry.__name__)
    with telemetry.execution_span("group", "tool"):
        pass
    records = [record for record in caplog.records if record.name == telemetry.__name__]
    assert len(records) == 2
    for record in records:
        encoded = JsonLogFormatter().format(record)
        decoded = json.loads(encoded)
        assert decoded["ai_execution"] == json.loads(decoded["message"])
        assert decoded["ai_execution"]["schema_version"] == "turn-execution:v1"
        assert len(encoded.splitlines()) == 1


@pytest.mark.parametrize("untrusted", [None, "", 'bad"id', "abc\nforged", "A" * 100000, "private-email@example.test"])
def test_untrusted_header_never_becomes_log_or_response_correlation(untrusted):
    actual = safe_request_correlation_id(untrusted)
    UUID(actual)
    assert actual != untrusted


@pytest.mark.asyncio
async def test_parallel_http_requests_keep_own_safe_correlation_and_restore_parent(caplog):
    app = FastAPI()
    app.add_middleware(RequestLoggingMiddleware)
    caplog.set_level(logging.INFO, logger="app.middleware.logging")

    @app.get("/probe")
    async def probe():
        before = get_correlation_id()
        await asyncio.sleep(.01)
        assert get_correlation_id() == before
        return {"correlation": before}

    ids = [str(uuid4()) for _ in range(5)]
    parent = correlation_id_var.set("parent-context")
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            responses = await asyncio.gather(*(client.get("/probe?query=SECRET-query",
                headers={"X-Correlation-ID": value}) for value in [*ids, 'SECRET"header']))
        assert get_correlation_id() == "parent-context"
    finally:
        correlation_id_var.reset(parent)
    assert [response.headers["x-correlation-id"] for response in responses[:5]] == ids
    for response in responses:
        assert response.json()["correlation"] == response.headers["x-correlation-id"]
        UUID(response.headers["x-correlation-id"])
    assert "SECRET" not in caplog.text
