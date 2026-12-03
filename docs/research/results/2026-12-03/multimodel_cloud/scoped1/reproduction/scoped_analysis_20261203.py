"""Analyze the locked half sample without generation or changing raw outcomes."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from scope_allocation_20261203 import ALLOCATION
from scoped_completion_rules_20261203 import account_attempt_paths, merge_product_measurements

HERE = Path(__file__).resolve().parent
ROOT = HERE / "results" / "multimodel_20261203_v6_scoped1"
PARENTS = [ROOT.with_name("multimodel_20261203_v6"),
           ROOT.with_name("multimodel_20261203_v6_recovery1"), ROOT,
           ROOT.with_name("multimodel_20261203_v6_completion2"), *account_attempt_paths(ROOT.parent)]


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def merged(model, phase):
    result = {}
    for parent in PARENTS:
        for row in rows(parent / model / (phase + ".jsonl")):
            result[row["key"]] = {**row, "measurement_attempt": parent.name}
    return list(result.values())


def json_shape_diagnosis(raw):
    """Describe schema errors only; never coerce a malformed answer to a pass."""
    if not isinstance(raw, str) or not raw.strip():
        return "no_visible_answer"
    stripped = raw.strip()
    fence = re.fullmatch(r"```(?:json)?\s*\n([\s\S]*?)\n?```", stripped, re.IGNORECASE)
    if fence:
        stripped = fence.group(1)
    try:
        value = json.loads(stripped)
    except (ValueError, RecursionError):
        return "not_complete_json"
    if not isinstance(value, dict):
        return "json_not_object"
    answers = value.get("answers")
    if not isinstance(answers, list) or any(not isinstance(a, str) or not a.strip() for a in answers):
        return "answers_not_nonempty_string_spans"
    if isinstance(value.get("citations"), list):
        return "citation_array_instead_of_contract_string"
    if not isinstance(value.get("citations"), str):
        return "citations_not_string"
    return "json_shape_matches_inspect_semantics_or_scope"


def qa_statistics(records, expected_keys, scorer):
    selected = [r for r in records if r["key"] in expected_keys]
    if len({r['key'] for r in selected}) != len(selected):
        raise ValueError("DUPLICATE_SCORING_KEYS")
    results = []
    failures = []
    for method in ("B0", "M02"):
        planned = sum(key.endswith(":" + method) for key in expected_keys)
        subset = [r for r in selected if r["configuration"] == method]
        em = f1 = 0
        for row in subset:
            scores = {"em": 0.0, "f1": 0.0}
            if row.get("status") == "answered" and row.get("answers"):
                scores = {"em": scorer.list_em(row["answers"], row["gold_answers"]),
                          "f1": scorer.list_f1(row["answers"], row["gold_answers"])}
            em += scores["em"]
            f1 += scores["f1"]
            if row.get("status") == "error":
                error = str(row.get("error_code", ""))
                issue = ("http_503" if "503" in error else
                         "evidence_loading" if "EVIDENCE_INCOMPLETE" in error else
                         "answer_schema" if "ANSWER_FORMAT" in error else
                         "other_runtime_or_transport")
            elif row.get("status") == "abstained":
                issue = "abstention"
            elif scores["em"] < 1 or scores["f1"] < 1:
                issue = "answer_incorrect_or_incomplete"
            else:
                continue
            failures.append({"key": row["key"], "method": method, "modality": row.get("modality"),
                "issue": issue, "status": row.get("status"), **scores,
                "schema_diagnosis": json_shape_diagnosis(row.get("raw_answer")) if issue == "answer_schema" else None,
                "error_code": row.get("error_code"), "measurement_attempt": row.get("measurement_attempt")})
        complete = len(subset) == planned
        results.append({"method": method, "planned": planned, "attempted": len(subset),
            "statuses": dict(Counter(r.get("status") for r in subset)),
            "em_all_planned": em / planned if complete and planned else None,
            "f1_all_planned": f1 / planned if complete and planned else None,
            "scores_pending_full_coverage": not complete,
            "errors_and_abstentions_are_zero": True})
    return results, failures


def main():
    # Reuse the archived scorer dependency path used by the running campaign.
    sys.path[:0] = [str(HERE / "official"), str(HERE / "harness"), "/app", "/tmp/experiment-20261127/runtime"]
    import public_qa_final as qa
    manifest = read(ROOT / "scope_manifest.json")
    vision_scope = read(ROOT / 'vision_scope_current.json', read(ROOT / 'vision_scope60.json', {}))
    selected = manifest["question_subsampling"]["selected_cases"]
    scorer = qa.load_scorer(HERE / "official")
    groups = []
    followup = []
    for model in ALLOCATION["qa"]:
        cases = [c for c in selected if not model.endswith("-image") or c["modality"] != "text"]
        keys = {"gemini-qa:" + c["case_id"] + ":" + method for c in cases for method in ("B0", "M02")}
        if model == vision_scope.get('model'):
            keys = set(vision_scope['selected_keys'])
        methods, failures = qa_statistics(merged(model, "qa"), keys, scorer)
        group = {"model": model, "phase": "qa", "planned": len(keys), "methods": methods,
                 "failure_counts": dict(Counter(r["issue"] for r in failures))}
        if model == vision_scope.get('model') and vision_scope.get('all_recorded_results_included_at_user_request'):
            paired_keys = {'gemini-qa:' + case_id + ':' + method for case_id in vision_scope['paired_question_ids'] for method in ['B0', 'M02']}
            group['paired_comparison_methods'], _ = qa_statistics(merged(model, 'qa'), paired_keys, scorer)
            group['unpaired_records_retained_not_pooled_into_comparison'] = vision_scope['unpaired_records']
        groups.append(group)
        followup.extend({"model": model, "phase": "qa", **f} for f in failures)
    for model in ALLOCATION["critic"]:
        critic = merged(model, "critic")
        valid = [r for r in critic if r.get("status") == "valid"]
        tp = sum(bool(r['expected_hallucination']) and bool(r['predicted_hallucination']) for r in valid)
        fp = sum(not r['expected_hallucination'] and bool(r['predicted_hallucination']) for r in valid)
        fn = sum(bool(r['expected_hallucination']) and not r['predicted_hallucination'] for r in valid)
        groups.append({"model": model, "phase": "critic", "planned": 150, "attempted": len(critic),
            "valid": len(valid), "tp": tp, "fp": fp, "fn": fn, "tn": len(valid)-tp-fp-fn,
            "precision_valid": tp / (tp+fp) if tp+fp else None,
            "recall_valid": tp / (tp+fn) if tp+fn else None,
            "f1_valid": 2*tp / (2*tp+fp+fn) if 2*tp+fp+fn else None})
        for r in critic:
            if r.get('status') != 'valid' or bool(r['expected_hallucination']) != bool(r['predicted_hallucination']):
                followup.append({"model": model, "phase": "critic", "key": r['key'],
                    "issue": "critic_unavailable" if r.get('status') != 'valid' else
                             "critic_false_negative" if r['expected_hallucination'] else "critic_false_positive",
                    "measurement_attempt": r.get('measurement_attempt')})
    for model in ALLOCATION['policy']:
        policy = merged(model, 'policy')
        checks = Counter(k for r in policy for k, passed in (r.get('checks') or {}).items() if not passed)
        groups.append({"model": model, "phase": "policy", "planned": 32, "attempted": len(policy),
                       "constraints_passed": sum(bool(r.get('passed')) for r in policy),
                       "evaluated_method": "LLM_only_baseline_not_product_Python_policy",
                       "failed_constraint_counts": dict(checks), "synthetic_development_cases": True})
        followup.extend({"model": model, "phase": "policy", "key": r['key'], "issue": "policy_constraint_mismatch",
            "checks": r.get('checks'), "measurement_attempt": r.get('measurement_attempt')}
            for r in policy if not r.get('passed'))
    for model in ALLOCATION['product']:
        rerun_path = ROOT / model / 'product_cloud_rerun/state.json'
        combined, excluded = merge_product_measurements(
            [(p.name, read(p / model / 'product/state.json', {})) for p in PARENTS],
            (ROOT.name + '/product_cloud_rerun', read(rerun_path)) if rerun_path.exists() else None, model)
        metrics = []
        for row in combined:
            tasks = Counter(t.get('status') for t in row.get('team_tasks', []))
            codes = []
            for error in row.get('terminal_errors', []):
                data = error.get('data') or {}
                code = (data.get('payload') or {}).get('error_code') or data.get('code')
                if isinstance(code, str) and re.fullmatch(r'[A-Z0-9_]{1,100}', code):
                    codes.append(code)
            item = {k: row.get(k) for k in ['key','method','status','wall_ms','observed_input_tokens','observed_output_tokens']}
            item.update(task_statuses=dict(tasks), terminal_codes=sorted(set(codes)),
                        measurement_attempt=row['measurement_attempt'])
            metrics.append(item)
            if row.get('status') != 'published' or any(k != 'completed' for k in tasks):
                followup.append({"model": model, "phase": "product", "issue": "product_incomplete_or_refused", **item})
        groups.append({"model": model, "phase": "product", "planned": 8,
                       "finished": sum(r.get('status') != 'started' for r in metrics), "cases": metrics,
                       "excluded_misrouted_measurements": excluded})
    coverage = all(all(m['attempted'] == m['planned'] for m in g['methods']) if g['phase']=='qa'
                   else g.get('finished', g.get('attempted', 0)) == g['planned'] for g in groups)
    value = {"updated_at_utc": datetime.now(timezone.utc).isoformat(), "provider_calls": 0,
        "scope_manifest_sha256": hashlib.sha256((ROOT/'scope_manifest.json').read_bytes()).hexdigest(),
        "vision_scope_changed_after_collection_at_user_request": bool(vision_scope),
        "vision_scope_note": vision_scope.get('interpretation'),
        "evaluation_type": "posthoc_diagnosis_of_locked_half_sample", "coverage_complete": coverage,
        "quality_passed": None, "groups": groups, "followup_cases": followup,
        "failure_counts": dict(Counter(f['issue'] for f in followup)),
        "raw_labels_unchanged": True, "normalization_to_turn_schema_errors_into_passes": False,
        "partial_results_are_not_final_scores": not coverage,
        "rerun_policy": "Fix reproducible defects on development fixtures, then measure a new source revision with affected cases and regression controls; do not select best attempts."}
    target = ROOT / 'scoped_analysis.json'
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(target)
    print(json.dumps({"coverage_complete": coverage, "failure_counts": value['failure_counts'],
                      "groups": [{k: g[k] for k in g if k not in {'cases','methods'}} for g in groups],
                      "provider_calls": 0}), flush=True)


if __name__ == '__main__':
    main()
