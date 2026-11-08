"""Read-only reconciliation of owned generated Study run evidence."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import UUID

from app.db.models import Job, StudyArtifact, StudyFlashcardDeck, StudyQuizSet
from app.db.session import AsyncSessionLocal, async_engine


async def run(args):
    out = Path(args.output)
    if out.exists():
        raise ValueError("Use a new evidence path")
    records, checks, inputs = [], [], []
    async with AsyncSessionLocal() as db:
        for filename in args.receipt:
            path = Path(filename)
            raw = path.read_bytes()
            snapshot = json.loads(raw)
            if not snapshot.get("source_unchanged"):
                raise ValueError("Unstable generation receipt")
            inputs.append({"path": filename, "sha256": hashlib.sha256(raw).hexdigest()})
            for kind, result in snapshot["results"].items():
                if not result.get("run_id"):
                    continue
                job = await db.get(Job, UUID(result["run_id"]))
                if not job or str(job.created_by) != args.user_id or str(job.workspace_id) != snapshot["workspace_id"]:
                    raise ValueError("Run scope mismatch")
                metadata = job.runtime_metadata_json or {}
                row = {"kind": kind, "run_id": str(job.id), "status": str(job.status),
                       "document_ids": job.config_json.get("document_ids"),
                       "events": metadata.get("events", []), "quality": metadata.get("quality", {})}
                if str(job.status) == "DONE":
                    ref = job.result_json or {}
                    cls = StudyQuizSet if kind == "quiz" else StudyFlashcardDeck if kind == "flashcards" else StudyArtifact
                    output = await db.get(cls, UUID(ref["output_id"]))
                    scoped = bool(output and output.created_by == job.created_by and output.workspace_id == job.workspace_id)
                    checks.append({"name": f"{job.id}_scoped_persisted_output", "passed": scoped})
                    if output:
                        row["output_id"] = str(output.id)
                        row["quality"] = (output.meta_json or {}).get("quality", {})
                        row["render_kind"] = (output.meta_json or {}).get("render_payload", {}).get("kind")
                        row["source_count"] = len(output.source_chunks_json or [])
                elif str(job.status) == "ERROR":
                    terminal = any(event.get("stage") == "failed" for event in row["events"])
                    checks.append({"name": f"{job.id}_error_trace_retained", "passed": terminal})
                records.append(row)
    await async_engine.dispose()
    result = {"scope": "Read-only owned generation/persistence/failure trace reconciliation; not independent factual grading",
              "inputs": inputs, "records": records, "checks": checks,
              "passed": bool(checks) and all(check["passed"] for check in checks)}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "checks": len(checks), "records": len(records)}))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--receipt", action="append", required=True)
    parser.add_argument("--output", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
