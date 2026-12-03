"""Offline synthetic replay and measured local LLM controls, with separate result files."""
import ast
import asyncio
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import inspect
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

import mixed_campaign as campaign


def offline():
    import numpy as np
    from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
    from app.services.learner.profile_service import LearnerProfileService
    from app.services.learner.decision_engine import LearningDecisionEngine
    from app.services.agentic.contracts import LearnerProfile
    rng = np.random.default_rng(20261201)
    output = campaign.OUT / "synthetic_learner"
    output.mkdir(exist_ok=True)
    protocol = {"seed": 20261201, "learners_per_regime": 200, "events_per_learner": 40,
                "regimes": ["stationary", "gradual_gain", "sudden_drift"], "concepts": 4,
                "data_origin": "synthetic_Bernoulli_responses", "human_participants": 0,
                "initial_probability": "Uniform(0.15,0.85)",
                "gradual_gain": "Add 0.01*event_index to each concept response probability, clip at 0.95",
                "sudden_drift": "From event 20 use 1-initial_probability, clip [0.05,0.95]",
                "methods": ["constant_0.5", "raw_mean", "product_beta", "ema_0.35", "last_response"],
                "unit": "next answer per concept; separate from quiz-level product observations",
                "prediction_order": "predict first, reveal response and update history second",
                "interpretation": "Sensitivity to generator assumptions; no human learning benefit measured"}
    protocol_path = output / "protocol_before_simulation.json"
    if protocol_path.exists():
        raise RuntimeError("SYNTHETIC_REPLAY_ALREADY_STARTED")
    protocol_path.write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    rows = []
    for regime in protocol["regimes"]:
        for person in range(protocol["learners_per_regime"]):
            probabilities = rng.uniform(.15, .85, 4)
            histories = defaultdict(list)
            for event in range(40):
                concept = int(rng.integers(0, 4))
                history = histories[concept]
                mean = float(np.mean(history)) if history else .5
                ema = .5
                for observed in history:
                    ema = .35*observed + .65*ema
                p = float(probabilities[concept])
                if regime == "gradual_gain":
                    p = min(.95, p+.01*event)
                if regime == "sudden_drift" and event >= 20:
                    p = 1-p
                predictions = {"constant_0.5": .5, "raw_mean": mean,
                    "product_beta": LearnerProfileService.estimate_mastery(mean, len(history)),
                    "ema_0.35": ema, "last_response": history[-1] if history else .5}
                answer = int(rng.random() < p)
                rows.append({"regime": regime, "synthetic_learner": person, "event": event,
                             "concept": concept, "history_count": len(history), "latent_p": p,
                             "response": answer, **predictions})
                history.append(answer)
    with (output / "raw_predictions.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    summary = []
    for regime in protocol["regimes"]:
        subset = [r for r in rows if r["regime"] == regime]
        y = np.asarray([r["response"] for r in subset])
        for method in protocol["methods"]:
            p = np.clip([r[method] for r in subset], 1e-6, 1-1e-6)
            summary.append({"regime": regime, "method": method, "events": len(subset),
                            "auc": float(roc_auc_score(y, p)), "brier": float(brier_score_loss(y, p)),
                            "log_loss": float(log_loss(y, p)), "latent_mae": float(np.mean(np.abs(p-[r["latent_p"] for r in subset])))})
    (output / "summary.json").write_text(json.dumps({"data_origin": "simulation", "human_participants": 0, "rows": len(rows), "metrics": summary}, indent=2), encoding="utf-8")
    cases = json.loads((campaign.HERE / "policy_cases.json").read_text())
    ranker = LearningDecisionEngine()
    results = []
    for case in cases:
        profile = LearnerProfile.model_validate(case["profile"])
        decision = ranker.rank(profile, goal=case["goal"], as_of=datetime(2026, 10, 23, tzinfo=timezone.utc))
        action = decision.primary_action
        checks = {"action": action.action_type.value == case["expected_action"],
                  "topic": action.concept_key == case["expected_concept"],
                  "time": action.estimated_minutes <= case["maximum_minutes"],
                  "approval": not case["approval_required"] or action.approval_required}
        results.append({"case_id": case["id"], "checks": checks, "passed": all(checks.values()), "action": action.model_dump(mode="json")})
    campaign.write("offline_policy.json", {"evaluation_type": "software_check_on_synthetic_development_scenarios", "ranker_version": ranker.version, "total": len(results), "passed": sum(r["passed"] for r in results), "results": results})
    campaign.progress("offline", synthetic_events=len(rows), policy_passed=sum(r["passed"] for r in results), policy_total=len(results))


async def policy():
    import evaluation.learning_decision_benchmark as helper
    from app.services.infrastructure.ai_providers.manager import AIProviderManager
    # Same prompts/parser as the previous control; CPU inference gets a declared 600s timeout.
    tree = ast.parse(inspect.getsource(helper.llm_action))
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "timeout" and isinstance(node.value, ast.Constant) and node.value.value == 35:
            node.value = ast.Constant(value=600)
    namespace = dict(helper.__dict__)
    exec(compile(ast.fix_missing_locations(tree), "<local-control-timeout-adaptation>", "exec"), namespace)
    cases = json.loads((campaign.HERE / "policy_cases.json").read_text())
    campaign.write("local_policy_protocol.json", {"timeout_seconds": 600, "original_timeout_seconds": 35,
        "model": campaign.MODEL["local"], "prompts_unchanged": True, "parser_unchanged": True,
        "cases_sha256": campaign.digest(cases), "schema": "local-policy-control:v1", "automatic_retry": False})
    async def completion(_manager, messages, **kwargs):
        return await campaign.local(messages, **kwargs)
    done = {r["key"] for r in campaign.existing("policy_llm.jsonl")}
    started_keys = {r["key"] for r in campaign.existing("attempts.jsonl") if r.get("phase") == "policy_local"}
    with patch.object(AIProviderManager, "generate_completion", completion):
        for case in cases:
            key = "policy:"+case["id"]
            if key in done or key in started_keys:
                continue
            campaign.CURRENT["key"] = key
            campaign.append("attempts.jsonl", {"phase": "policy_local", "key": key})
            started = time.monotonic()
            row = {"key": key, "model": campaign.MODEL["local"], "evaluation_type": "synthetic_constraint_control"}
            try:
                action, _ = await namespace["llm_action"](case, campaign.MODEL["local"], campaign.OWNER)
                checks = {"action": action["action_type"] == case["expected_action"],
                          "topic": action.get("concept_key") == case["expected_concept"],
                          "time": action["estimated_minutes"] <= case["maximum_minutes"],
                          "approval": not case["approval_required"] or action["approval_required"]}
                row.update(status="valid", action=action, checks=checks, passed=all(checks.values()))
            except Exception as exc:
                row.update(status="error", error_type=type(exc).__name__, passed=False)
            row["wall_seconds"] = time.monotonic()-started
            campaign.append("policy_llm.jsonl", row)
            campaign.progress("policy_local", completed=len(campaign.existing("policy_llm.jsonl")), planned=len(cases), latest_status=row["status"])


if __name__ == "__main__":
    source_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    campaign.write("local_components_source.json", {"sha256": source_hash, "model": campaign.MODEL["local"]})
    if sys.argv[1] == "offline":
        offline()
    elif sys.argv[1] == "policy":
        asyncio.run(policy())
    else:
        raise ValueError("Unsupported phase")
