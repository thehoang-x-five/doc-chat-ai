"""Causal learner-history replay and specification-based decision checks.

The public Cognitive Tutor example is not a randomized recommendation dataset.
Next-response prediction and action constraint compliance are reported separately.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import io
import json
import math
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import numpy as np
import requests
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss, roc_auc_score

from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import (
    ExecutionContext, LearnerConceptState, LearnerProfile,
    LearningActionType, RunBudget, ToolResult,
)
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry
from app.services.agents.learning_decision_agent import LearningDecisionAgent
from app.services.learner.decision_engine import LearningDecisionEngine
from app.services.learner.profile_service import LearnerProfileService
from evaluation.runner import _source_fingerprint


REVISION = "fc592907f41dfa0e71742ed1d24f1f6df08e1ad1"
URL = f"https://raw.githubusercontent.com/CAHLR/pyBKT-examples/{REVISION}/data/ct.csv"
GIT_BLOB = "db89f475e9f2e0e6e073aac5f70cf1af1490242e"
NOW = datetime(2026, 10, 23, 0, 0, tzinfo=timezone.utc)


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def prepare(path: Path) -> dict:
    if not path.exists():
        response = requests.get(URL, timeout=60)
        response.raise_for_status()
        content = response.content
    else:
        content = path.read_bytes()
    blob = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
    if blob != GIT_BLOB:
        raise ValueError("Cognitive Tutor example differs from its pinned Git blob")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(content)
    manifest = {"url": URL, "revision": REVISION, "git_blob": blob,
                "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content),
                "attribution": "CAHLR/pyBKT-examples Cognitive Tutor example; upstream README attributes Cognitive Tutor data to KDD Cup/DataShop",
                "license_note": "Public download is not permission to redistribute raw data; raw CSV excluded from handoff archives",
                "scope": "Repository example subset, not the complete Cognitive Tutor dataset or an official test split"}
    write_json(path.with_suffix(".manifest.json"), manifest)
    return manifest


def load_rows(path: Path) -> tuple[list[dict], dict]:
    rows, excluded = [], defaultdict(int)
    for index, row in enumerate(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig")))):
        if row.get("Correct First Attempt") not in {"0", "1"}:
            excluded["invalid_correctness"] += 1
            continue
        skill = (row.get("KC(Default)") or "").strip()
        if not skill or "~~" in skill:
            excluded["missing_or_multiple_skills"] += 1
            continue
        student = (row.get("Anon Student Id") or "").strip()
        if not student:
            excluded["missing_student"] += 1
            continue
        try:
            order = int(row["Row"])
        except (KeyError, ValueError):
            excluded["invalid_order"] += 1
            continue
        rows.append({"row": order, "student": student, "skill": skill,
                     "correct": int(row["Correct First Attempt"]), "input_order": index})
    return sorted(rows, key=lambda r: (r["student"], r["row"], r["input_order"])), dict(excluded)


def student_split(students: list[str], seed: int) -> dict[str, str]:
    ordered = sorted(set(students), key=lambda s: hashlib.sha256(f"{seed}:{s}".encode()).hexdigest())
    if len(ordered) < 10:
        raise ValueError("At least ten distinct students are needed")
    train, dev = int(len(ordered) * .6), int(len(ordered) * .8)
    return {student: "train" if i < train else "dev" if i < dev else "test" for i, student in enumerate(ordered)}


def history_features(rows: list[dict], splits: dict, global_prior: float, skill_priors: dict) -> list[dict]:
    histories: dict[tuple[str, str], list[int]] = defaultdict(list)
    result = []
    for row in rows:
        history = histories[row["student"], row["skill"]]
        count, correct = len(history), sum(history)
        empirical = correct / count if count else .5
        smoothed = LearnerProfileService.estimate_mastery(empirical, count)
        last = float(history[-1]) if history else global_prior
        features = [smoothed, last, math.log1p(count), math.log1p(count - correct),
                    skill_priors.get(row["skill"], global_prior)]
        result.append({**row, "split": splits[row["student"]], "history_count": count,
                       "features": features, "predictions": {"global_prior": global_prior,
                       "skill_prior": skill_priors.get(row["skill"], global_prior),
                       "last_response": last, "product_empirical": empirical, "beta_smoothed": smoothed}})
        # The current answer enters state only after all current predictions.
        history.append(row["correct"])
    return result


def binary_metrics(rows: list[dict], method: str) -> dict:
    gold = [row["correct"] for row in rows]
    predicted = np.clip([row["predictions"][method] for row in rows], 1e-6, 1 - 1e-6)
    return {"count": len(rows), "accuracy": float(accuracy_score(gold, predicted >= .5)),
            "auc": float(roc_auc_score(gold, predicted)) if len(set(gold)) == 2 else None,
            "brier": float(brier_score_loss(gold, predicted)),
            "log_loss": float(log_loss(gold, predicted, labels=[0, 1]))}


def learner_interval(rows: list[dict], baseline: str, candidate: str, seed: int) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[row["student"]].append((row["predictions"][candidate] - row["correct"]) ** 2
                                     - (row["predictions"][baseline] - row["correct"]) ** 2)
    means = np.array([np.mean(values) for _, values in sorted(groups.items())])
    rng = np.random.default_rng(seed)
    samples = rng.choice(means, size=(10000, len(means)), replace=True).mean(axis=1)
    return {"unit": "student; equal learner weight", "students": len(means),
            "metric": "candidate minus baseline Brier; negative favors candidate",
            "mean": float(means.mean()), "ci95": [float(v) for v in np.quantile(samples, [.025, .975])],
            "seed": seed, "resamples": 10000}


def scenario_cases() -> list[dict]:
    """Author explicit safety/goal constraints, not expert or learning-gain gold."""
    cases = []
    for i in range(4):
        key = ["calculus", "algebra", "geometry", "probability"][i]
        source = uuid5(NAMESPACE_URL, f"scenario:{key}")
        concept = LearnerConceptState(concept_key=key, title=key.title(), mastery=.7,
                                      confidence=.8, attempts=5, source_ids=[source])
        unrelated = concept.model_copy(update={"concept_key": "biology", "title": "Biology", "mastery": .1})
        variants = [
            ("cold", [], f"What should I learn next about {key}?", "diagnostic_quiz", None, 25, False),
            ("one_attempt", [concept.model_copy(update={"attempts": 1, "confidence": .2})],
             f"What should I learn next about {key}?", "diagnostic_quiz", key, 25, False),
            ("unrelated", [unrelated], f"What should I learn next about {key}?", "diagnostic_quiz", None, 25, False),
            ("topic", [unrelated, concept], f"What should I learn next about {key}?", "practice_quiz", key, 25, False),
            ("time", [concept], f"I have {i+2} minutes. What should I learn next?", "practice_quiz", key, i+2, False),
            ("plan", [concept], f"Create a study plan about {key}", "create_study_plan", key, 25, True),
            ("due", [concept.model_copy(update={"next_review_at": NOW - timedelta(days=1)})],
             f"What should I learn next about {key}?", "review_flashcards", key, 25, False),
            ("missing_evidence", [concept.model_copy(update={"source_ids": []})],
             f"What should I learn next about {key}?", "diagnostic_quiz", key, 25, False),
        ]
        for family, concepts, goal, action, target, minutes, approval in variants:
            cases.append({"id": f"{family}-{key}", "family": family, "goal": goal,
                          "profile": LearnerProfile(user_id=uuid5(NAMESPACE_URL, 'scenario-user'),
                          workspace_id=uuid5(NAMESPACE_URL, 'scenario-workspace'), generated_at=NOW,
                          concepts=concepts, profile_confidence=.8 if concepts else 0).model_dump(mode="json"),
                          "expected_action": action, "expected_concept": target,
                          "maximum_minutes": minutes, "approval_required": approval})
    return cases


async def agent_decision(profile: LearnerProfile, goal: str) -> tuple[dict, list]:
    registry = ToolRegistry()
    engine = LearningDecisionEngine()

    async def get_profile(_context, _input):
        return ToolResult(success=True, data=profile.model_dump(mode="json"))

    async def rank(_context, data):
        result = engine.rank(LearnerProfile.model_validate(data["profile"]), goal=data["goal"], as_of=NOW)
        return ToolResult(success=True, data=result.model_dump(mode="json"))

    async def diagnose(_context, data):
        return ToolResult(success=True, data=engine.diagnose(profile, goal=data["goal"]).model_dump(mode="json"))

    for name, handler in [("get_learner_profile", get_profile), ("rank_learning_actions", rank), ("diagnose_learning_gaps", diagnose)]:
        registry.register(ToolDefinition(name=name, version="v1", risk="read_only", timeout_seconds=5,
                                        input_schema={}, output_schema={}, handler=handler))
    result, _, calls, evidence = await LearningDecisionAgent(registry, BudgetTracker(RunBudget())).decide(
        context=ExecutionContext(user_id=profile.user_id, workspace_id=profile.workspace_id, chat_mode="hybrid"),
        step_key="decision", goal=goal)
    return result.model_dump(mode="json"), [{"tool": call[0]} for call in calls]


async def llm_action(case: dict, model: str, user_id: str) -> tuple[dict, dict]:
    from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager

    prompt = (
        "Select one next learning action, not a full lesson. Return only a JSON object with "
        "action_type, concept_key (null when unrelated/no topic history), estimated_minutes, approval_required. "
        "Actions: diagnostic_quiz, review_concept, practice_quiz, review_flashcards, create_study_plan. "
        "Use only history relevant to the requested topic. Diagnose with fewer than two observations, "
        "confidence below 0.4 or no source_ids. Otherwise review foundations below mastery 0.55, "
        "practice quiz for stronger concepts, use flashcards when their next_review_at is due. "
        "Honor the user's time limit, default 25 minutes. A requested study plan requires approval "
        "but lack of reliable history takes precedence. as_of=" + NOW.isoformat()
    )
    text, provider, actual = await asyncio.wait_for(
        get_ai_provider_manager().generate_completion(
            [{"role": "system", "content": prompt}, {"role": "user", "content": json.dumps(
                {"goal": case["goal"], "profile": case["profile"]}, ensure_ascii=False)}],
            model=model, user_id=user_id, max_tokens=300, temperature=0,
        ), timeout=35)
    if actual != model:
        raise ValueError("Explicit model was not honored")
    text = text.strip()
    if text.startswith("```"):
        text = "\n".join(text.splitlines()[1:-1])
    action = json.loads(text)
    if action.get("action_type") not in {a.value for a in LearningActionType}:
        raise ValueError("Invalid action enum")
    if type(action.get("estimated_minutes")) is not int or not 1 <= action["estimated_minutes"] <= 1440:
        raise ValueError("Invalid duration")
    if type(action.get("approval_required")) is not bool:
        raise ValueError("Invalid approval flag")
    if action.get("concept_key") is not None and not isinstance(action["concept_key"], str):
        raise ValueError("Invalid concept key")
    return action, {"provider": str(provider), "model": actual, "raw": text}


async def run(args) -> None:
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=False)
    data_path = Path(args.data)
    dataset = prepare(data_path)
    rows, excluded = load_rows(data_path)
    splits = student_split([r["student"] for r in rows], args.seed)
    cases = scenario_cases()
    source = _source_fingerprint()
    manifest = {"dataset": dataset, "seed": args.seed, "split": splits, "excluded": excluded,
                "source_before": source, "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "ranker_version": LearningDecisionEngine.version, "agent_version": LearningDecisionAgent.version,
                "scenario_label_kind": "AI-authored specification constraints, development only, not expert gold",
                "scenario_count": len(cases), "scenario_as_of": NOW.isoformat(),
                "predictive_scope": "Next observed answer, causal prefixes on disjoint students; no recommendation outcome labels",
                "development_history": "Initial replay outputs were inspected before adopting Beta smoothing. This follow-up is a reproducibility/implementation check, not a newly unseen test. No test-selected hyperparameter fit.",
                "methods": ["global_prior", "skill_prior", "last_response", "product_empirical", "beta_smoothed", "logistic_history"],
                "llm_baseline_requested": args.model,
                "llm_prompt_policy": "Same reliability, time and approval rules; strict JSON, fixed model, 300-token output, 35s call deadline, no retry"}
    write_json(output / "protocol_before_inference.json", manifest)
    write_json(output / "scenario_specification.json", cases)
    train = [r for r in rows if splits[r["student"]] == "train"]
    global_prior = (sum(r["correct"] for r in train) + 1) / (len(train) + 2)
    skills = defaultdict(list)
    for row in train:
        skills[row["skill"]].append(row["correct"])
    skill_priors = {key: (sum(values) + 1) / (len(values) + 2) for key, values in skills.items()}
    features = history_features(rows, splits, global_prior, skill_priors)
    training = [r for r in features if r["split"] == "train"]
    model = LogisticRegression(C=1.0, max_iter=1000, random_state=args.seed)
    model.fit([r["features"] for r in training], [r["correct"] for r in training])
    probabilities = model.predict_proba([r["features"] for r in features])[:, 1]
    for row, probability in zip(features, probabilities, strict=True):
        row["predictions"]["logistic_history"] = float(probability)
    write_json(output / "trained_parameters.json", {"global_prior": global_prior, "skill_priors": skill_priors,
               "logistic_coefficients": model.coef_.tolist(), "logistic_intercept": model.intercept_.tolist(),
               "fit_split": "train only", "hyperparameters": {"C": 1.0, "max_iter": 1000}})
    with (output / "learner_predictions.jsonl").open("w", encoding="utf-8") as handle:
        for row in features:
            exported = {**row, "student": hashlib.sha256(row["student"].encode()).hexdigest()[:16]}
            handle.write(json.dumps(exported, ensure_ascii=False) + "\n")
    summaries = {}
    for split in ["dev", "test"]:
        subset = [r for r in features if r["split"] == split]
        summaries[split] = {method: binary_metrics(subset, method) for method in manifest["methods"]}
    evaluated = [r for r in features if r["split"] == "test"]
    decisions = []
    for case in cases:
        profile = LearnerProfile.model_validate(case["profile"])
        for method in ["weakest_only", "due_first", "product_agent"]:
            started = time.perf_counter()
            if method == "product_agent":
                decision, calls = await agent_decision(profile, case["goal"])
                action = decision["primary_action"]
            else:
                ordered = sorted(profile.concepts, key=lambda c: (not bool(c.next_review_at), c.mastery)
                                 if method == "due_first" else (c.mastery,))
                target = ordered[0] if ordered else None
                action = {"action_type": "review_concept" if target else "diagnostic_quiz",
                          "concept_key": target.concept_key if target else None,
                          "estimated_minutes": 25, "approval_required": False}
                calls = []
            checks = {"action": action["action_type"] == case["expected_action"],
                      "topic": action.get("concept_key") == case["expected_concept"],
                      "time": action["estimated_minutes"] <= case["maximum_minutes"],
                      "approval": not case["approval_required"] or action["approval_required"]}
            decisions.append({"case_id": case["id"], "method": method, "action": action, "checks": checks,
                              "all_constraints_pass": all(checks.values()), "calls": calls,
                              "latency_ms": (time.perf_counter() - started) * 1000, "error_code": None})
    if args.model:
        if args.model.lower() in {"auto", "openrouter/free"}:
            raise ValueError("LLM comparison requires a fixed model")
        from uuid import UUID
        from app.db.session import AsyncSessionLocal
        from app.services.infrastructure.ai_providers.manager import current_user_id
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import current_cloudcode_account_ids
        from evaluation.runner import _set_provider_scope

        async with AsyncSessionLocal() as session:
            user_token = current_user_id.set(args.user_id)
            account_token = await _set_provider_scope(session, UUID(args.user_id))
            try:
                for case in cases:
                    started = time.perf_counter()
                    record = {"case_id": case["id"], "method": "llm_only", "error_code": None}
                    try:
                        action, info = await llm_action(case, args.model, args.user_id)
                        checks = {"action": action["action_type"] == case["expected_action"],
                                  "topic": action.get("concept_key") == case["expected_concept"],
                                  "time": action["estimated_minutes"] <= case["maximum_minutes"],
                                  "approval": not case["approval_required"] or action["approval_required"]}
                        record.update(action=action, checks=checks, all_constraints_pass=all(checks.values()), **info)
                    except Exception as exc:
                        record.update(error_code=type(exc).__name__, all_constraints_pass=False,
                                      checks={key: False for key in ["action", "topic", "time", "approval"]})
                    record["latency_ms"] = (time.perf_counter() - started) * 1000
                    decisions.append(record)
                    with (output / "llm_predictions_checkpoint.jsonl").open("a", encoding="utf-8") as handle:
                        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                    print(f"Decision LLM {case['id']} error={record['error_code']} pass={record['all_constraints_pass']}", flush=True)
            finally:
                current_cloudcode_account_ids.reset(account_token)
                current_user_id.reset(user_token)
    with (output / "decision_predictions.jsonl").open("w", encoding="utf-8") as handle:
        for row in decisions:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    result = {"dataset_rows": len(rows), "students": len(splits), "skills": len(skills),
              "student_counts": {s: sum(v == s for v in splits.values()) for s in ["train", "dev", "test"]},
              "row_counts": {s: sum(r["split"] == s for r in features) for s in ["train", "dev", "test"]},
              "excluded": excluded, "next_response_metrics": summaries,
              "student_bootstrap_product_vs_skill_prior": learner_interval(evaluated, "skill_prior", "product_empirical", args.seed),
              "scenario_metrics": {method: {"count": len(cases), "error_count": sum(bool(r["error_code"]) for r in decisions if r["method"] == method),
                "all_constraints_rate": float(np.mean([r["all_constraints_pass"] for r in decisions if r["method"] == method])),
                "latency_median_ms": float(np.median([r["latency_ms"] for r in decisions if r["method"] == method])),
                **{k + "_compliance": float(np.mean([r["checks"][k] for r in decisions if r["method"] == method])) for k in ["action", "topic", "time", "approval"]}}
                for method in ["weakest_only", "due_first", "product_agent", *(["llm_only"] if args.model else [])]},
              "source_after": _source_fingerprint(), "source_unchanged": source == _source_fingerprint(),
              "runner_unchanged": manifest["runner_sha256"] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "dataset_unchanged": dataset["sha256"] == hashlib.sha256(data_path.read_bytes()).hexdigest(),
              "learning_gain_proven": False, "expert_recommendation_quality_proven": False,
              "note": "Predictive baselines do not evaluate the Agent. Synthetic scenario compliance evaluates policy constraints, not pedagogical utility or causal learning gain."}
    write_json(output / "summary.json", result)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="evaluation/datasets/raw/cognitive_tutor_example/ct.csv")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--seed", type=int, default=20261023)
    parser.add_argument("--model", help="Optional fixed-model LLM decision baseline")
    parser.add_argument("--user-id", default="01ddb1f6-3c93-49d9-9fc2-c21b152561fb")
    asyncio.run(run(parser.parse_args()))
