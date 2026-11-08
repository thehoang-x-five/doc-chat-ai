"""Owned isolated approval transaction/concurrency probes, without task delivery."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI
from sqlalchemy import delete, func, select

from app.api.deps import get_current_user, get_db
from app.api.v1.agent_runs import router
from app.db.models import AgentRun, Document, HumanApproval, Job, User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from app.services.agentic.contracts import (
    AgentStepPlan, Evidence, ExecutionContext, LearningActionCandidate,
    LearningActionType, LearningDecision, RunBudget, RunProvenance,
)
from app.services.agentic.persistence import AgentRunRepository
from app.services.study.study_transformation_service import StudyTransformationService
from evaluation.runner import _source_fingerprint


async def run(output):
    assert async_engine.url.database == "thedocai_acceptance_20261024_r1"
    output.mkdir(exist_ok=False)
    before = _source_fingerprint()
    checks, error, fixtures = [], None, []

    def record(name, passed, cases, **facts):
        checks.append(dict(name=name, passed=bool(passed), case_ids=cases, **facts))
        print(name + ": " + ("PASS" if passed else "FAIL"), flush=True)

    try:
        owner, member, outsider, wid, did = [uuid4() for _ in range(5)]
        async with AsyncSessionLocal() as db:
            db.add_all([User(id=i, email=f"approval-contract-{i}@example.com", full_name="Isolated fixture", password_hash="unusable") for i in (owner, member, outsider)])
            await db.flush()
            db.add(Workspace(id=wid, name="to255 approval sandbox", owner_id=owner))
            await db.flush()
            db.add_all([WorkspaceUser(workspace_id=wid, user_id=i, role=role) for i, role in ((owner, "OWNER"), (member, "VIEWER"))])
            db.add(Document(id=did, workspace_id=wid, created_by=owner, title="Metadata fixture", status="READY", source="upload", doc_type="txt"))
            await db.commit()

        async def seed():
            async with AsyncSessionLocal() as db:
                context = ExecutionContext(user_id=owner, workspace_id=wid, chat_mode="hybrid")
                plan = [AgentStepPlan(step_key="decide", sequence=1, agent="LearningDecisionAgent", objective="Fixture decision")]
                digest = hashlib.sha256(b"labelled-approval-fixture").hexdigest()
                provenance = RunProvenance(agent_versions={"coordinator": "fixture"}, prompt_versions={"draft": "fixture"},
                    prompt_hashes={"draft": digest}, tool_versions={"search": "v1"}, policy_version="fixture", retrieval_config_version="fixture",
                    retrieval_config_hash=digest, code_commit_sha="fixture", model_requested="synthetic-no-provider")
                repo = AgentRunRepository(db)
                await repo.create_run(context=context, goal="Isolated approval transaction", plan=plan, budget=RunBudget(), provenance=provenance, trace_id=uuid4().hex[:12])
                step, _ = await repo.start_step(context.run_id, plan[0])
                evidence = Evidence(source_type="document", document_id=did, excerpt="Labelled source", retrieval_score=0.9,
                    content_hash=digest, access_scope=f"workspace:{wid}", tool_name="fixture", tool_version="v1")
                await repo.persist_evidence(context.run_id, step.id, [evidence])
                decision = LearningDecision(primary_action=LearningActionCandidate(action_type=LearningActionType.CREATE_STUDY_PLAN,
                    title="Fixture plan", concept_key="fixture", priority_score=0.8, expected_benefit=0.5,
                    estimated_minutes=20, rationale_summary="Synthetic constraints, not learner data", evidence_ids=[evidence.id], approval_required=True),
                    confidence=0.8, rationale_summary="Synthetic constraints", profile_confidence=0.8, algorithm_version="fixture", approval_required=True)
                events = await repo.record_learning_decision(context.run_id, step.id, context, decision)
                approval_id = events[-1].payload["approval_id"]
                await repo.complete_run(context.run_id, status="completed", answer_summary="Fixture not generated", evidence_count=1, usage={})
                fixtures.append({"run_id": str(context.run_id), "approval_id": str(approval_id)})
                return context.run_id, approval_id

        actor = owner
        app = FastAPI()
        app.include_router(router)

        async def database():
            async with AsyncSessionLocal() as db:
                yield db

        app.dependency_overrides[get_db] = database
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=actor)
        dispatcher = AsyncMock(return_value=1)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client, \
                AsyncSessionLocal() as inspect_db:
            with patch.object(StudyTransformationService, "dispatch_pending", dispatcher):
                rid, aid = await seed()
                route = f"/agent-runs/{rid}/approvals/{aid}"
                before_count = await inspect_db.scalar(select(func.count()).select_from(Job).where(Job.workspace_id == wid))
                record("no_job_before_approve", before_count == 0, ["APPROVAL-04"])
                for who, label in ((member, "other_member"), (outsider, "outsider")):
                    actor = who
                    response = await client.post(route, json={"action": "approve"})
                    record("deny_" + label, response.status_code == 404, ["APPROVAL-07"])
                actor = owner
                responses = await asyncio.gather(*(client.post(route, json={"action": "approve"}) for _ in range(2)))
                ids = [r.json().get("execution_job_id") for r in responses]
                record("parallel_approval_one_job_id", all(r.status_code == 200 for r in responses) and len(set(ids)) == 1 and ids[0] is not None, ["APPROVAL-04", "APPROVAL-05"])
                inspect_db.expire_all()
                jobs = list(await inspect_db.scalars(select(Job).where(Job.workspace_id == wid)))
                record("single_job_snapshot_and_dispatch", len(jobs) == 1 and jobs[0].created_by == owner
                    and jobs[0].config_json.get("model") == "synthetic-no-provider"
                    and jobs[0].config_json.get("document_ids") == [str(did)] and dispatcher.await_count == 1, ["APPROVAL-04", "APPROVAL-05"])
                replay = await client.post(route, json={"action": "approve"})
                record("retry_returns_same_job", replay.status_code == 200 and replay.json().get("execution_job_id") == ids[0]
                       and dispatcher.await_count == 1, ["APPROVAL-05"])
                conflict = await client.post(route, json={"action": "reject"})
                record("resolved_cannot_reverse_action", conflict.status_code == 409, ["APPROVAL-06"])
                reject_rid, reject_aid = await seed()
                reject_route = f"/agent-runs/{reject_rid}/approvals/{reject_aid}"
                rejected = await client.post(reject_route, json={"action": "reject"})
                again = await client.post(reject_route, json={"action": "approve"})
                record("reject_has_no_job_and_no_later_approve", rejected.status_code == 200 and rejected.json().get("execution_job_id") is None
                    and again.status_code == 409 and dispatcher.await_count == 1, ["APPROVAL-06"])
                missing_rid, missing_aid = await seed()
                async with AsyncSessionLocal() as db:
                    await db.execute(delete(WorkspaceUser).where(WorkspaceUser.workspace_id == wid, WorkspaceUser.user_id == owner))
                    await db.commit()
                denied = await client.post(f"/agent-runs/{missing_rid}/approvals/{missing_aid}", json={"action": "approve"})
                record("revoked_membership_denies_approve", denied.status_code == 404 and dispatcher.await_count == 1, ["APPROVAL-07"])
                async with AsyncSessionLocal() as db:
                    db.add(WorkspaceUser(workspace_id=wid, user_id=owner, role="OWNER"))
                    document = await db.get(Document, did)
                    document.status = "DELETED"
                    await db.commit()
                denied = await client.post(f"/agent-runs/{missing_rid}/approvals/{missing_aid}", json={"action": "approve"})
                record("removed_source_denies_without_publishing_approval", denied.status_code == 422 and dispatcher.await_count == 1, ["APPROVAL-07", "APPROVAL-08"])
                async with AsyncSessionLocal() as db:
                    item = await db.get(HumanApproval, UUID(str(missing_aid)))
                    count = await db.scalar(select(func.count()).select_from(Job).where(Job.workspace_id == wid))
                    record("denied_approval_transaction_unchanged", item.status == "pending" and count == 1, ["APPROVAL-07"])
    except Exception as exc:
        error = type(exc).__name__
    finally:
        after = _source_fingerprint()
        await async_engine.dispose()
    result = dict(passed=error is None and all(c["passed"] for c in checks), error_type=error, checks=checks, fixtures=fixtures,
        source_before=before, source_after=after, database="thedocai_acceptance_20261024_r1",
        scope="ASGI real DB transactions/independent sessions and explicit authenticated actor fixtures. Bounded dispatcher double prevents delivery. Not generated output, browser, expiry scheduler, worker kill/restart or source-version snapshot completeness.")
    (output / "probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=result["passed"], checks=len(checks), error_type=error)))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
