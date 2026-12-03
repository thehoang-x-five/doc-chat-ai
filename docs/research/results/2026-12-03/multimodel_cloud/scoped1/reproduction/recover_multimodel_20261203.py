"""Append-only recovery, followed by unattempted frozen cases; pinned CloudCode."""
import asyncio
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

import multimodel_20261203 as base
from recovery_rules_20261203 import classify_calls, merged_rows, product_coverage

ORIGINAL = base.ROOT
ROOT = ORIGINAL.with_name("multimodel_20261203_v6_recovery1")
REAL_EXISTING = base.campaign.existing
ALLOWED = set()
EXPECTED = {}
REASONS = {}
ADMISSION = asyncio.Lock()


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def expected(model):
    plan = read(base.campaign.HERE / base.PLAN_NAME)
    cases = [c for c in plan["cases"] if not model.endswith("-image") or c["modality"] != "text"]
    result = {"qa": ["gemini-qa:" + c["case_id"] + ":" + config
                     for c in cases for config in ("B0", "M02")]}
    if not model.endswith("-image"):
        result["policy"] = ["gemini-policy:" + c["id"] for c in read(base.campaign.HERE / "policy_cases.json")]
        result["critic"] = ["critic:" + str(c["response_id"])
                            for c in read(base.campaign.HERE / "locked_critic_selection.json")["selection"]]
    return result


def selection():
    all_outcomes = base.rows(ORIGINAL / "http_outcomes.jsonl")
    result = {}
    product_order = read(base.campaign.HERE / "product_protocol.json")["pilot_order"]
    for model in base.MODELS:
        directory = ORIGINAL / model
        decisions = classify_calls(base.rows(directory / "calls.jsonl"), all_outcomes)
        phases = expected(model)
        existing = {phase: {r["key"] for r in base.rows(directory / (phase + ".jsonl"))}
                    for phase in phases}
        recover = {phase: [key for key in keys if key in existing[phase]
                           and decisions.get(key) == "recover_confirmed_503"]
                   for phase, keys in phases.items()}
        resume = {phase: [key for key in keys if (key not in existing[phase] and key not in decisions)
                          or decisions.get(key) == "resume_proven_unsent"]
                  for phase, keys in phases.items()}
        product = read(directory / "product" / "state.json", {}).get("cases", [])
        attempted_product = {r["key"] for r in product}
        attempted_product.update(r["key"].removeprefix("product:")
                                 for r in base.rows(directory / "calls_started.jsonl")
                                 if r["key"].startswith("product:"))
        products = [] if model.endswith("-image") else [task + ":" + method for task, method in product_order
                                                       if task + ":" + method not in attempted_product]
        result[model] = {"recover_confirmed_503": recover, "resume_unsent_or_unattempted": resume,
                         "unattempted_product": products, "call_decisions": decisions,
                         "held_started_product": [r["key"] for r in product if r.get("status") == "started"]}
    return result


def filtered_existing(name):
    result = REAL_EXISTING(name)
    if name == "attempts.jsonl":
        result += [{"phase": phase, "key": key, "inherited_skip_not_a_new_attempt": True}
                   for phase, keys in EXPECTED[base.MODEL].items() for key in keys if key not in ALLOWED]
    return result


async def complete(messages, **kwargs):
    # Global cooldown is queue admission for a new benchmark case, not 57
    # fictitious model failures. Product calls still use their root deadline.
    if base.campaign.CURRENT["key"].startswith("product:"):
        return await base.complete(messages, **kwargs)
    async with ADMISSION:
        wait = max(0, base.NEXT_SEND - time.monotonic())
        if wait:
            base.emit("queue_cooldown", model=base.MODEL, seconds=round(wait, 2))
            await asyncio.sleep(wait)
        return await base.complete(messages, **kwargs)


def merged(model, phase):
    return merged_rows(base.rows(ORIGINAL / model / (phase + ".jsonl")),
                       base.rows(ROOT / model / (phase + ".jsonl")))


def snapshot():
    groups = []
    errors = []
    scorer = None
    for model in base.MODELS:
        record = {"model": model}
        for phase, keys in EXPECTED[model].items():
            records = merged(model, phase)
            record[phase] = {"planned": len(keys), "attempted": len(records),
                             "statuses": dict(Counter(r.get("status") for r in records)),
                             "missing": [key for key in keys if key not in {r["key"] for r in records}]}
            for row in records:
                if row.get("status") == "error" or (phase == "policy" and not row.get("passed")):
                    errors.append({"model": model, "phase": phase, "key": row["key"],
                                   "error_code": row.get("error_code"), "error_type": row.get("error_type"),
                                   "checks": row.get("checks"), "result_origin": row["result_origin"]})
            if phase == "critic":
                valid = [r for r in records if r.get("status") == "valid"]
                tp = sum(r["expected_hallucination"] and r["predicted_hallucination"] for r in valid)
                fp = sum(not r["expected_hallucination"] and r["predicted_hallucination"] for r in valid)
                fn = sum(r["expected_hallucination"] and not r["predicted_hallucination"] for r in valid)
                record[phase].update(valid=len(valid), tp=tp, fp=fp, fn=fn,
                    precision_valid=tp / (tp + fp) if tp + fp else None,
                    recall_valid=tp / (tp + fn) if tp + fn else None,
                    f1_valid=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None)
            if phase == "policy":
                record[phase]["constraints_passed"] = sum(bool(r.get("passed")) for r in records)
            if phase == "qa":
                if scorer is None:
                    import public_qa_final as qa
                    scorer = qa.load_scorer(base.campaign.HERE / "official")
                record[phase]["methods"] = []
                for config in ("B0", "M02"):
                    subset = [r for r in records if r["configuration"] == config]
                    planned = len(keys) // 2
                    em = f1 = 0
                    for row in subset:
                        if row.get("status") == "answered" and row.get("answers"):
                            em += scorer.list_em(row["answers"], row["gold_answers"])
                            f1 += scorer.list_f1(row["answers"], row["gold_answers"])
                    record[phase]["methods"].append({"method": config, "planned": planned,
                        "attempted": len(subset), "em_all_planned": em / planned if len(subset) == planned else None,
                        "f1_all_planned": f1 / planned if len(subset) == planned else None})
        cases = merged_rows(read(ORIGINAL / model / "product/state.json", {}).get("cases", []),
                            read(ROOT / model / "product/state.json", {}).get("cases", []))
        if not model.endswith("-image"):
            record["product"] = {"planned": 8, **product_coverage(cases),
                                 "statuses": dict(Counter(c.get("status") for c in cases))}
            for row in cases:
                tasks = dict(Counter(t.get("status") for t in row.get("team_tasks", [])))
                if row.get("status") != "published" or any(k != "completed" for k in tasks):
                    errors.append({"model": model, "phase": "product", "key": row["key"],
                                   "status": row.get("status"), "task_statuses": tasks,
                                   "result_origin": row["result_origin"]})
        groups.append(record)
    all_outcomes = base.rows(ROOT / "http_outcomes.jsonl")
    value = {"updated_at_utc": base.stamp(), "schema": "recovery-overlay:v1", "original": ORIGINAL.name,
             "recovery": ROOT.name, "original_raw_unchanged": True,
             "physical_sends_including_bootstrap": base.sends(), "maximum_physical_sends": base.CAP,
             "recovery_http_statuses": dict(Counter(str(r.get("http_status", r.get("transport_error_type")))
                                                      for r in all_outcomes)),
             "quality_passed": None, "circuits": base.CIRCUITS, "groups": groups,
             "quality_followup": "Analyze after coverage; fixes require a new source revision and separate measurements."}
    base.write(ROOT / "summary.json", value)
    base.write(ROOT / "quality_followup.json", {"cases": errors,
        "not_all_failures_are_source_bugs": True,
        "procedure": "Separate transport, format, retrieval, unsupported claims, budget, and policy failures; develop and regress before a separate remeasurement."})
    return value


async def phase(model, name, keys, stage):
    global ALLOWED
    if not keys or base.CIRCUITS.get(model):
        return
    base.choose_model(model)
    ALLOWED = set(keys)
    base.emit("phase_started", model=model, phase=name, stage=stage, selected=len(keys))
    try:
        await getattr(base.suites, name + "_suite")()
    except Exception as exc:
        base.emit("phase_interrupted", model=model, phase=name, stage=stage, error_type=type(exc).__name__)
    finally:
        snapshot()


async def main():
    import fcntl
    import httpx
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
    global EXPECTED, REASONS
    if Path.cwd() != Path("/app"):
        raise RuntimeError("RUN_FROM_APP")
    ROOT.mkdir(exist_ok=True)
    with (ROOT / "runner.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with (ORIGINAL / "runner.lock").open("a") as parent_lock:
            fcntl.flock(parent_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            original_protocol = read(ORIGINAL / "locked_protocol.json")
            hashes = {str(p.relative_to("/app")): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(Path("/app/app").rglob("*.py"))}
            if hashes != original_protocol["source_hashes"]:
                raise RuntimeError("PRODUCT_SOURCE_CHANGED_BEFORE_BASELINE_RECOVERY")
            EXPECTED = {model: expected(model) for model in base.MODELS}
            proposed = selection()
            selection_path = ROOT / "selection.json"
            if selection_path.exists() and read(selection_path) != proposed:
                raise RuntimeError("ORIGINAL_CHECKPOINT_CHANGED")
            base.write(selection_path, proposed)
            protocol = {"parent_protocol_sha256": hashlib.sha256((ORIGINAL / "locked_protocol.json").read_bytes()).hexdigest(),
                "models": base.MODELS, "same_pinned_account": True, "same_endpoint": "Daily",
                "maximum_total_physical_sends": base.CAP, "maximum_attempts_per_generation": 3,
                "product_retry": False, "no_unknown_outcome_replay": True,
                "pacing_seconds": {"normal": 5, "heavy": 8, "consecutive_503": [12, 30, 60, 180]},
                "admission_cooldown": "Before starting a new independent benchmark case; retry waits remain inside its deadline. Product root deadlines never extend.",
                "selection_sha256": base.campaign.digest(proposed),
                "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "product_harness_sha256": hashlib.sha256((base.campaign.HERE / "product_local.py").read_bytes()).hexdigest(),
                "rules_sha256": hashlib.sha256((base.campaign.HERE / "recovery_rules_20261203.py").read_bytes()).hexdigest()}
            if (ROOT / "locked_protocol.json").exists() and read(ROOT / "locked_protocol.json") != protocol:
                raise RuntimeError("RECOVERY_PROTOCOL_CHANGED")
            base.write(ROOT / "locked_protocol.json", protocol)
            base.ROOT = ROOT
            if not (ROOT / "account_preflight.json").exists():
                base.write(ROOT / "account_preflight.json", read(ORIGINAL / "account_preflight.json"))
            base.CIRCUITS.update(read(ORIGINAL / "circuits.json", {}))
            base.CIRCUITS.update(read(ROOT / "circuits.json", {}))
            # A service error before the old worker stopped still requires cooldown.
            history = base.rows(ORIGINAL / "http_outcomes.jsonl") + base.rows(ROOT / "http_outcomes.jsonl")
            if history:
                last = history[-1]
                finished = last.get("finished_at_utc", last.get("at_utc"))
                age = (datetime.now(timezone.utc) - datetime.fromisoformat(finished)).total_seconds() if finished else 0
                base.NEXT_SEND = time.monotonic() + max(0, (180 if last.get("http_status") == 503 else 8) - age)
            base.ORIGINAL_SEND = httpx.AsyncClient.send
            with ExitStack() as stack:
                stack.enter_context(patch.object(httpx.AsyncClient, "send", base.guard))
                stack.enter_context(patch.object(cc, "CLOUDCODE_FALLBACK_URLS", cc.CLOUDCODE_FALLBACK_URLS[:1]))
                stack.enter_context(patch.object(base.campaign, "existing", filtered_existing))
                base.MANAGER = await cc.init_cloudcode_manager()
                try:
                    await base.preflight()
                    base.suites.complete = complete
                    base.suites.mmqa_inputs = base.mmqa_inputs
                    base.runtime.complete = complete
                    base.campaign.local = complete
                    base.emit("recovery_started", selection=str(selection_path), cap=base.CAP)
                    snapshot()
                    # Exhaust known 503 failures first; do not re-run successful retries.
                    for model in base.MODELS:
                        for name, keys in proposed[model]["recover_confirmed_503"].items():
                            await phase(model, name, keys, "confirmed_503_recovery")
                    for name in ("qa", "critic", "policy"):
                        for model in base.MODELS:
                            await phase(model, name, proposed[model]["resume_unsent_or_unattempted"].get(name, []),
                                        "resume_unsent_or_unattempted")
                    import product_local
                    for model in base.MODELS:
                        if base.CIRCUITS.get(model):
                            continue
                        base.choose_model(model)
                        for key in proposed[model]["unattempted_product"]:
                            state = read(ROOT / model / "product/state.json", {})
                            if key in {r["key"] for r in state.get("cases", [])}:
                                continue
                            if base.CIRCUITS.get(model) or base.sends() >= base.CAP:
                                break
                            base.emit("phase_started", model=model, phase="product", key=key, stage="unattempted_only")
                            try:
                                await product_local.run(model=model, cohort_id="multimodel-recovery1-" + model,
                                    selected_pairs={key},
                                    allowed_provider_hosts={"daily-cloudcode-pa.googleapis.com", "oauth2.googleapis.com"},
                                    provider_boundary="same pinned raw CloudCode model; recovery cohort")
                            except Exception as exc:
                                base.emit("product_interrupted", model=model, key=key, error_type=type(exc).__name__)
                            snapshot()
                finally:
                    await base.MANAGER.close()
                    snapshot()
                    base.emit("runner_finished", physical_sends=base.sends(),
                              note="Coverage and quality are distinct; no automatic all-pass or source edits")


if __name__ == "__main__":
    asyncio.run(main())
