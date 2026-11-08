"""Owned generated plan/outline persistence, notebook, download and foreign-user ACL."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.db.models import MemoriEntity, MemoriEntityFact
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.product_acceptance_round import AcceptanceProbe, write_json
from evaluation.runner import _source_fingerprint
from evaluation.upload_chat_e2e import _auth


async def run(args):
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(output)
    before = _source_fingerprint()
    receipts, artifacts, snapshots = {}, {}, {}
    workspace, viewer_added, error = None, False, None
    try:
        for filename in args.receipt:
            receipt = json.loads(Path(filename).read_text(encoding="utf-8"))
            if not receipt.get("source_unchanged"):
                raise ValueError("Stable real generation required")
            for kind, row in receipt["results"].items():
                if kind in {"study_plan", "exam_outline"} and row.get("verified"):
                    receipts[kind] = (receipt["workspace_id"], row)
        if set(receipts) != {"study_plan", "exam_outline"} or len({v[0] for v in receipts.values()}) != 1:
            raise ValueError("One owned workspace with both real generated planning outputs required")
        workspace = next(iter(receipts.values()))[0]
        token = await _auth(UUID(args.user_id))
        probe.secret_values.append(token)
        probe.accounts["UO"] = {"id": args.user_id, "token": token}
        for kind, (_, row) in receipts.items():
            code, artifact = await probe.request("UO", "GET", "/study/artifacts/" + row["output_id"])
            if code != 200 or artifact["created_by"] != args.user_id or artifact["artifact_type"] != kind:
                raise ValueError("Generated output owner/kind mismatch")
            artifacts[kind] = artifact
            snapshots[kind] = artifact["meta"].get("learning_progress", {})
        for actor in ("UV", "UX"):
            await probe.account(actor)
        code, _ = await probe.request("UO", "POST", f"/workspaces/{workspace}/members", body={
            "email": probe.accounts["UV"]["email"], "role": "VIEWER"})
        if code != 201:
            raise RuntimeError("Disposable viewer admission failed")
        viewer_added = True
        for kind, artifact in artifacts.items():
            case = "TASK-PLAN-04" if kind == "study_plan" else "TASK-OUTLINE-04"
            route = "/study/artifacts/" + artifact["id"]
            progress = {"kind": kind, "completed_tasks": {"0-0": True}, "acceptance_probe": output.name}
            code, updated = await probe.request("UO", "PATCH", route + "/progress", body={"progress": progress})
            read_code, reloaded = await probe.request("UO", "GET", route)
            probe.record(kind + "_exact_progress_source_payload_and_marker_survive_reload", [case],
                code == read_code == 200 and updated["meta"]["learning_progress"] == progress
                and reloaded["meta"]["learning_progress"] == progress
                and reloaded["content_markdown"] == artifact["content_markdown"]
                and reloaded["meta"].get("render_payload") == artifact["meta"].get("render_payload")
                and reloaded["meta"].get("notebook_saved") == artifact["meta"].get("notebook_saved"))
            body = {"workspace_id": workspace, "output_kind": "artifact", "output_id": artifact["id"],
                    "title": artifact["title"], "content": artifact["content_markdown"]}
            statuses = []
            for actor, expected in (("UV", 404), ("UX", 404), (None, 401)):
                status, _ = await probe.request(actor, "PATCH", route + "/progress", body={"progress": {"forged": True}})
                notebook_status, _ = await probe.request(actor, "POST", "/study/outputs/notebook", body=body)
                # Workspace membership is checked before object ownership on notebook save.
                notebook_expected = {403, 404} if actor == "UX" else {expected}
                statuses.append(status == expected and notebook_status in notebook_expected)
            after_code, after = await probe.request("UO", "GET", route)
            probe.record(kind + "_viewer_outsider_anonymous_cannot_write_progress_or_notebook", [case, "STUDY-16"],
                all(statuses) and after_code == 200 and after["meta"]["learning_progress"] == progress)
            code, saved = await probe.request("UO", "POST", "/study/outputs/notebook", body=body)
            repeat_code, repeated = await probe.request("UO", "POST", "/study/outputs/notebook", body=body)
            read_code, reloaded = await probe.request("UO", "GET", route)
            async with AsyncSessionLocal() as db:
                statement = select(MemoriEntityFact).join(MemoriEntity).where(
                    MemoriEntity.external_id == args.user_id, MemoriEntity.workspace_id == UUID(workspace),
                    MemoriEntityFact.memory_type == "study", MemoriEntityFact.source_type == "study_artifact",
                    MemoriEntityFact.content == f"# {artifact['title']}\n\n{artifact['content_markdown']}")
                facts = list((await db.scalars(statement)).all())
            probe.record(kind + "_notebook_exact_content_one_fact_and_idempotent_marker", [case, "STUDY-16"],
                code == repeat_code == read_code == 200 and saved.get("saved") and repeated.get("already_saved")
                and len(facts) == 1 and reloaded["meta"].get("notebook_saved") is True
                and reloaded["meta"]["learning_progress"] == progress,
                matching_fact_ids=[fact.id for fact in facts], previously_saved=artifact["meta"].get("notebook_saved", False))
            download = await probe.client.get("/api/v1" + route + "/download", headers={"Authorization": f"Bearer {token}"})
            expected_bytes = artifact["content_markdown"].encode("utf-8")
            probe.record(kind + "_download_exact_generated_utf8_after_save", [case],
                download.status_code == 200 and download.content == expected_bytes
                and download.headers.get("content-type", "").startswith("text/markdown")
                and ".md" in download.headers.get("content-disposition", ""),
                bytes=len(download.content), sha256=hashlib.sha256(download.content).hexdigest())
    except Exception as exc:
        error = type(exc).__name__
    finally:
        for kind, artifact in artifacts.items():
            try:
                code, row = await probe.request("UO", "PATCH", "/study/artifacts/" + artifact["id"] + "/progress",
                    body={"progress": snapshots[kind]})
                probe.record(kind + "_original_progress_restored_without_losing_note", [], code == 200
                    and row["meta"]["learning_progress"] == snapshots[kind]
                    and row["content_markdown"] == artifact["content_markdown"])
            except Exception as exc:
                error = error or type(exc).__name__
        if viewer_added:
            try:
                code, _ = await probe.request("UO", "DELETE", f"/workspaces/{workspace}/members/{probe.accounts['UV']['id']}")
                probe.record("disposable_viewer_removed", [], code == 200)
            except Exception as exc:
                error = error or type(exc).__name__
        await probe.client.aclose()
        await async_engine.dispose()
    result = {"scope": "Real generated plan/outline progress, notebook and Markdown API persistence plus foreign-user ACL. Synthetic learner, not AI edit, enrichment completion or expert utility.",
        "checks": probe.results, "error_type": error, "source_before": before, "source_after": _source_fingerprint(),
        "fixture": {"user_id": args.user_id, "workspace_id": workspace,
                    "artifacts": {kind: artifact["id"] for kind, artifact in artifacts.items()}}}
    result["passed"] = not error and len(probe.results) >= 15 and all(row["status"] == "PASS" for row in probe.results) and before == result["source_after"]
    if any(secret in json.dumps(result) for secret in probe.secret_values):
        raise RuntimeError("Secret output guard")
    write_json(output / "api.json", result)
    print(json.dumps({"passed": result["passed"], "checks": len(probe.results), "error_type": error}))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", action="append", required=True)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
