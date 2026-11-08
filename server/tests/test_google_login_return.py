"""Browser-origin binding and failure presentation contracts; no live consent."""
import hashlib
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from starlette.requests import Request

from app.api.v1 import auth
from app.middleware.logging import RequestLoggingMiddleware


def request():
    return Request({"type": "http", "scheme": "http", "server": ("127.0.0.1", 8000),
        "path": "/api/v1/auth/google/login", "headers": [], "client": ("127.0.0.1", 1)})


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
@pytest.mark.asyncio
async def test_google_login_binds_tab_origin_in_state(monkeypatch, origin):
    monkeypatch.setattr(auth.settings, "FRONTEND_URL", "http://127.0.0.1:5173")
    monkeypatch.setattr(auth.settings, "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    stored = AsyncMock()
    monkeypatch.setattr(auth, "_store_google_auth_state", stored)
    monkeypatch.setattr(auth.GoogleOAuth, "is_configured", staticmethod(lambda: True))
    redirect = await auth.google_login(request(), browser_nonce_hash="a" * 64, frontend_origin=origin)
    assert redirect.status_code == 307
    assert stored.await_args.args[3] == origin
    monkeypatch.setattr(auth, "_consume_google_auth_state", AsyncMock(return_value={
        "frontend_origin": origin, "browser_nonce_hash": "a" * 64}))
    denied = await auth.google_callback(request(), code=None, state="owned-state", error="access_denied",
        error_description=None, db=SimpleNamespace())
    assert denied.headers["location"].startswith(origin + "/login?google_error=")
    auth._consume_google_auth_state.assert_awaited_once_with("owned-state")


@pytest.mark.parametrize("origin", ["https://evil.example", "http://localhost:5173.evil.example",
    "http://localhost:5173@evil.example", "http://localhost:5173/path", "http://localhost:5173?next=evil",
    "//localhost:5173", "javascript:alert(1)", "http://[malformed"])
@pytest.mark.asyncio
async def test_google_origin_rejects_untrusted_redirects_before_state(monkeypatch, origin):
    monkeypatch.setattr(auth.settings, "CORS_ORIGINS", "http://localhost:5173")
    stored = AsyncMock()
    monkeypatch.setattr(auth, "_store_google_auth_state", stored)
    with pytest.raises(HTTPException) as error:
        await auth.google_login(request(), browser_nonce_hash="a" * 64, frontend_origin=origin)
    assert error.value.status_code == 400
    stored.assert_not_awaited()


@pytest.mark.asyncio
async def test_google_state_stores_origin_in_redis_payload(monkeypatch):
    from app.services.infrastructure import redis_manager
    client = SimpleNamespace(setex=AsyncMock())
    monkeypatch.setattr(redis_manager, "get_redis", AsyncMock(return_value=client))
    await auth._store_google_auth_state("owned-state", "http://backend/callback", hashlib.sha256(b"nonce").hexdigest(), "http://localhost:5173")
    import json
    payload = json.loads(client.setex.await_args.args[2])
    assert payload["frontend_origin"] == "http://localhost:5173"
    assert "nonce" not in payload.values()


@pytest.mark.asyncio
async def test_request_logging_does_not_store_oauth_query_values(caplog):
    app = FastAPI()
    app.add_middleware(RequestLoggingMiddleware)

    @app.get("/callback")
    async def callback():
        return {"ok": True}

    with caplog.at_level(logging.INFO, logger="app.middleware.logging"):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client:
            response = await client.get("/callback?code=private-google-code&state=private-state&email=private%40example.com")
    assert response.status_code == 200
    messages = "\n".join(record.getMessage() for record in caplog.records if record.name == "app.middleware.logging")
    assert "[redacted]" in messages
    assert not any(value in messages for value in ["private-google-code", "private-state", "private@example.com"])
