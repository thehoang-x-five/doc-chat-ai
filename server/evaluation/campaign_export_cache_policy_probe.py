"""Read-only public API checks for explicitly owned, obsolete MP4 cache objects."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import select

from app.db.models import StudyArtifact
from app.db.session import AsyncSessionLocal, async_engine
from app.services.study.study_artifact_export_service import LESSON_VIDEO_EXPORT_VERSION
from app.services.study.study_asset_policy import owns_artifact_asset
from app.storage.object_store import ObjectStore
from evaluation.study_all_types_e2e import source_fingerprint
from evaluation.upload_chat_e2e import _auth


async def run(args):
    out = Path(args.output)
    if out.exists():
        raise ValueError("Use a new evidence path")
    user_id = UUID(args.user_id)
    receipt = {"scope": "Read-only obsolete MP4 cache API rejection, owned objects preserved. Not a new video render or media-quality claim.",
               "source_before": source_fingerprint(), "checks": [], "artifacts": []}
    store = ObjectStore()
    try:
        headers = {"Authorization": f"Bearer {await _auth(user_id)}"}
        async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
            for artifact_id in args.artifact_id:
                async with AsyncSessionLocal() as db:
                    artifact = await db.scalar(select(StudyArtifact).where(
                        StudyArtifact.id == UUID(artifact_id), StudyArtifact.created_by == user_id))
                    if artifact is None or artifact.artifact_type != "five_min_lesson":
                        raise ValueError("Expected an explicitly owned lesson")
                    meta = artifact.meta_json or {}
                    before = hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()
                    asset = (meta.get("export_assets") or {}).get("mp4") or {}
                    if not owns_artifact_asset(artifact, asset.get("key")):
                        raise ValueError("Expected an owned export object")
                    existed = await asyncio.to_thread(store.exists, asset["key"])
                    policy = asset.get("policy_version")
                route = f"{args.base_url}/api/v1/study/artifacts/{artifact_id}"
                status = await client.get(route + "/export/status", headers=headers)
                download = await client.get(route + "/download", headers=headers)
                public = status.json() if status.status_code == 200 else {}
                async with AsyncSessionLocal() as db:
                    current = await db.get(StudyArtifact, UUID(artifact_id))
                    after = hashlib.sha256(json.dumps(current.meta_json or {}, sort_keys=True).encode()).hexdigest()
                checks = {
                    "obsolete_stored_policy": policy != LESSON_VIDEO_EXPORT_VERSION,
                    "status_requires_regeneration": status.status_code == 200 and public.get("download_ready") is False
                    and public.get("stage") == "regenerate_video" and public.get("status") == "failed",
                    "download_rejected": download.status_code == 409,
                    "metadata_unchanged": before == after,
                    "object_preserved": existed and await asyncio.to_thread(store.exists, asset["key"]),
                }
                receipt["artifacts"].append({"artifact_id": artifact_id, "stored_policy": policy,
                    "current_policy": LESSON_VIDEO_EXPORT_VERSION, "status_http": status.status_code,
                    "download_http": download.status_code, "metadata_before": before, "metadata_after": after})
                receipt["checks"].extend({"artifact_id": artifact_id, "name": name, "passed": passed}
                                         for name, passed in checks.items())
    except Exception as exc:
        receipt["error_type"] = type(exc).__name__
    finally:
        await async_engine.dispose()
        receipt["source_after"] = source_fingerprint()
        receipt["passed"] = not receipt.get("error_type") and bool(receipt["checks"]) and len(receipt["checks"]) == 5 * len(args.artifact_id) and all(
            row["passed"] for row in receipt["checks"]) and receipt["source_before"] == receipt["source_after"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": receipt["passed"], "checks": len(receipt["checks"])}))
    return receipt["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--artifact-id", action="append", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
