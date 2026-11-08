"""Owned pagination, conversation mutations and recipient isolation; no generation."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select

from app.db.models import (
    Conversation, Document, Job, LearningObservation, MemoriEntity,
    MemoriEntityFact, Notification, StudyArtifact,
)
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.product_acceptance_round import AcceptanceProbe, write_json
from evaluation.runner import _source_fingerprint


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    fixtures = {"seeded_not_generated": True, "provider_calls_budget": 0, "owned_only": True}
    error = None
    try:
        for actor in ("UO", "UE", "UV", "UX"):
            await probe.account(actor)
        wid = await probe.workspace("UO", "remaining-api-" + out.name)
        foreign = await probe.workspace("UX", "remaining-api-foreign-" + out.name)
        uid = UUID(probe.accounts["UO"]["id"])
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/members",
                body={"email": probe.accounts[actor]["email"], "role": role})
            if code != 201:
                raise RuntimeError("Owned membership setup failed")
        fixtures.update(workspace_id=wid, foreign_workspace_id=foreign,
            user_ids={actor: value["id"] for actor, value in probe.accounts.items()})
        async with AsyncSessionLocal() as db:
            counts = {}
            for model in (Document, Conversation, StudyArtifact, LearningObservation, Job):
                counts[model.__tablename__] = await db.scalar(select(func.count()).select_from(model).where(model.workspace_id == UUID(wid)))
            counts["facts"] = await db.scalar(select(func.count()).select_from(MemoriEntityFact).join(MemoriEntity).where(MemoriEntity.workspace_id == UUID(wid)))
        probe.record("new_workspace_has_zero_baseline", ["SETUP-04"], all(count == 0 for count in counts.values()), counts=counts)
        seeded = []
        for target in (0, 1, 20, 21, 100, 101):
            async with AsyncSessionLocal() as db:
                rows = [Conversation(workspace_id=UUID(wid), created_by=uid,
                    title=f"Labelled pagination fixture {index:03}") for index in range(len(seeded), target)]
                db.add_all(rows)
                await db.flush()
                seeded.extend(str(row.id) for row in rows)
                await db.commit()
            for limit, offset in ((20, 0), (20, 20), (100, 100)):
                code, payload = await probe.request("UO", "GET", f"/chat/workspaces/{wid}/conversations?limit={limit}&offset={offset}")
                probe.record(f"conversation_boundary_{target}_{limit}_{offset}", ["SETUP-10", "STREAM-11"], code == 200
                    and payload.get("total") == target and len(payload.get("items", [])) == min(limit, max(0, target-offset)), http_status=code)
        fixtures["conversations"] = seeded
        for actor in ("UO", "UE", "UV", "UX", None):
            code, payload = await probe.request(actor, "GET", f"/chat/workspaces/{wid}/conversations?limit=100")
            expected = code == 200 and payload.get("total") == 101 if actor in ("UO", "UE", "UV") else code in (401, 403, 404)
            probe.record(f"conversation_list_scope_{actor}", ["ACL-07", "STREAM-11"], expected, http_status=code)
        code, payload = await probe.request("UX", "POST", f"/chat/workspaces/{foreign}/conversations", body={"title": "Owned foreign control"})
        if code != 201:
            raise RuntimeError("Foreign control creation failed")
        foreign_conv = payload["id"]
        fixtures["foreign_conversation"] = foreign_conv
        for method, path, body in (
            ("GET", f"/chat/conversations/{seeded[0]}", None),
            ("PUT", f"/chat/conversations/{seeded[0]}", {"title": "must-not-rename"}),
            ("DELETE", f"/chat/conversations/{seeded[0]}", None),
            ("GET", f"/chat/conversations/{seeded[0]}/messages", None),
        ):
            code, _ = await probe.request("UX", method, path, body=body)
            probe.record(f"foreign_conversation_{method}_{path.rsplit('/', 1)[-1]}", ["ACL-07", "SEC-02"], code in (403, 404), http_status=code)
        code, _ = await probe.request("UO", "POST", "/chat/conversations/bulk-delete", body={"conversation_ids": [seeded[0], foreign_conv]})
        async with AsyncSessionLocal() as db:
            rows = list((await db.scalars(select(Conversation).where(Conversation.id.in_([UUID(seeded[0]), UUID(foreign_conv)])))).all())
        probe.record("mixed_scope_bulk_delete_keeps_both", ["ACL-08", "STREAM-11"], code == 403
            and len(rows) == 2 and all(row.deleted_at is None for row in rows), http_status=code)
        for count in (0, 101):
            code, _ = await probe.request("UO", "POST", "/chat/conversations/bulk-delete", body={"conversation_ids": seeded[:count]})
            probe.record(f"bulk_boundary_{count}", ["STREAM-11"], code == 422, http_status=code)
        cid = seeded[0]
        for method, suffix, body, expected_field in (
            ("PUT", "", {"title": "Renamed fixture tiếng Việt"}, ("title", "Renamed fixture tiếng Việt")),
            ("PUT", "/pin?is_pinned=true", None, ("is_pinned", True)),
            ("PUT", "/pin?is_pinned=false", None, ("is_pinned", False)),
            ("PUT", "/archive?is_archived=true", None, ("is_archived", True)),
            ("PUT", "/archive?is_archived=false", None, ("is_archived", False)),
            ("PUT", "/note", {"note": "Owned note Việt/English"}, ("note", "Owned note Việt/English")),
        ):
            code, _ = await probe.request("UO", method, f"/chat/conversations/{cid}{suffix}", body=body)
            read_code, payload = await probe.request("UV", "GET", f"/chat/conversations/{cid}")
            field, value = expected_field
            probe.record(f"conversation_mutation_reload_{suffix or 'rename'}_{value}", ["STREAM-11"], code == read_code == 200 and payload.get(field) == value, http_status=code)
            if field == "is_archived":
                list_code, listed = await probe.request("UO", "GET", f"/chat/workspaces/{wid}/conversations?include_archived={str(value).lower()}&limit=100")
                probe.record(f"archive_list_total_{value}", ["STREAM-11"], list_code == 200 and listed.get("total") == (1 if value else 101))
        code, payload = await probe.request("UO", "POST", "/chat/conversations/bulk-delete", body={"conversation_ids": seeded[:100]})
        after_code, after = await probe.request("UO", "GET", f"/chat/workspaces/{wid}/conversations?limit=100")
        probe.record("bulk_one_hundred_preserves_real_total", ["STREAM-11"], code == after_code == 200
            and payload.get("deleted_count") == 100 and after.get("total") == 1)
        async with AsyncSessionLocal() as db:
            notices = [Notification(recipient_user_id=uid, title=f"Labelled inbox fixture {i:03}",
                message="Synthetic pagination notification", type="system", severity="info",
                action_url=f"/chat?workspace_id={wid}&conversation_id={seeded[-1]}") for i in range(101)]
            other = Notification(recipient_user_id=UUID(probe.accounts["UE"]["id"]), title="Private recipient control",
                message="Synthetic isolation control", type="system", severity="info")
            db.add_all([*notices, other])
            await db.flush()
            ids = [str(row.id) for row in notices]
            other_id = str(other.id)
            await db.commit()
        fixtures.update(notification_ids=ids, foreign_notification_id=other_id)
        for limit, offset in ((20, 0), (20, 20), (100, 100)):
            code, payload = await probe.request("UO", "GET", f"/notifications/inbox?limit={limit}&offset={offset}")
            probe.record(f"inbox_paging_{limit}_{offset}", ["OPSUI-08"], code == 200 and payload.get("total") == 101
                and payload.get("unread_count") == 101 and len(payload.get("items", [])) == min(limit, 101-offset)
                and all(item["id"] in ids for item in payload.get("items", [])))
        for actor, notification_id in (("UE", ids[0]), ("UX", ids[0]), ("UO", other_id)):
            code, _ = await probe.request(actor, "PUT", f"/notifications/{notification_id}/read")
            probe.record(f"foreign_inbox_read_{actor}", ["OPSUI-08", "ACL-14"], code == 404, http_status=code)
        for repeat in range(2):
            code, payload = await probe.request("UO", "PUT", f"/notifications/{ids[0]}/read")
            probe.record(f"read_one_repeat_{repeat}", ["OPSUI-08"], code == 200 and payload.get("is_read") is True and bool(payload.get("read_at")))
        code, payload = await probe.request("UO", "GET", "/notifications/inbox?unread_only=true&limit=100")
        probe.record("unread_only_total_after_read_one", ["OPSUI-08"], code == 200 and payload.get("total") == payload.get("unread_count") == 100)
        code, _ = await probe.request("UO", "PUT", "/notifications/read-all")
        async with AsyncSessionLocal() as db:
            own_unread = await db.scalar(select(func.count()).select_from(Notification).where(Notification.id.in_([UUID(i) for i in ids]), Notification.is_read.is_(False)))
            other_row = await db.get(Notification, UUID(other_id))
        probe.record("read_all_keeps_foreign_unread", ["OPSUI-08", "ACL-14"], code == 200 and own_unread == 0 and other_row.is_read is False)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        await probe.client.aclose()
        after = _source_fingerprint()
        result = {"checks": probe.results, "requests": probe.requests, "error_type": error,
            "source_before": before, "source_after": after, "fixture": fixtures,
            "scope": "Live API pagination/mutations with newly registered accounts and labelled owned DB fixtures; no UI cache, generation, email or scientific claims.",
            "passed": error is None and before == after and all(row["status"] == "PASS" for row in probe.results)}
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
