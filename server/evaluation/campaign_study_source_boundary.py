"""Verify comparison admission rejects single/duplicate sources without a Job."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from sqlalchemy import func, select

from app.db.models import Job
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.upload_chat_e2e import _auth


async def run(args):
    out = Path(args.output)
    if out.exists():
        raise ValueError("Use a new evidence path")
    keys, checks = [], []
    headers = {"Authorization": f"Bearer {await _auth(UUID(args.user_id))}"}
    async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
        for docs in ([args.document_id], [args.document_id, args.document_id]):
            key = "comparison-admission-" + uuid4().hex
            keys.append(key)
            response = await client.post(args.base_url + "/api/v1/study/runs", headers=headers, json={
                "workspace_id": args.workspace_id, "artifact_type": "compare_sources",
                "title": "Acceptance rejected comparison", "instruction": "Compare only selected sources",
                "document_ids": docs, "idempotency_key": key,
            })
            checks.append({"name": "reject_single" if len(docs) == 1 else "reject_duplicate",
                           "passed": response.status_code == 422, "http_status": response.status_code})
    async with AsyncSessionLocal() as db:
        count = await db.scalar(select(func.count()).select_from(Job).where(Job.idempotency_key.in_(keys)))
        if args.accepted_run_id:
            job = await db.get(Job, UUID(args.accepted_run_id))
            expected = {args.document_id, args.comparison_document_id}
            passed = bool(job and str(job.created_by) == args.user_id
                and str(job.workspace_id) == args.workspace_id
                and job.config_json.get("artifact_type") == "compare_sources"
                and len(job.config_json.get("document_ids", [])) == 2
                and set(job.config_json.get("document_ids", [])) == expected)
            checks.append({"name": "two_source_snapshot_has_no_implicit_third_source", "passed": passed,
                           "run_id": args.accepted_run_id, "run_status": str(job.status) if job else None,
                           "scope": "Admission snapshot only, not comparison generation quality"})
    checks.append({"name": "no_job_side_effects", "passed": count == 0, "count": count})
    await async_engine.dispose()
    result = {"scope": "Owned workspace live comparison admission; no AI requests", "checks": checks,
              "passed": all(check["passed"] for check in checks)}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--document-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--accepted-run-id")
    parser.add_argument("--comparison-document-id")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
