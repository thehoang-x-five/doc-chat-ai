"""Identity boundaries using owned database fixtures and isolated Redis keys."""

import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI, HTTPException
from jose import jwt
from pydantic import ValidationError
from starlette.requests import Request

from app.api.deps import get_current_user, get_redis
from app.api.v1 import auth
from app.core.config import settings
from app.core.security import verify_access_token
from app.db.session import AsyncSessionLocal
from app.schemas.auth import (
    RegisterRequest, LoginRequest, OTPRequestRequest, OTPVerifyRequest, ForgotPasswordRequest,
)
from app.services.auth.auth_service import AuthService, UserExistsError, InvalidTokenError


def test_session_audit_ip_does_not_trust_raw_forwarded_header():
    request = Request({"type": "http", "path": "/auth/login", "client": ("192.0.2.100", 1234),
                       "headers": [(b"x-forwarded-for", b"203.0.113.9")]})
    assert auth.get_client_ip(request) == "192.0.2.100"


@pytest.mark.asyncio
async def test_unknown_identity_still_verifies_password(monkeypatch):
    import app.services.auth.auth_service as module
    from unittest.mock import Mock

    result = SimpleNamespace(scalar_one_or_none=lambda: None)
    session = SimpleNamespace(execute=AsyncMock(return_value=result))
    verify = Mock(return_value=False)
    monkeypatch.setattr(module, "verify_password", verify)
    with pytest.raises(module.InvalidCredentialsError):
        await AuthService(session).login("missing@example.com", "owned-test-invalid")
    verify.assert_called_once_with("owned-test-invalid", module._DUMMY_PASSWORD_HASH)


@pytest.mark.parametrize("schema,fields", [
    (RegisterRequest, {"password": "fixture-password"}),
    (LoginRequest, {"password": "fixture-password"}),
    (OTPRequestRequest, {"intent_id": "email_verify"}),
    (OTPVerifyRequest, {"intent_id": "email_verify", "otp": "123456"}),
    (ForgotPasswordRequest, {"otp": "123456", "new_password": "fixture-password"}),
])
def test_auth_schemas_share_canonical_email(schema, fields):
    assert schema(email="  Canonical.User@Example.COM  ", **fields).email == "canonical.user@example.com"


@pytest.mark.parametrize("value", ["", "12", "abcdef", "1234567", "１２３４５６"])
def test_otp_schema_only_accepts_six_ascii_digits(value):
    with pytest.raises(ValidationError):
        OTPVerifyRequest(email="fixture@example.com", intent_id="email_verify", otp=value)


@pytest.mark.parametrize("claim,wrong", [("sub", []), ("role", {}), ("sid", []), ("role", None)])
def test_malformed_signed_claims_are_invalid_not_server_errors(claim, wrong):
    claims = {"sub": str(uuid4()), "role": "USER", "sid": str(uuid4()), "type": "access",
              "exp": datetime.now(timezone.utc) + timedelta(minutes=1)}
    claims[claim] = wrong
    token = jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    assert verify_access_token(token) is None


@pytest.mark.asyncio
async def test_auth_limit_atomic_parallel_and_header_spoof_rejected(redis_client):
    from app.middleware.error_handler import setup_error_handlers

    app = FastAPI()
    app.include_router(auth.router)
    setup_error_handlers(app)
    app.dependency_overrides[get_redis] = lambda: redis_client
    address = "owned-rate-test-" + str(uuid4())
    path = "/auth/otp/request"
    key = "auth-rate:" + hashlib.sha256(f"otp/request:{address}".encode()).hexdigest()
    try:
        # No SMTP: over-limit requests are preceded by malformed bodies (422).
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app, client=(address, 1234)), base_url="http://test") as client:
            responses = await asyncio.gather(*(client.post(path, json={}, headers={"X-Forwarded-For": f"192.0.2.{i}"}) for i in range(12)))
        statuses = [r.status_code for r in responses]
        assert statuses.count(422) == 3 and statuses.count(429) == 9
        assert all(int(r.headers["Retry-After"]) > 0 for r in responses if r.status_code == 429)
        assert 0 < await redis_client.ttl(key) <= 60
        # Own isolated key only: verify a real expired window permits retry.
        await redis_client.expire(key, 1)
        await asyncio.sleep(1.1)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app, client=(address, 1234)), base_url="http://test") as client:
            assert (await client.post(path, json={})).status_code == 422
    finally:
        await redis_client.delete(key)


@pytest.mark.asyncio
async def test_auth_limit_fails_closed_before_login_or_mail():
    from redis.exceptions import RedisError

    request = Request({"type": "http", "path": "/auth/login", "headers": [], "client": ("test", 1)})
    for redis in (None, SimpleNamespace(eval=AsyncMock(side_effect=RedisError("fixture unavailable")))):
        with pytest.raises(HTTPException) as error:
            await auth._check_auth_rate_limit(request, redis)
        assert error.value.status_code == 503


@pytest_asyncio.fixture
async def owned_identity(db_session, redis_client):
    service = AuthService(db_session, redis_client)
    email = f"identity-{uuid4()}@example.com"
    password = "Fixture!Only654321"
    user = await service.register(email, password)
    try:
        yield service, user, email, password
    finally:
        # DB session fixture rolls back the uncommitted owned identity.
        await redis_client.delete(*[
            key for intent in ("password_reset", "password_change", "email_verify")
            for key in (service._otp_key(email, intent), service._otp_verified_key(email, intent),
                        service._otp_attempts_key(email, intent), service._otp_cooldown_key(email, intent))
        ], service._otp_email_cooldown_key(email))


@pytest.mark.asyncio
async def test_case_variant_registration_is_same_identity(owned_identity):
    service, user, email, password = owned_identity
    found, _ = await service.login("  " + email.upper() + "  ", password)
    assert found.id == user.id
    with pytest.raises(UserExistsError):
        await service.register(email.upper(), password)
    assert (await service.get_user_by_email(email.upper())).id == user.id


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["password_reset", "password_change"])
async def test_password_flow_revokes_old_session_and_allows_new_login(owned_identity, mode):
    service, user, email, password = owned_identity
    _, pair = await service.login(email, password)
    request = Request({"type": "http", "headers": []})
    from fastapi.security import HTTPAuthorizationCredentials
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=pair.access_token)
    assert (await get_current_user(request, credentials, service.session)).id == user.id
    code = (await service.request_otp(email, mode, send_email=False))["otp"]
    assert (await service.verify_otp_details(email, mode, code))["valid"]
    new_password = "Changed!FixtureOnly654321"
    if mode == "password_reset":
        assert await service.forgot_password(email.upper(), code, new_password)
    else:
        assert await service.change_password(user.id, code, password, new_password)
    with pytest.raises(HTTPException) as revoked:
        await get_current_user(request, credentials, service.session)
    assert revoked.value.status_code == 401
    with pytest.raises(InvalidTokenError):
        await service.refresh(pair.refresh_token)
    found, _ = await service.login(email, new_password)
    assert found.id == user.id
    assert not await service._consume_verified_otp_or_verify(email, mode, code)


@pytest.mark.asyncio
async def test_refresh_race_three_rounds_one_winner_each(db_session):
    """Committed owned user required for independent transaction visibility."""
    from sqlalchemy import delete
    from app.db.models import User, RefreshToken

    email = f"rotation-{uuid4()}@example.com"
    service = AuthService(db_session)
    user = await service.register(email, "Fixture!Only654321")
    user_id = user.id
    await db_session.commit()
    try:
        for _ in range(3):
            _, pair = await service.login(email, "Fixture!Only654321")
            await db_session.commit()

            async def rotate():
                async with AsyncSessionLocal() as db:
                    try:
                        await AuthService(db).refresh(pair.refresh_token)
                        await db.commit()
                        return True
                    except InvalidTokenError:
                        await db.rollback()
                        return False

            outcomes = await asyncio.gather(rotate(), rotate())
            assert sum(outcomes) == 1
    finally:
        await db_session.rollback()
        await db_session.execute(delete(RefreshToken).where(RefreshToken.user_id == user_id))
        await db_session.execute(delete(User).where(User.id == user_id))
        await db_session.commit()
