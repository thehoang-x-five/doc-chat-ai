"""Isolated real-DB Study input/idempotency controls; no broker or generation."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import httpx
from fastapi import FastAPI
from sqlalchemy import func, select

from app.api.deps import get_current_user, get_db
from app.api.v1.study import router
from app.db.models import Document, Job, User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from app.services.study.study_practice_service import StudyPracticeService
from app.services.study.study_transformation_service import StudyTransformationService
from evaluation.runner import _source_fingerprint


async def run(output):
    assert async_engine.url.database == "thedocai_acceptance_20261024_r1"
    output.mkdir(exist_ok=False)
    before = _source_fingerprint()
    checks, error = [], None

    def record(name, passed, cases, **facts):
        checks.append(dict(name=name, passed=bool(passed), case_ids=cases, **facts))
        print(name + ": " + ("PASS" if passed else "FAIL"), flush=True)

    try:
        async with AsyncSessionLocal() as db:
            owner, other, wid, foreign, ready, pending, foreign_doc = [uuid4() for _ in range(7)]
            db.add_all([User(id=i, email=f"study-contract-{i}@example.com", full_name="Labelled isolated fixture",
                             password_hash="unusable-fixture-password") for i in (owner, other)])
            await db.flush()
            db.add_all([Workspace(id=wid, name="to255 isolated Study", owner_id=owner),
                        Workspace(id=foreign, name="to255 foreign control", owner_id=other)])
            await db.flush()
            db.add_all([WorkspaceUser(workspace_id=wid, user_id=owner, role="OWNER"),
                        WorkspaceUser(workspace_id=foreign, user_id=other, role="OWNER")])
            for did, workspace, uid, status in [(ready, wid, owner, "READY"), (pending, wid, owner, "OCR_RUNNING"),
                                                (foreign_doc, foreign, other, "READY")]:
                db.add(Document(id=did, workspace_id=workspace, created_by=uid, title="Labelled metadata fixture",
                                source="upload", doc_type="txt", status=status))
            await db.commit()
            service = StudyTransformationService(db)
            config = dict(artifact_type="summary", title="Original", instruction="Summarize source", source_text="Golden manual text.",
                          document_ids=[], model="synthetic-no-provider", count=8, output_language="en",
                          multiple_choice_count=None, essay_count=None, summary_level="standard")
            key = "to255-" + uuid4().hex
            first, created = await service.create_run(workspace_id=wid, user_id=owner, config=config, idempotency_key=key)
            first_id = first.id
            same, duplicated = await service.create_run(workspace_id=wid, user_id=owner, config=dict(config), idempotency_key=key)
            record("same_key_payload_same_job", created and not duplicated and same.id == first_id, ["STUDY-09"])
            for field, changed in [("instruction", "Different request"), ("count", 15), ("model", "other-model"),
                                   ("source_text", "Different source"), ("document_ids", [str(ready)]),
                                   ("artifact_type", "flashcards"), ("output_language", "vi")]:
                rejected = False
                try:
                    await service.create_run(workspace_id=wid, user_id=owner, config={**config, field: changed}, idempotency_key=key)
                except ValueError:
                    rejected = True
                await db.refresh(first)
                count = await db.scalar(select(func.count()).select_from(Job).where(Job.workspace_id == wid))
                record("same_key_changed_" + field + "_rejected", rejected and count == 1 and first.config_json == config, ["STUDY-09"])

            for name, ids in [("foreign", [str(foreign_doc)]), ("not_ready", [str(pending)]), ("missing", [str(uuid4())])]:
                rejected = False
                try:
                    await service.create_run(workspace_id=wid, user_id=owner, config={**config, "document_ids": ids}, idempotency_key=uuid4().hex)
                except ValueError:
                    rejected = True
                record("source_" + name + "_rejected", rejected, ["STUDY-03"])

            app = FastAPI()
            app.include_router(router)

            async def database():
                yield db

            app.dependency_overrides[get_db] = database
            app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=owner)
            dispatch = AsyncMock(side_effect=RuntimeError("Must not dispatch invalid input"))
            with patch.object(StudyTransformationService, "enqueue", dispatch):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                    payload = dict(config, workspace_id=str(wid), idempotency_key=uuid4().hex)
                    for name, overrides in [("count_low", {"count": 2}), ("count_high", {"count": 31}),
                                             ("mcq_low", {"multiple_choice_count": 0}), ("essay_high", {"essay_count": 31}),
                                             ("too_many_documents", {"document_ids": [str(uuid4()) for _ in range(101)]})]:
                        response = await client.post("/study/runs", json={**payload, **overrides})
                        record("schema_" + name, response.status_code == 422, ["STUDY-03", "STUDY-06"])
            record("invalid_schema_never_dispatches", dispatch.await_count == 0, ["STUDY-03", "STUDY-06"])
            for kind, count in [("quiz", 3), ("quiz", 30), ("flashcards", 3), ("flashcards", 30)]:
                method = "create_quiz" if kind == "quiz" else "create_flashcards"
                generated = SimpleNamespace()
                generator = AsyncMock(return_value=generated)
                with patch.object(StudyPracticeService, method, generator), patch.object(service, "_record_event", AsyncMock()):
                    await service._generate(SimpleNamespace(workspace_id=wid, created_by=owner), {**config, "artifact_type": kind, "count": count})
                record(f"generate_{kind}_{count}_forwarded", generator.await_args.kwargs["count"] == count, ["STUDY-06"], model_is_double=True)
            # Retained jobs are explicitly marked fixtures and never dispatched.
            record("no_delivery_and_single_original_job", await db.scalar(select(func.count()).select_from(Job).where(Job.workspace_id == wid)) == 1, ["STUDY-09"])
    except Exception as exc:
        error = type(exc).__name__
    finally:
        after = _source_fingerprint()
        await async_engine.dispose()
    result = dict(passed=error is None and all(c["passed"] for c in checks), error_type=error, checks=checks,
                  source_before=before, source_after=after, database="thedocai_acceptance_20261024_r1",
                  scope="Actual isolated DB/service and ASGI auth dependency fixture. Generator/broker doubles explicitly labelled; not UI, live Study generation, provider quota or production readiness.")
    (output / "probe.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=result["passed"], checks=len(checks), error_type=error)))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
