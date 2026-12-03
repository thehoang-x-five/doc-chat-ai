"""Collect frozen results and build descriptive tables; never generate answers."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
STAGE = HERE / 'runs' / 'multimodel_20261203_v6'
DEST = Path(r'C:\Users\THINKPAD\Documents\GitHub\doc-chat-ai\docs\research\results\2026-12-03\multimodel_cloud')
CONTAINER = '/tmp/thedocai-mixed-evaluation-20261201/results/multimodel_20261203_v6'
MODELS = ['gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-2.5-flash-thinking',
          'gemini-3-flash', 'gemini-3.1-flash-lite', 'gemini-3.5-flash-lite', 'gemini-3.1-flash-image']
STAGE.mkdir(parents=True, exist_ok=True)
DEST.mkdir(parents=True, exist_ok=True)
subprocess.run(['docker', 'cp', 'thedocai-backend:' + CONTAINER + '/.', str(STAGE)], check=True)


def read(path, default):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else default


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []


status = read(STAGE / 'STATUS.json', {})
summary = read(STAGE / 'summary.json', {})
statistics = summary.get('statistics', [])
for row in statistics:
    if row.get('group') == 'policy_synthetic' and row.get('attempted', 0) < row.get('planned', 32):
        row['passed_all_planned'] = None
        row['scores_pending_full_coverage'] = True
for name in ['locked_protocol.json', 'summary.json', 'retrieval_warmup.json', 'physical_sends.jsonl', 'http_outcomes.jsonl']:
    path = STAGE / name
    if path.exists():
        if path.suffix == '.jsonl':
            lines(path)
        else:
            read(path, {})
        shutil.copy2(path, DEST / name)
for model in MODELS:
    source = STAGE / model
    destination = DEST / model
    destination.mkdir(exist_ok=True)
    for name in ['qa.jsonl', 'critic.jsonl', 'policy.jsonl', 'calls.jsonl', 'calls_started.jsonl', 'attempts.jsonl', 'pilot.json']:
        path = source / name
        if path.exists():
            lines(path) if path.suffix == '.jsonl' else read(path, {})
            shutil.copy2(path, destination / name)
    # Publish metrics only. Private actor context and raw tool arguments do not
    # belong in research documentation, even if a serving trace regresses.
    state = read(source / 'product' / 'state.json', {})
    cases = []
    for row in state.get('cases', []):
        cases.append({k: row.get(k) for k in ['key', 'task_id', 'method', 'status', 'answer_quality',
            'wall_ms', 'calls_start', 'calls_end', 'observed_input_tokens', 'observed_output_tokens']}
            | {'tasks': [{k: task.get(k) for k in ['task_key', 'status', 'phase', 'reason']}
                         for task in row.get('team_tasks', [])]})
    (destination / 'product_metrics.json').write_text(json.dumps({'case_families': 2, 'quality_scoring': 'not_independent_human_scoring', 'cases': cases}, indent=2), encoding='utf-8')
for folder in ['offline', 'end_to_end', 'reproduction']:
    if (STAGE / folder).exists():
        shutil.copytree(STAGE / folder, DEST / folder, dirs_exist_ok=True)
for name in ['test_multimodel_transport.py', 'test_cloudcode_token_usage.py', 'test_cloudcode_actor_json.py',
             'cloudcode_provider_candidate.py', 'vision_authorized.py', 'learner_integration_20261203.py',
             'multimodel_status_20261203.py', 'collect_multimodel_20261203.py', 'launch_multimodel_20261203.py']:
    target = DEST / 'reproduction' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(HERE / name, target)
for folder in ['harness', 'official']:
    local = STAGE / 'reproduction_dependencies' / folder
    local.mkdir(parents=True, exist_ok=True)
    subprocess.run(['docker', 'cp', 'thedocai-backend:/tmp/thedocai-mixed-evaluation-20261201/' + folder + '/.', str(local)], check=True)
    shutil.copytree(local, DEST / 'reproduction' / folder, dirs_exist_ok=True)

columns = sorted({key for row in statistics for key in row})
with (DEST / 'statistics.csv').open('w', newline='', encoding='utf-8-sig') as handle:
    writer = csv.DictWriter(handle, fieldnames=columns)
    writer.writeheader()
    writer.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in row.items()} for row in statistics)
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
workbook = Workbook()
sheet = workbook.active
sheet.title = 'Measured Results'
sheet.append(['CURRENT STATUS', status.get('status', 'inspect STATUS.json'), 'Coverage does not prove answer correctness'])
sheet.append(columns)
for row in statistics:
    sheet.append([json.dumps(row.get(k), ensure_ascii=False) if isinstance(row.get(k), (dict, list)) else row.get(k) for k in columns])
sheet.freeze_panes = 'C3'
for cell in sheet[2]:
    cell.font = Font(bold=True, color='FFFFFF')
    cell.fill = PatternFill('solid', fgColor='19546A')
for column in sheet.columns:
    letter = column[0].column_letter
    sheet.column_dimensions[letter].width = min(42, max(15, max(len(str(cell.value or '')) for cell in column[:3]) + 2))
    for cell in column:
        cell.alignment = Alignment(vertical='top', wrap_text=True)
workbook.save(DEST / 'RESULTS.xlsx')

os.environ['MPLCONFIGDIR'] = str(STAGE / 'matplotlib_cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
learner = read(STAGE / 'offline' / 'synthetic_learner' / 'summary.json', {})
metrics = learner.get('metrics', [])
if metrics:
    regimes = list(dict.fromkeys(r['regime'] for r in metrics))
    methods = list(dict.fromkeys(r['method'] for r in metrics))
    figure, axis = plt.subplots(figsize=(10, 5))
    for index, method in enumerate(methods):
        axis.bar([x + (index - 2) * .15 for x in range(len(regimes))],
                 [next(r['brier'] for r in metrics if r['method'] == method and r['regime'] == regime) for regime in regimes],
                 width=.14, label=method)
    axis.set_xticks(range(len(regimes)), regimes)
    axis.set_ylabel('Brier score (lower is better)')
    axis.set_title('Synthetic learner simulation: 600 learners, 24,000 events, no human participants')
    axis.legend(fontsize=8)
    figure.tight_layout()
    figure.savefig(DEST / 'synthetic_learner_brier.png', dpi=180)
    plt.close(figure)
qa = [r for r in statistics if r.get('group') == 'qa' and r.get('f1_all_planned') is not None]
if qa:
    labels = [r['model'] + '\n' + r['method'] for r in qa]
    figure, axis = plt.subplots(figsize=(max(10, len(qa)), 5))
    axis.bar(range(len(qa)), [r['f1_all_planned'] * 100 for r in qa])
    axis.set_xticks(range(len(qa)), labels, rotation=65, ha='right', fontsize=8)
    axis.set_ylabel('Official MMQA F1 (%)')
    axis.set_title('Fully attempted cohorts only; errors and abstentions score zero')
    axis.set_ylim(0, 100)
    figure.tight_layout()
    figure.savefig(DEST / 'mmqa_f1.png', dpi=180)
    plt.close(figure)
notice = {'status': status.get('status'), 'coverage_complete': status.get('coverage_complete', False),
    'quality_passed': None, 'human_learning_gain_measured': False,
    'raw_routing_model_id_pinned_within_comparison': True,
    'upstream_backend_version_independently_verified': False,
    'production_auto_model_selection_evaluated': False,
    'ui_provider_request_counters_include_raw_client_calls': False,
    'main_review_workbook_replaced': False,
    'note': 'Model IDs are CloudCode routing identifiers, not a claim of seven independent architectures. Raw failures remain in the measured records. Product tasks have only two known development families. No held-out Team superiority or human learning effect is implied.',
    'token_accounting_reference': 'https://aistudio.google.com/api-reference/generate-content#Resource:GenerateContentResponse'}
(DEST / 'INTERPRETATION.json').write_text(json.dumps(notice, indent=2), encoding='utf-8')
print(json.dumps({'published': str(DEST), 'statistic_rows': len(statistics), 'coverage_complete': notice['coverage_complete']}), flush=True)
