"""Read-only campaign telemetry. No provider, database, or private prompt access."""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'results' / 'multimodel_20261203_v6'
MODELS = ['gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-2.5-flash-thinking',
          'gemini-3-flash', 'gemini-3.1-flash-lite', 'gemini-3.5-flash-lite', 'gemini-3.1-flash-image']


def read(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []


job = read(ROOT / 'job.json', {})
process = Path('/proc') / str(job.get('pid', -1)) / 'status'
state = next((s.split(':', 1)[1].strip() for s in process.read_text().splitlines() if s.startswith('State:')), 'missing') if process.exists() else 'missing'
running = state != 'missing' and not state.startswith('Z')
outcomes = lines(ROOT / 'http_outcomes.jsonl')
circuits = read(ROOT / 'circuits.json', {})
cohorts = []
for model in MODELS:
    directory = ROOT / model
    product = read(directory / 'product' / 'state.json', {})
    cases = product.get('cases', [])
    completed = [case for case in cases if case.get('status') != 'started']
    qa = lines(directory / 'qa.jsonl')
    critic = lines(directory / 'critic.jsonl')
    policy = lines(directory / 'policy.jsonl')
    calls = lines(directory / 'calls.jsonl')
    product_rows = [{k: r.get(k) for k in ('key', 'task_id', 'method', 'status', 'wall_ms', 'observed_input_tokens', 'observed_output_tokens')}
                    | {'task_statuses': dict(Counter(t['status'] for t in r.get('team_tasks', [])))} for r in cases]
    cohorts.append({'model': model, 'qa_attempted': len(qa), 'qa_planned': 240 if model.endswith('-image') else 280,
        'qa_statuses': dict(Counter(r['status'] for r in qa)),
        'critic_attempted': len(critic), 'critic_planned': 0 if model.endswith('-image') else 150,
        'critic_valid': sum(r['status'] == 'valid' for r in critic),
        'policy_attempted': len(policy), 'policy_planned': 0 if model.endswith('-image') else 32,
        'policy_constraint_passed': sum(r.get('passed', False) for r in policy),
        'product_finished': len(completed), 'product_planned': 0 if model.endswith('-image') else 8,
        'product_cases': product_rows, 'product_statuses': dict(Counter(r['status'] for r in completed)),
        'logical_calls': len(calls), 'unknown_usage_calls': sum(r.get('usage') is None for r in calls),
        'input_tokens_recorded': sum((r.get('usage') or {}).get('input_tokens', 0) for r in calls),
        'output_tokens_recorded': sum((r.get('usage') or {}).get('output_tokens', 0) for r in calls),
        'circuit': circuits.get(model)})
all_coverage = all(all(c[a] == c[p] for a, p in [('qa_attempted', 'qa_planned'),
    ('critic_attempted', 'critic_planned'), ('policy_attempted', 'policy_planned'), ('product_finished', 'product_planned')]) for c in cohorts)
status = {'updated_at_utc': datetime.now(timezone.utc).isoformat(), 'campaign': 'multimodel_20261203_v6',
    'root_files': [p.name for p in ROOT.iterdir() if p.is_file()],
    'status': 'running' if running else 'finished_inspect_quality' if all_coverage else 'stopped_incomplete',
    'running': running, 'coverage_complete': all_coverage, 'quality_passed': None,
    'note': 'Coverage or HTTP 200 is not evidence that answers are correct. Scores remain separated by model.',
    'provider_boundary': 'Pinned raw CloudCode ID; provider Auto selection is not being benchmarked.',
    'ui_provider_request_counters_include_these_raw_client_calls': False,
    'upstream_backend_version_independently_verified': False,
    'current_phase': read(ROOT / 'progress.json', {}),
    'physical_sends_current_cohort': len(lines(ROOT / 'physical_sends.jsonl')),
    'physical_sends_including_bootstrap': sum(len(lines(p)) for p in ROOT.parent.glob('multimodel_20261203_v*/physical_sends.jsonl')),
    'maximum_physical_sends': 12000,
    'http_statuses_current_cohort': dict(Counter(str(r.get('http_status', r.get('transport_error_type', 'unknown'))) for r in outcomes)),
    'cohorts': cohorts, 'end_to_end': {k: v for k, v in read(ROOT / 'end_to_end' / 'results.json', {}).items()
                                    if k in {'status', 'checks_passed', 'checks_total', 'provider_calls', 'human_participants', 'learning_gain_measured'}},
    'offline_budget': read(ROOT / 'offline' / 'budget_summary.json', {}),
    'offline_policy': {k: v for k, v in read(ROOT / 'offline' / 'offline_policy.json', {}).items() if k in {'total', 'passed', 'evaluation_type'}},
    'groups_not_new_live_model_runs': {'retrieval': 'Existing frozen retrieval evidence, plus fresh read-only warmup; not a new full 420-query retrieval benchmark.',
        'sakt': 'Existing unchanged learner-split benchmark; not retrained or presented as new.',
        'human_learning_gain': 'Not measured. Synthetic learners and fixture tests are not human participants.'}}
print(json.dumps(status, ensure_ascii=False), flush=True)
