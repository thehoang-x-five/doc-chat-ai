"""Scope correction: route experiments to models, not every experiment to all models."""
import asyncio
import fcntl
import hashlib
import json
from pathlib import Path

import recover_multimodel_20261203 as recovery
from recovery_rules_20261203 import merged_rows
from scope_allocation_20261203 import ALLOCATION, QA_SAMPLE_SEED, half_qa_cases, restrict_selection, selected_groups

ORIGINAL = recovery.ORIGINAL
PREVIOUS = recovery.ROOT
ROOT = ORIGINAL.with_name("multimodel_20261203_v6_scoped1")
READ = recovery.read
ROWS = recovery.base.rows
SELECT = recovery.selection
SNAPSHOT = recovery.snapshot
PHASE = recovery.phase
COMPLETE = recovery.complete
FULL_EXPECTED = recovery.expected
QA_CASES = half_qa_cases(READ(recovery.base.campaign.HERE / recovery.base.PLAN_NAME)["cases"])
QA_IDS = {c["case_id"] for c in QA_CASES}


def half_expected(model):
    value = FULL_EXPECTED(model)
    value["qa"] = ["gemini-qa:" + c["case_id"] + ":" + configuration
                   for c in QA_CASES if not model.endswith("-image") or c["modality"] != "text"
                   for configuration in ("B0", "M02")]
    return value


def half_existing(name):
    result = recovery.REAL_EXISTING(name)
    if name == "attempts.jsonl":
        # Suites still hydrate the frozen full input. Seed ALL excluded keys,
        # not just keys in the half sample, so no extra generation can slip in.
        result += [{"phase": phase, "key": key, "excluded_by_locked_scope": True}
                   for phase, keys in FULL_EXPECTED(recovery.base.MODEL).items()
                   for key in keys if key not in recovery.ALLOWED]
    return result


async def half_complete(messages, **kwargs):
    key = recovery.base.campaign.CURRENT["key"]
    phase = ("qa" if key.startswith("gemini-qa:") else "critic" if key.startswith("critic:")
             else "policy" if key.startswith("gemini-policy:") else "product" if key.startswith("product:") else None)
    model = recovery.base.MODEL
    if phase is None or model not in ALLOCATION.get(phase, []):
        raise RuntimeError("GENERATION_OUTSIDE_ASSIGNED_EXPERIMENT")
    if phase == "qa" and key not in set(half_expected(model)["qa"]):
        raise RuntimeError("QA_GENERATION_OUTSIDE_LOCKED_HALF_SAMPLE")
    return await COMPLETE(messages, **kwargs)


def parent_rows(path):
    original = ROWS(path)
    try:
        relative = path.relative_to(ORIGINAL)
    except ValueError:
        return original
    if path.name in {"qa.jsonl", "critic.jsonl", "policy.jsonl"}:
        combined = merged_rows(original, ROWS(PREVIOUS / relative))
        return [r for r in combined if r.get("case_id") in QA_IDS] if path.name == "qa.jsonl" else combined
    if path.name in {"calls.jsonl", "calls_started.jsonl", "attempts.jsonl", "http_outcomes.jsonl"}:
        return original + ROWS(PREVIOUS / relative)
    return original


def parent_read(path, default=None):
    value = READ(path, default)
    try:
        relative = path.relative_to(ORIGINAL)
    except ValueError:
        return value
    if path.name == "state.json" and path.parent.name == "product":
        prior = READ(PREVIOUS / relative, {})
        return {**(value or {}), "cases": merged_rows((value or {}).get("cases", []), prior.get("cases", []))}
    return value


def scoped_snapshot():
    full = SNAPSHOT()
    groups = selected_groups(full["groups"])
    coverage = all(g.get("finished", g.get("attempted", 0)) == g["planned"] for g in groups)
    result = {"updated_at_utc": recovery.base.stamp(), "scope": "one_model_per_independent_experiment",
              "allocation": ALLOCATION, "groups": groups, "coverage_complete": coverage,
              "quality_passed": None, "prior_raw_results_preserved": True,
              "physical_sends_including_bootstrap": recovery.base.sends(),
              "maximum_physical_sends": recovery.base.CAP,
              "note": "Model allocations changed to correct user intent, not to select high scores. Different-model groups are not pooled as a controlled model comparison."}
    recovery.base.write(ROOT / "scoped_summary.json", result)
    return full


async def scoped_phase(model, phase, keys, stage):
    if model in ALLOCATION.get(phase, []):
        await PHASE(model, phase, keys, stage)


async def main():
    if len(QA_CASES) != 70 or sum(c["modality"] != "text" for c in QA_CASES) != 60:
        raise RuntimeError("HALF_SCOPE_COUNTS_CHANGED_NO_GENERATION_ALLOWED")
    ROOT.mkdir(exist_ok=True)
    preflight = READ(ROOT / "half_scope_preflight.json", {})
    if (preflight.get("planned_qa_pairs") != 260 or preflight.get("provider_calls") != 0
            or preflight.get("sample_sha256") != recovery.base.campaign.digest(QA_CASES)):
        raise RuntimeError("HALF_SCOPE_PREFLIGHT_REQUIRED_BEFORE_GENERATION")
    # Keep the superseded worker excluded for the entire new attempt.
    with (PREVIOUS / "runner.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = {"allocation": ALLOCATION,
            "reason": "User clarified different models across independent experiments, fixed model within each comparison",
            "qa_groups": {
                "gemini-2.5-flash": {"questions": 70, "methods": ["B0", "M02"], "planned_pairs": 140},
                "gemini-3.1-flash-image": {"questions": 60, "methods": ["B0", "M02"], "planned_pairs": 120}},
            "question_subsampling": {"fraction": 0.5, "seed": QA_SAMPLE_SEED,
                "method": "SHA256 rank within each modality, independent of answers and observed scores",
                "selected_cases": [{"case_id": c["case_id"], "modality": c["modality"]} for c in QA_CASES],
                "selected_cases_sha256": recovery.base.campaign.digest(QA_CASES)},
            "no_replay_of_success_or_unknown_outcomes": True,
            "source_quality_changes_before_completion": False,
            "parent_attempts": [ORIGINAL.name, PREVIOUS.name],
            "maximum_total_sends": recovery.base.CAP,
            "pacing_seconds": {"normal": 5, "heavy": 8, "503": [12, 30, 60, 180]},
            "code_sha256": {name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
                for name in [Path(__file__).name, "scope_allocation_20261203.py", "recover_multimodel_20261203.py"]},
            "parent_checkpoint_sha256": {str(p.relative_to(PREVIOUS)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(PREVIOUS.rglob("*.jsonl"))}}
        path = ROOT / "scope_manifest.json"
        if path.exists() and READ(path) != manifest:
            raise RuntimeError("SCOPE_OR_PARENT_CHECKPOINT_CHANGED")
        recovery.base.write(path, manifest)
        recovery.ROOT = ROOT
        recovery.base.rows = parent_rows
        recovery.read = parent_read
        recovery.expected = half_expected
        recovery.filtered_existing = half_existing
        recovery.complete = half_complete
        recovery.selection = lambda: restrict_selection(SELECT())
        recovery.snapshot = scoped_snapshot
        recovery.phase = scoped_phase
        await recovery.main()


if __name__ == "__main__":
    asyncio.run(main())
