"""Export a user-requested 60-case prefix without generation or raw rewrites."""
from collections import Counter
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import sys

from scope_allocation_20261203 import ALLOCATION
from scoped_completion_rules_20261203 import account_attempt_paths

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'results/multimodel_20261203_v6_scoped1'
MODEL = 'gemini-3.1-flash-image'


def main():
    manifest_path = ROOT / 'scope_manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    use_all = '--all-recorded' in sys.argv
    questions = [c for c in manifest['question_subsampling']['selected_cases'] if c['modality'] != 'text']
    if not use_all:
        questions = questions[:30]
    keys = {'gemini-qa:' + c['case_id'] + ':' + method for c in questions for method in ['B0', 'M02']}
    parents = [ROOT.with_name('multimodel_20261203_v6'), ROOT.with_name('multimodel_20261203_v6_recovery1'),
               ROOT, ROOT.with_name('multimodel_20261203_v6_completion2'), *account_attempt_paths(ROOT.parent)]
    combined = {}
    for parent in parents:
        source = parent / MODEL / 'qa.jsonl'
        if source.exists():
            for line in source.read_text(encoding='utf-8').splitlines():
                row = json.loads(line)
                combined[row['key']] = {**row, 'measurement_attempt': parent.name}
    if use_all:
        keys &= combined.keys()
        questions = [c for c in questions if any('gemini-qa:' + c['case_id'] + ':' + method in keys for method in ['B0', 'M02'])]
    if not keys or (not use_all and (len(questions) != 30 or not keys <= combined.keys())):
        raise RuntimeError('PREFIX_60_NOT_FULLY_RECORDED_NO_EXTRA_GENERATION')
    ordered = [combined['gemini-qa:' + c['case_id'] + ':' + method]
               for c in questions for method in ['B0', 'M02'] if 'gemini-qa:' + c['case_id'] + ':' + method in keys]
    paired = [c['case_id'] for c in questions if all('gemini-qa:' + c['case_id'] + ':' + method in keys for method in ['B0', 'M02'])]
    value = {'updated_at_utc': datetime.now(timezone.utc).isoformat(), 'provider_calls': 0,
        'model': MODEL, 'dataset': 'MultiModalQA', 'split': 'dev',
        'questions': len(questions), 'planned_pairs': len(keys), 'methods': ['B0', 'M02'],
        'selected_cases': questions, 'selected_keys': sorted(keys),
        'selection_rule': 'all recorded question-method pairs within locked question IDs; no score filtering' if use_all else 'first 30 non-text question IDs in pre-existing locked scope order; no score filtering',
        'scope_changed_after_collection_at_user_request': True,
        'parent_scope_sha256': hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        'modality_question_counts': dict(Counter(c['modality'] for c in questions)),
        'interpretation': 'Observed development prefix; not a preregistered representative six-modality benchmark',
        'original_target_pairs': 120, 'paired_question_ids': paired,
        'complete_comparison_pairs': len(paired), 'unpaired_records': len(keys) - 2 * len(paired),
        'all_recorded_results_included_at_user_request': use_all,
        'pure_table_and_table_text_claims_not_supported_by_this_prefix': True,
        'recorded_in_requested_scope': len(ordered), 'statuses': dict(Counter(r['status'] for r in ordered)),
        'all_vision_records_preserved': len(combined), 'additional_records_preserved': len(combined) - len(ordered),
        'no_more_generation_requested': True, 'coverage_is_not_answer_correctness': True,
        'source_scope': 'Frozen question-candidate retrieval with native assets; not full-corpus retrieval',
        'no_gold_in_generation_input': True}
    prefix = 'vision_observed' if use_all else 'vision60'
    target = ROOT / ('vision_scope_current.json' if use_all else 'vision_scope60.json')
    target.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    (ROOT / (prefix + '_rows.jsonl')).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in ordered), encoding='utf-8')
    with (ROOT / (prefix + '_cases.csv')).open('w', newline='', encoding='utf-8-sig') as handle:
        columns = ['key', 'case_id', 'configuration', 'modality', 'status', 'answers', 'gold_answers', 'error_code', 'measurement_attempt']
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows({k: json.dumps(r.get(k), ensure_ascii=False) if isinstance(r.get(k), (dict, list)) else r.get(k)
                          for k in columns} for r in ordered)
    print(json.dumps({k: v for k, v in value.items() if k not in ['selected_cases', 'selected_keys']}), flush=True)


if __name__ == '__main__':
    main()
