"""Durable partial Study batch on acceptance DB only; no task delivery/generation."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from sqlalchemy import select

from app.core.config import settings
from app.db.models import Document, Job, User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from app.services.study.study_transformation_service import StudyTransformationService
from app.services.tools.function_calling_service import FunctionCallingService
from app.services.tools.tools_service_v2 import execute_tool


async def run(output):
    assert async_engine.url.database == "thedocai_acceptance_20261024_r1", "Acceptance DB only"
    output.mkdir(exist_ok=False)
    checks, error = [], None
    try:
        async with AsyncSessionLocal() as db:
            user = await db.scalar(select(User).limit(1))
            assert user is not None
            user_id = user.id
            wid, document = uuid4(), uuid4()
            db.add(Workspace(id=wid, name="Synthetic partial Study batch", owner_id=user_id))
            await db.flush()
            db.add(WorkspaceUser(workspace_id=wid, user_id=user_id, role="OWNER"))
            db.add(Document(id=document, workspace_id=wid, title="Metadata-only fixture; not ingested", source="upload", doc_type="txt", status="READY", created_by=user_id))
            await db.commit()
            count = 0

            async def bounded_executor(**kwargs):
                nonlocal count
                count += 1
                if count == 2:
                    raise asyncio.TimeoutError("Synthetic second-tool timeout")
                return await execute_tool(**kwargs)

            dispatcher = AsyncMock(return_value=0)
            with patch("app.services.tools.function_calling_service.execute_tool", bounded_executor), \
                 patch.object(StudyTransformationService, "dispatch_pending", dispatcher):
                result = await FunctionCallingService(db, wid).process_question(
                    "Create 8 questions for a quiz and 12 flashcards", user_id=user_id,
                    document_ids=[document], model="synthetic-no-provider", trace_id="synthetic-partial-batch")
            rows = list(await db.scalars(select(Job).where(Job.workspace_id == wid)))
            calls = result.get("tool_calls", [])
            checks.append({"name": "first_job_survives_second_tool_failure", "passed":
                len(rows) == 1 and len(calls) == 2 and calls[0]["outcome"] == "success" and calls[1]["outcome"] == "error"
                and str(rows[0].id) == calls[0]["result"].get("run_id")})
            checks.append({"name": "durable_job_keeps_caller_model_and_sources", "passed":
                len(rows) == 1 and rows[0].created_by == user_id
                and rows[0].config_json.get("model") == "synthetic-no-provider"
                and rows[0].config_json.get("document_ids") == [str(document)]
                and rows[0].config_json.get("count") == 8})
            checks.append({"name": "one_natural_partial_response", "passed":
                result.get("short_circuit") and "I've started" in result.get("answer", "")
                and "couldn't start" in result.get("answer", "") and len(calls) == 2})
            checks.append({"name": "dispatch_intercepted_no_delivery", "passed": dispatcher.await_count == 1,
                           "actual_job_status": str(rows[0].status) if rows else None})
    except Exception as exc:
        error = type(exc).__name__
    finally:
        await async_engine.dispose()
    result = {"passed": error is None and len(checks) == 4 and all(c["passed"] for c in checks),
        "error_type": error, "checks": checks, "database": "thedocai_acceptance_20261024_r1",
        "scope": "Actual first tool/service creates a durable acceptance-DB job; synthetic second executor timeout cannot roll it back. Dispatch is a labelled double, no Study generation/delivery, no serving database or external provider. Retained isolated job is a fixture, not generated output."}
    (output / "probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
