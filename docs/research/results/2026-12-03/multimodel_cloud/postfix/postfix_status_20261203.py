"""Read-only post-fix status; keep baseline and source revisions separate."""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / 'results'
PARENTS = [RESULTS / 'multimodel_20261203_v7_structured3', RESULTS / 'multimodel_20261203_v7_structured4']


def read(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def rows(path):
    return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []


def main():
    root = PARENTS[-1]
    job = read(root / 'job.json', {})
    process = Path('/proc') / str(job.get('pid', -1)) / 'status'
    running = process.exists() and not any(s.startswith('State:') and 'Z (' in s for s in process.read_text().splitlines())
    qa = {}
    product = {}
    for parent in PARENTS:
        for r in rows(parent / 'gemini-2.5-flash/qa.jsonl'):
            qa[r['key']] = r
        for r in read(parent / 'gemini-3-flash/product/state.json', {}).get('cases', []):
            product[r['key']] = r
    completed = [r for r in product.values() if r.get('status') != 'started']
    diagnostics = [r for p in PARENTS for r in rows(p / 'format_diagnostics.jsonl')]
    sends = [r for p in PARENTS for r in rows(p / 'physical_sends.jsonl')]
    outcomes = [r for p in PARENTS for r in rows(p / 'http_outcomes.jsonl')]
    terminal_ids = {r['physical_id'] for r in outcomes}
    pending = [r for r in sends if r['physical_id'] not in terminal_ids]
    result = {'updated_at_utc': datetime.now(timezone.utc).isoformat(), 'running': running,
        'attempts': [p.name for p in PARENTS], 'phase': read(root / 'progress.json', {}),
        'error': read(root / 'runner_error.json'), 'physical_sends': len(sends), 'maximum_new_sends': 540,
        'http_statuses': dict(Counter(str(r.get('http_status', r.get('transport_error_type'))) for r in outcomes)),
        'pending_requests': len(pending),
        'qa': {'model': 'gemini-2.5-flash', 'planned': 140, 'recorded': len(qa),
               'statuses': dict(Counter(r.get('status') for r in qa.values())),
               'errors': dict(Counter(r.get('error_code') for r in qa.values() if r.get('status') == 'error'))},
        'product': {'model': 'gemini-3-flash', 'planned': 6, 'finished': len(completed),
                    'statuses': dict(Counter(r.get('status') for r in completed)),
                    'cases': [{k: r.get(k) for k in ['key', 'status', 'wall_ms', 'observed_input_tokens', 'observed_output_tokens']}
                              | {'task_statuses': dict(Counter(t.get('status') for t in r.get('team_tasks', [])))} for r in product.values()]},
        'action_format_diagnostics': {'observed_http_200': len(diagnostics),
            'typed_action_errors': sum(bool(r.get('typed_action_error_type')) for r in diagnostics),
            'finish_reasons': dict(Counter(r.get('finish_reason') for r in diagnostics))},
        'baseline_results_not_replaced': True, 'quality_passed': None}
    if pending:
        result['current_request'] = {k: pending[-1].get(k) for k in ['model', 'key', 'at_utc']}
    if len(qa) == 140:
        import sys
        sys.path[:0] = [str(HERE / 'official'), str(HERE / 'harness')]
        import public_qa_final as official
        from scoped_analysis_20261203 import qa_statistics
        scorer = official.load_scorer(HERE / 'official')
        result['qa']['methods'], _ = qa_statistics(list(qa.values()), set(qa), scorer)
    target = root / 'POSTFIX_STATUS.json'
    tmp = target.with_suffix('.tmp')
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(target)
    print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
