"""Read-only status for the corrected one-model-per-experiment scope."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from recovery_rules_20261203 import merged_rows, product_coverage
from scope_allocation_20261203 import ALLOCATION
from scoped_completion_rules_20261203 import account_attempt_paths, merge_product_measurements

HERE = Path(__file__).resolve().parent
ROOT = HERE / "results" / "multimodel_20261203_v6_scoped1"
ORIGINAL = ROOT.with_name("multimodel_20261203_v6")
PREVIOUS = ROOT.with_name("multimodel_20261203_v6_recovery1")
COMPLETION = ROOT.with_name("multimodel_20261203_v6_completion2")
ACCOUNTS = ROOT.with_name("multimodel_20261203_v6_accounts3")


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def rows(path):
    return [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []


def main():
    account_attempts = account_attempt_paths(ROOT.parent)
    active = account_attempts[-1] if account_attempts else COMPLETION if (COMPLETION / 'job.json').exists() else ROOT
    job = read(active / "job.json", {})
    process = Path("/proc") / str(job.get("pid", -1)) / "status"
    state = next((line.split(":", 1)[1].strip() for line in process.read_text().splitlines()
                  if line.startswith("State:")), "missing") if process.exists() else "missing"
    running = state != "missing" and not state.startswith("Z")
    summary = read(ROOT / "scoped_summary.json", {})
    manifest = read(ROOT / "scope_manifest.json", {})
    vision_scope = read(ROOT / 'vision_scope_current.json', read(ROOT / 'vision_scope60.json', {}))
    selected_ids = {c['case_id'] for c in manifest.get('question_subsampling', {}).get('selected_cases', [])}
    outcomes = rows(active / "http_outcomes.jsonl")
    sends = rows(active / "physical_sends.jsonl")
    finished = {r.get("physical_id") for r in outcomes}
    pending = [r for r in sends if r.get("physical_id") not in finished]
    wait = {"state": "no_request_in_flight", "pending_physical_requests": len(pending)}
    if pending and running:
        last = pending[-1]
        wait.update(state="waiting_provider_response", model=last["model"],
                    elapsed_seconds=round((datetime.now(timezone.utc) - datetime.fromisoformat(last["at_utc"])).total_seconds(), 1))
    elif outcomes and outcomes[-1].get("http_status") == 503 and running:
        all_outcomes = rows(ORIGINAL / "http_outcomes.jsonl") + rows(PREVIOUS / "http_outcomes.jsonl") + outcomes
        streak = 0
        for row in reversed(all_outcomes):
            if row.get("http_status") != 503:
                break
            streak += 1
        last = outcomes[-1]
        delay = max([12, 30, 60, 180][min(3, max(0, streak - 1))], last.get("retry_after_seconds", 0))
        elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(last.get("finished_at_utc", last["at_utc"]))).total_seconds()
        wait.update(state="503_backoff_or_queue_admission", model=last["model"],
                    reason_codes=last.get('reason_codes', []),
                    retry_not_before_utc=(datetime.fromisoformat(last.get('finished_at_utc', last['at_utc']))
                                          + timedelta(seconds=delay)).isoformat(),
                    provider_retry_after_seconds=last.get('retry_after_seconds'),
                    estimated_wait_remaining_seconds=round(max(0, delay - elapsed), 1))
    groups = []
    for phase, models in ALLOCATION.items():
        for model in models:
            if phase == "product":
                rerun_path = ROOT / model / 'product_cloud_rerun/state.json'
                combined, excluded = merge_product_measurements(
                    [(p.name, read(p / model / 'product/state.json', {})) for p in (ORIGINAL, PREVIOUS, ROOT)],
                    (ROOT.name + '/product_cloud_rerun', read(rerun_path)) if rerun_path.exists() else None, model)
                groups.append({"model": model, "phase": phase, "planned": 8, **product_coverage(combined),
                               "statuses": dict(Counter(r.get("status") for r in combined)),
                               "excluded_misrouted_measurements": excluded,
                               "team_cases_all_tasks_completed": sum(bool(r.get('team_tasks')) and r.get('status') == 'published'
                                   and all(t.get('status') == 'completed' for t in r['team_tasks']) for r in combined)})
            else:
                combined = []
                for parent in [ORIGINAL, PREVIOUS, ROOT, COMPLETION, *account_attempts]:
                    combined = merged_rows(combined, rows(parent / model / (phase + ".jsonl")))
                if phase == "qa":
                    combined = [r for r in combined if r.get('case_id') in selected_ids]
                planned = manifest.get('qa_groups', {}).get(model, {}).get('planned_pairs', 120 if model.endswith('-image') else 140) if phase == "qa" else 150 if phase == "critic" else 32
                archived_additional = 0
                if phase == 'qa' and model == vision_scope.get('model'):
                    before = len(combined)
                    retained = set(vision_scope['selected_keys'])
                    combined = [r for r in combined if r['key'] in retained]
                    archived_additional = before - len(combined)
                    planned = vision_scope['planned_pairs']
                group = {"model": model, "phase": phase, "planned": planned, "attempted": len(combined),
                         "statuses": dict(Counter(r.get("status") for r in combined))}
                if archived_additional:
                    group['additional_records_preserved_outside_user_reduced_scope'] = archived_additional
                if phase == "policy":
                    group['evaluated_method'] = 'LLM_only_baseline_not_product_Python_policy'
                    group['data_type'] = '32_synthetic_development_scenarios_not_human_learning_outcomes'
                    group["constraints_passed"] = sum(bool(r.get("passed")) for r in combined)
                else:
                    group["valid_outputs_not_correctness"] = sum(r.get("status") in {"valid", "answered", "abstained"} for r in combined)
                    if phase == 'qa':
                        group['methods'] = ['B0_no_supplied_sources', 'M02_retrieved_evidence']
                        group['dataset'] = 'MultiModalQA_dev_stratified_half_sample'
                groups.append(group)
    coverage = all(g.get("finished", g.get("attempted", 0)) == g["planned"] for g in groups)
    probes = [r for p in account_attempts for r in rows(p / 'account_probe_results.jsonl')]
    unique_probes = {r['account_sha256']: r for r in probes}
    quota_audit = read(COMPLETION / 'quota_metadata_audit.json', {})
    authorized_accounts = quota_audit.get('authorized_accounts')
    planned_cases = sum(g['planned'] for g in groups)
    recorded_cases = sum(g.get('finished', g.get('attempted', 0)) for g in groups)
    value = {"updated_at_utc": datetime.now(timezone.utc).isoformat(), "campaign": ROOT.name,
        "active_attempt": active.name, "status": "running" if running else "finished_inspect_quality" if coverage else "stopped_incomplete",
        "running": running, "coverage_complete": coverage, "quality_passed": None,
        "scope": "one_model_per_independent_experiment_not_all_experiments_on_every_model",
        "model_allocation": manifest.get("allocation", {}),
        "case_totals": {"planned": planned_cases, "recorded_not_necessarily_correct": recorded_cases,
                        "without_result": planned_cases - recorded_cases},
        "account_progress": {"authorized_accounts_at_last_metadata_audit": authorized_accounts,
            "metadata_checked_at_utc": quota_audit.get('checked_at_utc'),
            "alternate_accounts_probed": len(unique_probes),
            "probe_http_statuses": dict(Counter(str(r.get('http_status')) for r in unique_probes.values())),
            "remaining_alternate_accounts_not_probed": max(0, authorized_accounts - 1 - len(unique_probes))
                if authorized_accounts is not None else None},
        "qa_sampling": {"initial_fraction": 0.5, "seed": 20261203,
                        "planned_qa_pairs": sum(g['planned'] for g in groups if g['phase'] == 'qa')},
        "user_vision_scope_reduction": {k: v for k, v in vision_scope.items() if k not in ['selected_cases', 'selected_keys', 'paired_question_ids']},
        "root_files": [p.name for p in ORIGINAL.iterdir() if p.is_file()],
        "current_phase": read(active / "progress.json", {}), "request_state": wait,
        "physical_sends_active_attempt": len(sends),
        "physical_sends_scoped_attempt": len(rows(ROOT / 'physical_sends.jsonl')),
        "blocked_models_current_attempt": read(active / 'circuits.json', {}),
        "prior_attempt_blocks_not_all_accounts": {p.name: read(p / 'circuits.json', {})
                                                  for p in (ORIGINAL, PREVIOUS, ROOT, COMPLETION)},
        "alternate_account_probes": [{k: r.get(k) for k in ['model', 'http_status', 'physical_sends', 'at_utc']}
                                     for r in probes],
        "physical_sends_including_bootstrap": sum(len(rows(p)) for p in ROOT.parent.glob("multimodel_20261203_v*/physical_sends.jsonl")),
        "maximum_physical_sends": 12000,
        "http_statuses_active_attempt": dict(Counter(str(r.get("http_status", r.get("transport_error_type"))) for r in outcomes)),
        "http_statuses_scoped_attempt": dict(Counter(str(r.get("http_status", r.get("transport_error_type")))
                                                    for r in rows(ROOT / 'http_outcomes.jsonl'))),
        "selected_groups": groups, "original_raw_preserved": True,
        "offline_reference_checks": {
            "policy": {k: v for k, v in read(ORIGINAL / 'offline/offline_policy.json', {}).items()
                       if k in {'total', 'passed', 'evaluation_type'}},
            "budget": {k: v for k, v in read(ORIGINAL / 'offline/budget_summary.json', {}).items()
                       if k in {'cases', 'passed', 'failed', 'type', 'cloud_calls'}},
            "not_new_cloud_runs_or_human_learning_gains": True},
        "unassigned_prior_model_runs": "Retained as supplementary historical results, not required new work and not relabeled as complete",
        "source_quality_fixes": "pending completion and diagnosis of selected groups",
        "note": "No cross-model pooling. Coverage, valid JSON and HTTP 200 are not correctness passes."}
    print(json.dumps(value, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
