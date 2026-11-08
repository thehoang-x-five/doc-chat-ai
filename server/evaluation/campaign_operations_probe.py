"""Owned analytics, feedback and avatar HTTP checks; seeded data, no AI calls."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import io
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode
from uuid import UUID, uuid4

from PIL import Image

from app.db.models import AIUsage, Conversation, Message, User
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.product_acceptance_round import AcceptanceProbe, write_json
from evaluation.runner import _source_fingerprint


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    fixtures = {"seeded_not_generated": True, "provider_calls_budget": 0}
    error = None
    admin_id = None
    try:
        for actor in ("UO", "UE", "UV", "UX", "UA"):
            await probe.account(actor)
        wid = await probe.workspace("UO", "operations-" + out.name)
        foreign = await probe.workspace("UX", "operations-foreign-" + out.name)
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/members",
                body={"email": probe.accounts[actor]["email"], "role": role})
            if code != 201:
                raise RuntimeError("Owned membership setup failed")
        admin_id = UUID(probe.accounts["UA"]["id"])
        async with AsyncSessionLocal() as db:
            (await db.get(User, admin_id)).role_global = "ADMIN"
            await db.commit()
        fixtures.update(workspace_id=wid, foreign_workspace_id=foreign,
            user_ids={actor: value["id"] for actor, value in probe.accounts.items()},
            admin_role_explicitly_seeded=True)
        code, empty = await probe.request("UO", "GET", f"/analytics/usage?workspace_id={wid}")
        probe.record("usage_empty_workspace_real_zero", ["OPSUI-01"], code == 200 and empty["totals"]["requests"] == 0)
        now = datetime.now(timezone.utc)
        day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today = now - timedelta(minutes=1) if now.hour else now
        yesterday = day - timedelta(hours=1)
        rows = [(wid, "fixture-a", "fixture-model-a", 100, 20, "0.01", today),
            (wid, "fixture-b", "fixture-model-b", 40, 10, "0.02", yesterday),
            (wid, "fixture-old", "fixture-model-old", 9000, 8000, "10", now-timedelta(days=40)),
            (foreign, "foreign-control", "foreign-model", 9999, 9999, "99", today)]
        async with AsyncSessionLocal() as db:
            usages = [AIUsage(workspace_id=UUID(workspace), provider=provider, model=model,
                tokens_in=tin, tokens_out=tout, cost_usd=Decimal(cost), created_at=when)
                for workspace, provider, model, tin, tout, cost, when in rows]
            owned = [Conversation(workspace_id=UUID(wid), created_by=UUID(probe.accounts["UO"]["id"]),
                title="Labelled feedback fixture " + str(index), created_at=now-timedelta(minutes=index+2)) for index in range(2)]
            other = Conversation(workspace_id=UUID(foreign), created_by=UUID(probe.accounts["UX"]["id"]), title="Foreign control")
            db.add_all([*usages, *owned, other])
            await db.flush()
            message = Message(conversation_id=owned[0].id, role="ASSISTANT", content="Synthetic feedback target; not an AI answer.")
            other_message = Message(conversation_id=other.id, role="ASSISTANT", content="Foreign synthetic target")
            db.add_all([message, other_message])
            await db.flush()
            cid, mid, wrong_cid, foreign_cid, foreign_mid = map(str, (owned[0].id, message.id, owned[1].id, other.id, other_message.id))
            fixtures.update(usage_ids=[str(row.id) for row in usages], conversation_ids=[cid, wrong_cid, foreign_cid], message_ids=[mid, foreign_mid])
            await db.commit()
        totals = {"tokens_in": 140, "tokens_out": 30, "total_tokens": 170, "cost_usd": 0.03, "requests": 2}
        endpoints = ("usage", "usage/by-provider", "usage/by-model", "usage/daily", "dashboard", "activity", "costs")
        for endpoint in endpoints:
            for actor in ("UO", "UE", "UV", "UX", "UA", None):
                code, payload = await probe.request(actor, "GET", f"/analytics/{endpoint}?workspace_id={wid}")
                allowed = actor in ("UO", "UE", "UV")
                probe.record(f"analytics_scope_{endpoint}_{actor}", ["ACL-07", "OPSUI-02"],
                    code == 200 if allowed else code in (401, 403, 404), http_status=code)
                if actor == "UO" and code == 200:
                    if endpoint == "usage":
                        probe.record("usage_totals_match_seeded_rows", ["OPSUI-02"], payload["totals"] == totals, totals=payload["totals"])
                    elif endpoint in ("usage/by-provider", "usage/by-model", "usage/daily"):
                        key = {"usage/by-provider": "providers", "usage/by-model": "models", "usage/daily": "days"}[endpoint]
                        actual = {name: sum(row[name] for row in payload[key]) for name in totals}
                        probe.record("usage_rollup_matches_" + key, ["OPSUI-02"], all(abs(actual[name]-totals[name]) < 1e-8 for name in totals), totals=actual)
                    elif endpoint == "costs":
                        probe.record("cost_breakdown_matches_stored_not_billing", ["OPSUI-02"], abs(payload["total_cost_usd"]-0.03) < 1e-8)
                    elif endpoint == "dashboard":
                        probe.record("dashboard_counts_match_owned_seeded_rows", ["OPSUI-01"], payload["conversations"]["total"] == 2
                            and payload["messages"]["total"] == 1 and payload["documents"]["total"] == payload["jobs"]["total"] == 0)
                    elif endpoint == "activity":
                        activities = payload["activities"]
                        probe.record("activity_exact_owned_event_timestamps", ["OPSUI-01", "OPSUI-10"], len(activities) == 2
                            and {row["id"] for row in activities} == {cid, wrong_cid}
                            and [datetime.fromisoformat(row["created_at"]) for row in activities] == [now-timedelta(minutes=i+2) for i in range(2)])
        for offset in (timezone.utc, timezone(timedelta(hours=7))):
            query = urlencode({"workspace_id": wid, "start_date": day.astimezone(offset).isoformat(), "end_date": (day+timedelta(days=1)).astimezone(offset).isoformat()})
            code, payload = await probe.request("UO", "GET", "/analytics/usage?" + query)
            probe.record("date_filter_equivalent_offset_" + str(offset), ["OPSUI-02"], code == 200
                and payload["totals"] == {"tokens_in": 100, "tokens_out": 20, "total_tokens": 120, "cost_usd": 0.01, "requests": 1})
        for query in ("days=0", "days=366", "days=bad"):
            code, _ = await probe.request("UO", "GET", f"/analytics/usage/daily?workspace_id={wid}&{query}")
            probe.record("date_range_validation_" + query, ["OPSUI-02"], code == 422, http_status=code)
        for action in ("like", "dislike", "report"):
            extra = {"issue_type": "other", "description": "Labelled acceptance feedback, not a research rating."} if action == "report" else {}
            for actor, target_cid, target_mid, permitted, kind in (
                ("UO", cid, mid, True, "owner"), ("UE", cid, mid, True, "editor"), ("UV", cid, mid, True, "viewer"),
                ("UX", cid, mid, False, "outsider"), (None, cid, mid, False, "anonymous"),
                ("UO", wrong_cid, mid, False, "wrong-chain"), ("UO", foreign_cid, foreign_mid, False, "foreign-target"),
                ("UO", cid, str(uuid4()), False, "missing-target")):
                code, payload = await probe.request(actor, "POST", "/feedback/" + action,
                    body={"conversation_id": target_cid, "message_id": target_mid, **extra})
                probe.record(f"feedback_{action}_{kind}", ["OPSUI-05"], code == 200 and payload.get("success") is True
                    if permitted else code == (401 if actor is None else 404), http_status=code)
        code, _ = await probe.request("UO", "DELETE", f"/chat/conversations/{cid}")
        if code != 204:
            raise RuntimeError("Owned soft-delete setup failed")
        code, _ = await probe.request("UO", "POST", "/feedback/like", body={"conversation_id": cid, "message_id": mid})
        probe.record("deleted_conversation_feedback_denied", ["OPSUI-05"], code == 404, http_status=code)
        for actor in (None, "UO", "UE", "UV", "UX", "UA"):
            for endpoint in ("/feedback/summary", "/dashboard/health", "/dashboard/system", "/dashboard/system/export/json", "/dashboard/system/export/html"):
                code, _ = await probe.request(actor, "GET", endpoint)
                probe.record(f"monitoring_admin_boundary_{actor}_{endpoint}", ["OPSUI-04", "OPSUI-05"],
                    code == 200 if actor == "UA" else code == (401 if actor is None else 403), http_status=code)
        # All writes below target only the freshly created UO avatar.
        target = probe.accounts["UO"]["id"]
        avatar_path = f"/admin/users/{target}/avatar"
        png = io.BytesIO()
        Image.new("RGB", (16, 16), (20, 120, 210)).save(png, format="PNG")
        good = png.getvalue()
        cases = [("empty", b"", "image/png"), ("html", b"<html>not an image</html>", "image/png"),
            ("mime_mismatch", good, "image/jpeg"), ("oversize", b"\x89PNG\r\n\x1a\n" + b"0" * (5*1024*1024), "image/png"),
            ("truncated_png", b"\x89PNG\r\n\x1a\nnot-a-decodable-image", "image/png")]
        for label, content, mime in cases:
            code, _ = await probe.request("UA", "POST", avatar_path, files={"file": ("labelled." + label, content, mime)})
            async with AsyncSessionLocal() as db:
                stored = (await db.get(User, UUID(target))).avatar_url
            probe.record("avatar_reject_" + label, ["ADMIN-06"], code in (400, 413, 415, 422) and stored is None,
                http_status=code, profile_has_avatar=stored is not None)
            if stored is not None:
                await probe.request("UA", "DELETE", avatar_path)
        for actor in (None, "UO", "UE", "UX"):
            code, _ = await probe.request(actor, "POST", avatar_path, files={"file": ("labelled.png", good, "image/png")})
            probe.record("avatar_write_admin_only_" + str(actor), ["ADMIN-06"], code == (401 if actor is None else 403), http_status=code)
        code, payload = await probe.request("UA", "POST", avatar_path, files={"file": ("labelled.png", good, "image/png")})
        probe.record("avatar_valid_upload_updates_profile", ["ADMIN-06"], code == 200 and bool(payload.get("avatar_url")), http_status=code)
        response = await probe.client.get("/api/v1" + avatar_path)
        probe.record("avatar_public_bytes_match_image", ["ADMIN-06"], response.status_code == 200
            and hashlib.sha256(response.content).digest() == hashlib.sha256(good).digest()
            and response.headers.get("content-type") == "image/png"
            and response.headers.get("x-content-type-options") == "nosniff")
        code, payload = await probe.request("UA", "DELETE", avatar_path)
        read_code, _ = await probe.request(None, "GET", avatar_path)
        async with AsyncSessionLocal() as db:
            stored = (await db.get(User, UUID(target))).avatar_url
        probe.record("avatar_delete_clears_storage_and_profile", ["ADMIN-06"], code == 200 and payload.get("avatar_url") is None
            and stored is None and read_code == 404)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        if admin_id is not None:
            async with AsyncSessionLocal() as db:
                (await db.get(User, admin_id)).role_global = "USER"
                await db.commit()
            probe.record("disposable_admin_role_removed", ["SETUP-01"], True)
        await probe.client.aclose()
        result = {"checks": probe.results, "requests": probe.requests, "error_type": error, "fixture": fixtures,
            "scope": "Live local HTTP with new disposable accounts. Usage/conversations/messages explicitly seeded, no provider billing or AI-answer/research claim. Feedback is synthetic, not independent ratings. Admin role restored; no services restarted or product defects fixed.",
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
