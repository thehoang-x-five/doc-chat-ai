"""One bounded live personalized decision after actual synthetic browser practice."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import select

from app.db.models import AgentDecision, AgentEvidence, AgentRun, HumanApproval, StudyRecommendation
from app.db.session import AsyncSessionLocal, async_engine
from app.services.agentic.contracts import LearningDecision
from evaluation.runner import _source_fingerprint
from evaluation.upload_chat_e2e import _auth, _run_chat_case


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    reviewed = json.loads(Path(args.record_review).read_text())
    assert reviewed["passed"] and reviewed["source_before"] == reviewed["source_after"]
    profile = reviewed["profile"]
    uid, wid = UUID(profile["user_id"]), profile["workspace_id"]
    case = {"id": "synthetic_learning_next_action", "prompt": "Based on my quiz progress, what should I learn next in 5 minutes?",
            "document_ids": [], "execution_mode": "multi_agent", "expect_agent": True, "expect_citations": True}
    before = _source_fingerprint()
    (out / "manifest.json").write_text(json.dumps({"case": case, "user_id": str(uid), "workspace_id": wid,
        "budget": {"chat_requests": 1, "concurrency": 1, "timeout_seconds": 260},
        "expected": {"primary_minutes_max": 5, "source_observations": len(profile["signals"])},
        "scope": "One actual Agent request after synthetic browser submissions. Not real learners, expert utility or an independent scientific benchmark."}, indent=2) + "\n")
    result, error, checks = None, None, []
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(260, connect=20), trust_env=False) as client:
            result = await _run_chat_case(client, base_url="http://127.0.0.1:8000", headers={"Authorization": "Bearer " + await _auth(uid)},
                                          workspace_id=wid, user_id=uid, case=case)
        metadata = result["metadata"]
        decision = LearningDecision.model_validate(metadata["learning_decision"])
        action = decision.primary_action
        run_id = UUID(metadata["agent_run_id"])
        async with AsyncSessionLocal() as db:
            run_row = await db.get(AgentRun, run_id)
            evidence = list((await db.scalars(select(AgentEvidence).where(AgentEvidence.run_id == run_id))).all())
            recommendations = list((await db.scalars(select(StudyRecommendation).where(StudyRecommendation.run_id == run_id))).all())
            decisions = list((await db.scalars(select(AgentDecision).where(
                AgentDecision.run_id == run_id, AgentDecision.decision_type == "learning_recommendation"))).all())
            approvals = list((await db.scalars(select(HumanApproval).where(HumanApproval.run_id == run_id))).all())
            evidence_ids = {row.id for row in evidence}
            checks = [
                {"name": "completed_not_refused", "passed": metadata["agent_status"] == "completed"},
                {"name": "preserves_profile_confidence", "passed": decision.profile_confidence == profile["profile_confidence"]},
                {"name": "low_confidence_diagnoses_instead_of_personalizing", "passed":
                    decision.profile_confidence < 0.4 and action.action_type.value == "diagnostic_quiz"},
                {"name": "respects_five_minute_request", "passed": 1 <= action.estimated_minutes <= 5},
                {"name": "observation_evidence_mapped_to_run", "passed": bool(action.evidence_ids) and set(action.evidence_ids) <= evidence_ids},
                {"name": "one_persisted_recommendation_and_decision", "passed": len(recommendations) == len(decisions) == 1},
                {"name": "run_owner_and_workspace_unchanged", "passed": run_row.user_id == uid and str(run_row.workspace_id) == wid},
                {"name": "read_only_advice_needs_no_approval", "passed": not decision.approval_required and not approvals},
            ]
            if len(recommendations) == len(decisions) == 1:
                saved = recommendations[0]
                checks.append({"name": "saved_decision_matches_public_output", "passed":
                    saved.user_id == uid and str(saved.workspace_id) == wid
                    and saved.decision_id == decisions[0].id
                    and saved.action_type == action.action_type.value
                    and saved.estimated_minutes == action.estimated_minutes
                    and set(saved.evidence_ids) == set(action.evidence_ids)
                    and saved.algorithm_version == decision.algorithm_version})
    except Exception as exc:
        error = type(exc).__name__
    finally:
        receipt = {"result": result, "error_type": error, "source_before": before, "source_after": _source_fingerprint(),
                   "protocol_passed": error is None and result is not None and result["passed"],
                   "checks": checks, "decision_contract_passed": bool(checks) and all(row["passed"] for row in checks),
                   "semantic_decision_review_completed": False}
        (out / "summary.json").write_text(json.dumps(receipt, indent=2) + "\n")
        await async_engine.dispose()
    return receipt["protocol_passed"] and receipt["decision_contract_passed"] and before == receipt["source_after"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-review", required=True)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
