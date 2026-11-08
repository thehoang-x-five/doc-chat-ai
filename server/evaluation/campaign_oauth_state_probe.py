"""Real Redis and local OAuth control plane; no Google consent or upstream calls."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import secrets
import sys
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select

from app.api.v1 import auth
from app.db.models import RefreshToken
from app.db.session import AsyncSessionLocal, async_engine
from app.services.infrastructure.redis_manager import get_redis
from evaluation.product_acceptance_round import AcceptanceProbe, write_json
from evaluation.runner import _source_fingerprint


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    probe = AcceptanceProbe(out)
    redis = await get_redis()
    owned_keys = []
    error = None
    try:
        await probe.account("UO")
        account = probe.accounts["UO"]
        me_status, user_payload = await probe.request("UO", "GET", "/auth/me")
        if me_status != 200:
            raise RuntimeError("Owned principal unavailable")
        grant_status, grants_before = await probe.request("UO", "GET", "/cloudcode/accounts")
        if grant_status != 200:
            raise RuntimeError("Owned CloudCode grant inventory unavailable")
        nonce = secrets.token_urlsafe(40)
        digest = hashlib.sha256(nonce.encode()).hexdigest()
        probe.secret_values.append(nonce)

        async def store_state():
            state = "acceptance-" + secrets.token_urlsafe(32)
            owned_keys.append(auth._google_auth_state_key(state))
            await auth._store_google_auth_state(state, "http://localhost:8000/api/v1/auth/google/callback", digest, "http://127.0.0.1:5173")
            return state

        state = await store_state()
        ttl = await redis.ttl(auth._google_auth_state_key(state))
        probe.record("state_real_redis_ttl", ["OAUTH-03", "OAUTH-04"], 0 < ttl <= auth._GOOGLE_AUTH_STATE_TTL_SECONDS, ttl_seconds=ttl)
        values = await asyncio.gather(*(auth._consume_google_auth_state(state) for _ in range(8)))
        winners = [value for value in values if value is not None]
        probe.record("state_eight_consumers_one_winner", ["OAUTH-03", "OAUTH-04"], len(winners) == 1 and winners[0]["browser_nonce_hash"] == digest)
        state = await store_state()
        await redis.pexpire(auth._google_auth_state_key(state), 40)
        await asyncio.sleep(.08)
        probe.record("state_actual_expiry_rejects", ["OAUTH-03"], await auth._consume_google_auth_state(state) is None,
            fixture="Only the owned key TTL was shortened; no real login state changed")
        # Distinct Python processes use the real shared Redis store. No serving
        # restart or Google identity/consent is simulated by these checks.
        replica_state = "acceptance-replica-" + secrets.token_urlsafe(32)
        owned_keys.append(auth._google_auth_state_key(replica_state))
        child = '''
import asyncio,json,sys
from app.api.v1 import auth
async def main():
 data=json.load(sys.stdin)
 if data['action']=='store':
  await auth._store_google_auth_state(data['state'],'http://localhost:8000/api/v1/auth/google/callback',data['digest'],'http://127.0.0.1:5173')
  print(json.dumps({'stored':True}))
 else:
  value=await auth._consume_google_auth_state(data['state'])
  print(json.dumps({'consumed':value is not None,'bound':value is not None and value['browser_nonce_hash']==data['digest']}))
asyncio.run(main())
'''

        async def replica(action):
            process = await asyncio.create_subprocess_exec(sys.executable, "-c", child,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            stdout, _ = await asyncio.wait_for(process.communicate(json.dumps({
                "state": replica_state, "digest": digest, "action": action}).encode()), timeout=40)
            if process.returncode != 0:
                raise RuntimeError("OAuth replica control failed")
            return json.loads(stdout.decode().strip().splitlines()[-1])

        stored = await replica("store")
        probe.record("state_survives_creator_process_exit", ["OAUTH-04"], stored["stored"]
            and await redis.ttl(auth._google_auth_state_key(replica_state)) > 0)
        replicas = await asyncio.gather(*(replica("consume") for _ in range(3)))
        probe.record("state_three_independent_processes_one_winner", ["OAUTH-04"],
            sum(row["consumed"] for row in replicas) == 1 and sum(row["bound"] for row in replicas) == 1)
        async with AsyncSessionLocal() as db:
            sessions_before = await db.scalar(select(func.count()).select_from(RefreshToken).where(RefreshToken.user_id == UUID(account["id"])))
        for label, state_value in (("missing", None), ("invalid", "acceptance-invalid-" + secrets.token_urlsafe(24)), ("expired", state), ("replayed", replica_state)):
            params = {"code": "labelled-invalid-google-code"}
            if state_value:
                params["state"] = state_value
            response = await probe.client.get("/api/v1/auth/google/callback", params=params, follow_redirects=False)
            location = response.headers.get("location", "")
            probe.record("callback_" + label + "_does_not_create_session", ["OAUTH-03"], response.status_code in (302, 307)
                and "google_error=" in location and "access_token" not in location and "refresh_token" not in location,
                http_status=response.status_code)
        async with AsyncSessionLocal() as db:
            sessions_after = await db.scalar(select(func.count()).select_from(RefreshToken).where(RefreshToken.user_id == UUID(account["id"])))
        probe.record("rejected_callbacks_preserve_owned_session_count", ["OAUTH-03"], sessions_before == sessions_after)
        grant_status, grants_after = await probe.request("UO", "GET", "/cloudcode/accounts")
        probe.record("rejected_callbacks_preserve_cloudcode_grants", ["OAUTH-03"],
            grant_status == 200 and grants_before == grants_after)

        async def store_exchange():
            code = secrets.token_urlsafe(48)
            owned_keys.append(auth._google_exchange_key(code))
            await auth._store_google_exchange(code, {"browser_nonce_hash": digest,
                "access_token": account["token"], "refresh_token": account["refresh"],
                "token_type": "bearer", "expires_in": auth.settings.access_token_expire_minutes * 60,
                "user": user_payload})
            return code

        code = await store_exchange()
        ttl = await redis.ttl(auth._google_exchange_key(code))
        probe.record("exchange_real_redis_ttl", ["OAUTH-06"], 0 < ttl <= auth._GOOGLE_EXCHANGE_TTL_SECONDS, ttl_seconds=ttl)
        response = await probe.client.post("/api/v1/auth/google/exchange", json={"code": code, "browser_nonce": "wrong-tab-" + secrets.token_urlsafe(40)})
        probe.record("exchange_wrong_tab_rejected", ["OAUTH-06"], response.status_code == 400 and not response.cookies, http_status=response.status_code)
        response = await probe.client.post("/api/v1/auth/google/exchange", json={"code": code, "browser_nonce": nonce})
        probe.record("failed_exchange_code_cannot_replay", ["OAUTH-06"], response.status_code == 400, http_status=response.status_code)
        code = await store_exchange()
        responses = await asyncio.gather(*(probe.client.post("/api/v1/auth/google/exchange", json={"code": code, "browser_nonce": nonce}) for _ in range(3)))
        accepted = [response for response in responses if response.status_code == 200]
        probe.record("exchange_three_requests_one_winner", ["OAUTH-06"], sorted(response.status_code for response in responses) == [200, 400, 400]
            and accepted[0].json().get("access_token") == account["token"] and accepted[0].json().get("refresh_token") == account["refresh"])
        code = await store_exchange()
        await redis.pexpire(auth._google_exchange_key(code), 40)
        await asyncio.sleep(.08)
        response = await probe.client.post("/api/v1/auth/google/exchange", json={"code": code, "browser_nonce": nonce})
        probe.record("exchange_actual_expiry_rejects", ["OAUTH-06"], response.status_code == 400, http_status=response.status_code)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        if owned_keys:
            await redis.delete(*owned_keys)
        await probe.client.aclose()
        result = {"checks": probe.results, "error_type": error,
            "scope": "Local serving HTTP API and real Redis. State/exchange keys explicitly seeded for a disposable account with its own password session. Three independent Python consumers verify shared-state ownership after the creator exits, not an HTTP load balancer or a production restart. No Google consent or upstream provider identity verification.",
            "source_before": before, "source_after": _source_fingerprint(),
            "passed": error is None and all(row["status"] == "PASS" for row in probe.results)}
        serialized = json.dumps(result)
        if any(secret in serialized for secret in probe.secret_values):
            raise RuntimeError("Secret output guard")
        write_json(out / "api.json", result)
        await async_engine.dispose()
        print(json.dumps({"checks": len(probe.results), "error_type": error, "passed": result["passed"]}))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
