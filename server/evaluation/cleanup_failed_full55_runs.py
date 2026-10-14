"""Remove only failed Full55 Study runs from the isolated E2E workspace."""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.db.models import Job
from app.db.session import AsyncSessionLocal
from app.services.study.study_transformation_service import StudyTransformationService
from evaluation.upload_chat_e2e import DEFAULT_USER_ID


async def run(args: argparse.Namespace) -> None:
    workspace_id = UUID(args.workspace_id)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    async with AsyncSessionLocal() as session:
        rows = list((await session.execute(
            select(Job).where(
                Job.workspace_id == workspace_id,
                Job.created_by == DEFAULT_USER_ID,
                Job.type == "TRANSFORMATION",
                Job.status == "ERROR",
            )
        )).scalars().all())
        targets = [
            row for row in rows
            if str((row.config_json or {}).get("title") or "").startswith("Full55 ")
            or (
                args.extra_run_id
                and row.id == UUID(args.extra_run_id)
                and (row.config_json or {}).get("title") == "Quiz ôn tập"
            )
        ]
        manifest = {
            "cleaned_at": datetime.now(timezone.utc).isoformat(),
            "workspace_id": str(workspace_id),
            "deleted": [
                {
                    "id": str(row.id),
                    "title": (row.config_json or {}).get("title"),
                    "status": row.status,
                }
                for row in targets
            ],
        }
        output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        service = StudyTransformationService(session)
        for row in targets:
            await service.delete_run(row)
    print(f"Deleted {len(targets)} failed test runs; manifest={output}", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--extra-run-id")
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
