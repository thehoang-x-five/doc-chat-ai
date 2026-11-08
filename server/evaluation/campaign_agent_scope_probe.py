"""Live Agent trace/approval ACL with labelled repository-created fixtures."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import func, select

from app.db.models import AgentDecision, HumanApproval, Job, StudyRecommendation, WorkflowOutbox
from app.db.session import AsyncSessionLocal, async_engine
from app.services.agentic.contracts import (
    AgentStepPlan, ExecutionContext, LearningActionCandidate, LearningActionType,
    LearningDecision, RunBudget, RunProvenance,
)
from app.services.agentic.persistence import AgentRunRepository
from evaluation.product_acceptance_round import AcceptanceProbe, write_json
from evaluation.runner import _source_fingerprint


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    fixtures, error = {"repository_seeded_not_generated": True, "provider_call_budget": 0}, None
    try:
        for actor in ("UO", "UE", "UV", "UX"):
            await probe.account(actor)
        wid = await probe.workspace("UO", "final-agent-scope-" + out.name)
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/members",
                body={"email": probe.accounts[actor]["email"], "role": role})
            if code != 201:
                raise RuntimeError("Owned member setup unavailable")
        code, conversation = await probe.request("UE", "POST", f"/chat/workspaces/{wid}/conversations", body={"title": "Labelled Agent ACL fixture"})
        if code != 201:
            raise RuntimeError("Owned conversation setup unavailable")
        context = ExecutionContext(user_id=UUID(probe.accounts["UE"]["id"]), workspace_id=UUID(wid), conversation_id=UUID(conversation["id"]), chat_mode="hybrid")
        digest = hashlib.sha256(b"Labelled scope fixture, not inference").hexdigest()
        plan = [AgentStepPlan(step_key="decide", sequence=1, agent="LearningDecisionAgent", objective="Labelled scope fixture, not inference")]
        async with AsyncSessionLocal() as db:
            repository = AgentRunRepository(db)
            await repository.create_run(context=context, goal="Labelled scope fixture, not inference", plan=plan,
                budget=RunBudget(), trace_id="acceptance-scope-" + out.name,
                provenance=RunProvenance(agent_versions={"decision": "acceptance-fixture"}, prompt_versions={"draft": "not-called"},
                    prompt_hashes={"draft": digest}, tool_versions={"rank": "not-called"}, policy_version="acceptance-fixture",
                    retrieval_config_version="not-called", retrieval_config_hash=digest, code_commit_sha="acceptance-fixture"))
            step, _ = await repository.start_step(context.run_id, plan[0])
            decision = LearningDecision(primary_action=LearningActionCandidate(action_type=LearningActionType.CREATE_STUDY_PLAN,
                title="Labelled approval isolation fixture", concept_key="alfa-fixture", priority_score=.5, expected_benefit=.5,
                estimated_minutes=5, rationale_summary="Fixture only, not an educational recommendation", evidence_ids=[uuid4()], approval_required=True),
                confidence=.5, profile_confidence=.5, rationale_summary="Fixture only", algorithm_version="acceptance-fixture", approval_required=True)
            events = await repository.record_learning_decision(context.run_id, step.id, context, decision)
            approval_id = events[-1].payload["approval_id"]
            await repository.complete_run(context.run_id, status="completed", answer_summary="Labelled fixture only", evidence_count=0, usage={})
        run_id = str(context.run_id)
        fixtures.update(workspace_id=wid, run_id=run_id, approval_id=approval_id, owner_actor="UE", conversation_id=conversation["id"],
            user_ids={actor: value["id"] for actor, value in probe.accounts.items()}, deliberately_synthetic_evidence_reference=True)
        for actor in ("UE", "UO", "UV", "UX", None):
            for suffix in ("", "/steps", "/events", "/decisions", "/recommendations", "/approvals"):
                code, payload = await probe.request(actor, "GET", f"/agent-runs/{run_id}{suffix}")
                expected = code == 200 if actor == "UE" else code == (401 if actor is None else 404)
                probe.record(f"trace_read_{actor}_{suffix or 'run'}", ["AGENT-18", "ACL-14"], expected, http_status=code)
                if actor == "UE" and suffix == "/events":
                    ids = [row["sequence"] for row in payload.get("items", [])]
                    probe.record("trace_events_monotonic", ["AGENT-10"], bool(ids) and ids == sorted(set(ids)))
        for actor in ("UO", "UV", "UX", None):
            code, _ = await probe.request(actor, "POST", f"/agent-runs/{run_id}/approvals/{approval_id}", body={"action": "reject"})
            probe.record(f"approval_foreign_reject_denied_{actor}", ["APPROVAL-07"], code == (401 if actor is None else 404), http_status=code)
        code, _ = await probe.request("UO", "DELETE", f"/workspaces/{wid}/members/{probe.accounts['UE']['id']}")
        if code != 200:
            raise RuntimeError("Owned revocation setup failed")
        for suffix in ("", "/steps", "/events", "/decisions", "/recommendations", "/approvals"):
            code, _ = await probe.request("UE", "GET", f"/agent-runs/{run_id}{suffix}")
            probe.record("revoked_run_owner_read_" + (suffix or "run"), ["AGENT-18", "ACL-09"], code == 404, http_status=code)
        code, _ = await probe.request("UE", "POST", f"/agent-runs/{run_id}/approvals/{approval_id}", body={"action": "reject"})
        async with AsyncSessionLocal() as db:
            approval = await db.get(HumanApproval, UUID(approval_id))
            pending = approval.status == "pending" and approval.execution_job_id is None
        probe.record("revoked_owner_approval_keeps_pending", ["APPROVAL-07"], code == 404 and pending)
        code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/members", body={"email": probe.accounts["UE"]["email"], "role": "VIEWER"})
        if code != 201:
            raise RuntimeError("Owned membership restoration failed")
        for repeat in range(2):
            code, payload = await probe.request("UE", "POST", f"/agent-runs/{run_id}/approvals/{approval_id}", body={"action": "reject"})
            probe.record(f"owner_reject_idempotent_{repeat}", ["APPROVAL-06"], code == 200 and payload.get("status") == "rejected" and payload.get("execution_job_id") is None)
        code, _ = await probe.request("UE", "POST", f"/agent-runs/{run_id}/approvals/{approval_id}", body={"action": "approve"})
        async with AsyncSessionLocal() as db:
            job_count = await db.scalar(select(func.count()).select_from(Job).where(Job.idempotency_key == f"agent-approval:{approval_id}"))
            recommendation = await db.scalar(select(StudyRecommendation).where(StudyRecommendation.run_id == context.run_id))
            db_decision = await db.get(AgentDecision, recommendation.decision_id)
            resolution_count = await db.scalar(select(func.count()).select_from(WorkflowOutbox).where(WorkflowOutbox.run_id == context.run_id, WorkflowOutbox.event_type == "approval_resolved"))
        probe.record("reject_then_approve_conflict_no_job", ["APPROVAL-06"], code == 409 and job_count == 0
            and recommendation.status == db_decision.status == "rejected" and resolution_count == 1)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        await probe.client.aclose()
        after = _source_fingerprint()
        result = {"checks": probe.results, "error_type": error, "fixture": fixtures,
            "source_before": before, "source_after": after,
            "scope": "Live owner/member/outsider/anonymous/revoked-owner API boundaries. Run/decision/approval explicitly repository seeded, no verified model output or educational utility claim; no approval execution job created.",
            "passed": error is None and before == after and all(row["status"] == "PASS" for row in probe.results)}
        serialized = json.dumps(result)
        if any(secret in serialized for secret in probe.secret_values):
            raise RuntimeError("Secret output guard")
        write_json(out / "api.json", result)
        await async_engine.dispose()
        print(json.dumps({"checks": len(probe.results), "error_type": error, "passed": result["passed"]}))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
