"""Real Redis OTP proof/race tests with owned keys, never real email delivery."""

import asyncio
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
import pytest_asyncio
import httpx
from fastapi import FastAPI

from app.services.auth.auth_service import AuthService


@pytest_asyncio.fixture
async def otp_fixture(redis_client):
    service = AuthService(None, redis_client)
    email = f"otp-atomic-{uuid4()}@example.test"
    intent = "password_reset"
    result = await service.request_otp(email, intent, send_email=False)
    try:
        yield service, email, intent, result["otp"]
    finally:
        # Explicit owned keys only, never scan or flush Redis.
        await redis_client.delete(
            service._otp_key(email, intent), service._otp_verified_key(email, intent),
            service._otp_attempts_key(email, intent), service._otp_cooldown_key(email, intent),
            service._otp_email_cooldown_key(email),
        )


@pytest.mark.asyncio
async def test_verified_marker_cannot_authorize_an_unrelated_code(otp_fixture):
    service, email, intent, code = otp_fixture
    assert (await service.verify_otp_details(email, intent, code))["valid"]
    wrong = "999999" if code != "999999" else "000000"
    assert not await service._consume_verified_otp_or_verify(email, intent, wrong)
    assert not await service._consume_verified_otp_or_verify(email, "password_change", code)
    assert not await service._consume_verified_otp_or_verify("other-" + email, intent, code)
    assert await service._consume_verified_otp_or_verify(email, intent, code)
    assert not await service._consume_verified_otp_or_verify(email, intent, code)


@pytest.mark.asyncio
async def test_parallel_verification_and_proof_consumption_are_single_use(otp_fixture):
    service, email, intent, code = otp_fixture
    results = await asyncio.gather(*(service.verify_otp_details(email, intent, code) for _ in range(8)))
    assert sum(result["valid"] for result in results) == 1
    assert await service.redis.pttl(service._otp_verified_key(email, intent)) > 0
    consumed = await asyncio.gather(*(service._consume_verified_otp_or_verify(email, intent, code) for _ in range(8)))
    assert sum(consumed) == 1


@pytest.mark.asyncio
async def test_parallel_direct_consumption_is_single_use(otp_fixture):
    service, email, intent, code = otp_fixture
    results = await asyncio.gather(*(service._consume_verified_otp_or_verify(email, intent, code) for _ in range(8)))
    assert sum(results) == 1


@pytest.mark.asyncio
async def test_wrong_attempt_budget_also_applies_to_verified_proofs(otp_fixture):
    service, email, intent, code = otp_fixture
    assert (await service.verify_otp_details(email, intent, code))["valid"]
    wrong = "999999" if code != "999999" else "000000"
    guesses = await asyncio.gather(*(service._consume_verified_otp_or_verify(email, intent, wrong) for _ in range(8)))
    assert not any(guesses)
    assert not await service._consume_verified_otp_or_verify(email, intent, code)


@pytest.mark.asyncio
async def test_expired_proof_does_not_regain_default_lifetime(otp_fixture):
    service, email, intent, code = otp_fixture
    await service.redis.pexpire(service._otp_key(email, intent), 80)
    assert (await service.verify_otp_details(email, intent, code))["valid"]
    assert 0 < await service.redis.pttl(service._otp_verified_key(email, intent)) <= 80
    await asyncio.sleep(0.1)
    assert not await service._consume_verified_otp_or_verify(email, intent, code)


@pytest.mark.asyncio
async def test_unbound_legacy_marker_is_not_a_reset_credential(otp_fixture):
    service, email, intent, code = otp_fixture
    await service.redis.delete(service._otp_key(email, intent))
    await service.redis.setex(service._otp_verified_key(email, intent), 30, "1")
    assert not await service._consume_verified_otp_or_verify(email, intent, code)


@pytest.mark.asyncio
@pytest.mark.parametrize("intent", ["password_reset", "password_change", "email_verify"])
async def test_public_verify_api_rejects_foreign_email_and_intent(monkeypatch, redis_client, intent):
    from app.api.v1 import auth
    from app.api.deps import get_redis
    from app.db.session import get_db
    from app.services.auth import auth_service as auth_module

    email = f"otp-scope-{uuid4()}@example.com"
    other = f"otp-other-{uuid4()}@example.com"
    service = AuthService(None, redis_client)
    code = "218349"
    monkeypatch.setattr(auth_module, "generate_otp", lambda _: code)
    send = MagicMock(return_value=True)
    monkeypatch.setattr(auth_module.email_service, "send_otp_email", send)
    app = FastAPI()
    app.include_router(auth.router)
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_redis] = lambda: redis_client
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://acceptance.test") as client:
            response = await client.post("/auth/otp/request", json={"email": email, "intent_id": intent})
            assert response.status_code == 200
            assert "otp" not in response.json() and code not in response.text
            for scoped_email, scoped_intent in [(other, intent)] + [
                (email, i) for i in ("password_reset", "password_change", "email_verify") if i != intent
            ]:
                rejected = await client.post("/auth/otp/verify", json={"email": scoped_email, "intent_id": scoped_intent, "otp": code})
                assert rejected.status_code == 200 and rejected.json()["valid"] is False
                assert not await redis_client.exists(service._otp_verified_key(scoped_email, scoped_intent))
            accepted = await client.post("/auth/otp/verify", json={"email": email, "intent_id": intent, "otp": code})
            assert accepted.status_code == 200 and accepted.json()["valid"] is True
            if intent == "password_reset":
                wrong_reset = await client.post("/auth/forgot-password", json={
                    "email": email, "otp": "000000", "new_password": "Fixture-only!987654",
                })
                assert wrong_reset.status_code == 400
            assert await service._consume_verified_otp_or_verify(email, intent, code)
            assert not await service._consume_verified_otp_or_verify(email, intent, code)
        assert send.call_count == 1  # Contract double, never real inbox delivery.
    finally:
        await redis_client.delete(service._otp_key(email, intent), service._otp_verified_key(email, intent),
                                  service._otp_attempts_key(email, intent), service._otp_cooldown_key(email, intent),
                                  service._otp_email_cooldown_key(email))


@pytest.mark.asyncio
async def test_resend_cannot_validate_or_delete_a_replaced_code(otp_fixture, monkeypatch):
    from app.services.auth import auth_service as auth_module

    service, email, intent, old_code = otp_fixture
    # Put only this fixture in the resend window; no real mail or wall-clock wait.
    await service.redis.expire(service._otp_key(email, intent), 1)
    await service.redis.delete(service._otp_cooldown_key(email, intent), service._otp_email_cooldown_key(email))
    new_code = "928346" if old_code != "928346" else "182439"
    monkeypatch.setattr(auth_module, "generate_otp", lambda _: new_code)
    assert (await service.request_otp(email, intent, send_email=False))["already_sent"] is False
    assert not (await service.verify_otp_details(email, intent, old_code))["valid"]
    new_results = await asyncio.gather(*(service.verify_otp_details(email, intent, new_code) for _ in range(8)))
    assert sum(result["valid"] for result in new_results) == 1
    assert await service._consume_verified_otp_or_verify(email, intent, new_code)
