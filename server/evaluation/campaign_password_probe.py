"""Real password endpoint checks with service-issued, explicitly undelivered OTPs."""
from __future__ import annotations

import argparse
import asyncio
import json
import secrets
from pathlib import Path
from uuid import UUID

import redis.asyncio as redis

from app.core.config import settings
from app.db.models import User
from app.db.session import AsyncSessionLocal, async_engine
from app.services.auth.auth_service import AuthService
from evaluation.product_acceptance_round import AcceptanceProbe, write_json
from evaluation.runner import _source_fingerprint


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    cache = redis.from_url(settings.cache_redis_url or settings.redis_url)
    error = None
    cleanup = []
    fixture = {"otp_delivery": "service.request_otp(send_email=False), not SMTP/inbox evidence", "user_ids": {}}
    try:
        for actor in ("change", "reset", "google_fixture"):
            await probe.account(actor)
        fixture["user_ids"] = {actor: row["id"] for actor, row in probe.accounts.items()}
        # Distinct real sessions allow revocation checks without trusting local UI state.
        for actor in ("change", "reset", "google_fixture"):
            account = probe.accounts[actor]
            code, pair = await probe.request(None, "POST", "/auth/login", body={"email": account["email"], "password": account["password"]})
            if code != 200:
                raise RuntimeError("Second owned session unavailable")
            probe.accounts[actor+"_second"] = {"token": pair["access_token"], "refresh": pair["refresh_token"]}
            probe.secret_values.extend([pair["access_token"], pair["refresh_token"]])
        for actor, intent in (("change", "password_change"), ("reset", "password_reset"), ("google_fixture", "password_reset")):
            account = probe.accounts[actor]
            if actor == "google_fixture":
                # A real Google consent/login is NOT claimed by this labelled local row.
                async with AsyncSessionLocal() as db:
                    user = await db.get(User, UUID(account["id"]))
                    user.google_id = "labelled-google-fixture-" + account["id"]
                    user.password_hash = ""
                    await db.commit()
                fixture["google_identity_is_seeded"] = True
            async with AsyncSessionLocal() as db:
                service = AuthService(db, cache)
                otp = (await service.request_otp(account["email"], intent, send_email=False))["otp"]
                cleanup.extend([service._otp_key(account["email"], intent), service._otp_verified_key(account["email"], intent),
                    service._otp_attempts_key(account["email"], intent), service._otp_cooldown_key(account["email"], intent),
                    service._otp_email_cooldown_key(account["email"])])
                original_hash = (await db.get(User, UUID(account["id"]))).password_hash
            if not otp:
                raise RuntimeError("Owned undelivered OTP unavailable")
            probe.secret_values.append(otp)
            new_password = "Changed!9" + secrets.token_hex(12)
            probe.secret_values.append(new_password)
            wrong = "000000" if otp != "000000" else "111111"
            if actor == "change":
                for label, current, presented, replacement, expected in (
                    ("wrong_current", "Incorrect!9", otp, new_password, 400),
                    ("wrong_otp", account["password"], wrong, new_password, 400),
                    ("weak_new", account["password"], otp, "short", 422)):
                    code, _ = await probe.request(actor, "POST", "/auth/change-password", body={"current_password": current, "otp": presented, "new_password": replacement})
                    async with AsyncSessionLocal() as db:
                        unchanged = (await db.get(User, UUID(account["id"]))).password_hash == original_hash
                    session_code, _ = await probe.request(actor+"_second", "GET", "/auth/me")
                    probe.record("change_reject_"+label+"_atomic", ["AUTH-14"], code == expected and unchanged and session_code == 200, http_status=code)
                code, _ = await probe.request(actor, "POST", "/auth/change-password", body={"current_password": account["password"], "otp": otp, "new_password": new_password})
                probe.record("change_correct_current_and_otp", ["AUTH-13"], code == 200, http_status=code)
            else:
                if actor == "google_fixture":
                    code, _ = await probe.request(actor, "POST", "/auth/change-password", body={"current_password": "", "otp": otp, "new_password": new_password})
                    async with AsyncSessionLocal() as db:
                        unchanged = (await db.get(User, UUID(account["id"]))).password_hash == original_hash
                    probe.record("google_fixture_cannot_use_empty_current_password", ["AUTH-16"], code == 422 and unchanged, http_status=code)
                code, _ = await probe.request(None, "POST", "/auth/forgot-password", body={"email": account["email"], "otp": otp, "new_password": new_password})
                probe.record(actor+"_reset_with_scoped_otp", ["AUTH-15" if actor == "reset" else "AUTH-16"], code == 200, http_status=code)
            for suffix in ("", "_second"):
                old_code, _ = await probe.request(actor+suffix, "GET", "/auth/me")
                refresh_code, _ = await probe.request(None, "POST", "/auth/refresh", body={"refresh_token": probe.accounts[actor+suffix]["refresh"]})
                probe.record(actor+suffix+"_old_session_revoked", ["AUTH-13", "AUTH-17"], old_code == refresh_code == 401, http_statuses=[old_code, refresh_code])
            old_code, _ = await probe.request(None, "POST", "/auth/login", body={"email": account["email"], "password": account["password"]})
            probe.record(actor+"_old_password_denied", ["AUTH-13", "AUTH-15", "AUTH-16"], old_code == 401, http_status=old_code)
            # Login has a shared IP budget. Wait a new window rather than clear global guards.
            await asyncio.sleep(61)
            new_code, pair = await probe.request(None, "POST", "/auth/login", body={"email": account["email"], "password": new_password})
            probe.record(actor+"_new_password_login", ["AUTH-13", "AUTH-15", "AUTH-16"], new_code == 200 and pair.get("user", {}).get("id") == account["id"], http_status=new_code)
            if new_code == 200:
                probe.secret_values.extend([pair["access_token"], pair["refresh_token"]])
                probe.accounts[actor+"_new"] = {"token": pair["access_token"], "refresh": pair["refresh_token"]}
                await probe.request(actor+"_new", "POST", "/auth/logout")
            replay, _ = await probe.request(None, "POST", "/auth/forgot-password" if actor != "change" else "/auth/change-password",
                body={"email": account["email"], "otp": otp, "new_password": new_password} if actor != "change" else
                {"current_password": account["password"], "otp": otp, "new_password": new_password})
            probe.record(actor+"_old_otp_replay_denied", ["AUTH-14", "MAIL-08"], replay in (400, 401), http_status=replay)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        if cleanup:
            await cache.delete(*cleanup)
        await cache.aclose()
        await probe.client.aclose()
        result = {"checks": probe.results, "requests": probe.requests, "fixture": fixture, "error_type": error,
            "scope": "Real HTTP/DB/Redis password transitions, two owned sessions each. OTP intentionally issued without sending mail; Google linkage is a labelled local fixture. No real Google consent, browser logout rendering or inbox claim. Shared rate guards are never flushed.",
            "source_before": before, "source_after": _source_fingerprint()}
        result["passed"] = error is None and result["source_before"] == result["source_after"] and all(row["status"] == "PASS" for row in probe.results)
        serialized = json.dumps(result)
        if any(secret in serialized for secret in probe.secret_values):
            raise RuntimeError("Secret output guard")
        write_json(out / "api.json", result)
        await async_engine.dispose()
        print(json.dumps({"checks": len(probe.results), "failures": sum(row["status"] == "FAIL" for row in probe.results), "error_type": error}))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
