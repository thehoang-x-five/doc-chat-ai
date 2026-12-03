"""Collect the scoped comparison without exposing private product histories."""
import csv
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
STAGE = HERE / "runs" / "multimodel_20261203_v6_scoped1"
DEST = Path(r"C:\Users\THINKPAD\Documents\GitHub\doc-chat-ai\docs\research\results\2026-12-03\multimodel_cloud\scoped1")
CONTAINER = "/tmp/thedocai-mixed-evaluation-20261201/results/multimodel_20261203_v6_scoped1"
STAGE.mkdir(parents=True, exist_ok=True)
DEST.mkdir(parents=True, exist_ok=True)
subprocess.run(['docker', 'exec', '-w', '/app', 'thedocai-backend', 'python',
                '/tmp/thedocai-mixed-evaluation-20261201/scoped_analysis_20261203.py'], check=True)
subprocess.run(["docker", "cp", "thedocai-backend:" + CONTAINER + "/.", str(STAGE)], check=True)
for name in ["scope_manifest.json", "half_scope_preflight.json", "scoped_summary.json", "scoped_analysis.json", "locked_protocol.json", "selection.json", "quality_followup.json",
             "physical_sends.jsonl", "http_outcomes.jsonl", "progress.json", "vision_scope60.json", "vision60_rows.jsonl", "vision60_cases.csv",
             "vision_scope_current.json", "vision_observed_rows.jsonl", "vision_observed_cases.csv"]:
    if (STAGE / name).exists():
        shutil.copy2(STAGE / name, DEST / name)
manifest = json.loads((STAGE / "scope_manifest.json").read_text(encoding="utf-8"))
for model in sorted({m for models in manifest["allocation"].values() for m in models}):
    source = STAGE / model
    destination = DEST / model
    destination.mkdir(exist_ok=True)
    for name in ["qa.jsonl", "critic.jsonl", "policy.jsonl", "calls.jsonl", "calls_started.jsonl", "attempts.jsonl"]:
        if (source / name).exists():
            shutil.copy2(source / name, destination / name)
    state = json.loads((source / "product/state.json").read_text(encoding="utf-8")) if (source / "product/state.json").exists() else {}
    cases = [{k: row.get(k) for k in ["key", "task_id", "method", "status", "wall_ms", "observed_input_tokens", "observed_output_tokens"]}
             | {"task_statuses": [t.get("status") for t in row.get("team_tasks", [])]}
             for row in state.get("cases", [])]
    (destination / "product_metrics.json").write_text(json.dumps({"cases": cases}, indent=2), encoding="utf-8")
    cloud_state_path = source / 'product_cloud_rerun/state.json'
    if cloud_state_path.exists():
        cloud_state = json.loads(cloud_state_path.read_text(encoding="utf-8"))
        cloud_metrics = [{k: row.get(k) for k in ['key', 'task_id', 'method', 'status', 'wall_ms',
                         'observed_input_tokens', 'observed_output_tokens']}
                         | {'task_statuses': [t.get('status') for t in row.get('team_tasks', [])]}
                         for row in cloud_state.get('cases', [])]
        (destination / 'product_cloud_rerun_metrics.json').write_text(
            json.dumps({'cases': cloud_metrics, 'provider': 'cloudcode'}, indent=2), encoding='utf-8')
attempt_paths = subprocess.run(['docker', 'exec', 'thedocai-backend', 'python', '-c',
    "import pathlib,json; root=pathlib.Path('/tmp/thedocai-mixed-evaluation-20261201/results'); print(json.dumps([p.parent.name.removeprefix('multimodel_20261203_v6_') for p in root.glob('multimodel_20261203_v6_accounts*/job.json')]))"],
    capture_output=True, text=True, encoding='utf-8', check=True)
for suffix in ['completion2', *json.loads(attempt_paths.stdout)]:
    attempt = 'multimodel_20261203_v6_' + suffix
    attempt_stage = STAGE.with_name(attempt)
    attempt_stage.mkdir(exist_ok=True)
    copied = subprocess.run(['docker', 'cp', 'thedocai-backend:' + CONTAINER.rsplit('/', 1)[0]
                             + '/' + attempt + '/.', str(attempt_stage)], capture_output=True)
    if copied.returncode:
        continue
    public = DEST.parent / suffix
    public.mkdir(exist_ok=True)
    for name in ['locked_protocol.json', 'job.json', 'progress.json', 'physical_sends.jsonl',
                 'http_outcomes.jsonl', 'account_probe_results.jsonl', 'quota_metadata_audit.json']:
        if (attempt_stage / name).exists():
            shutil.copy2(attempt_stage / name, public / name)
    for model in ['gemini-2.5-flash', 'gemini-3.1-flash-image']:
        model_public = public / model
        model_public.mkdir(exist_ok=True)
        for name in ['qa.jsonl', 'calls.jsonl', 'calls_started.jsonl', 'attempts.jsonl']:
            if (attempt_stage / model / name).exists():
                shutil.copy2(attempt_stage / model / name, model_public / name)
code = DEST / "reproduction"
code.mkdir(exist_ok=True)
for name in ["scoped_multimodel_20261203.py", "scope_allocation_20261203.py", "scoped_status_20261203.py",
             "launch_scoped_multimodel_20261203.py", "test_scope_allocation_20261203.py", "collect_scoped_multimodel_20261203.py",
             "scoped_analysis_20261203.py", "test_scoped_analysis_20261203.py", "test_half_scope_admission_20261203.py",
             "recover_multimodel_20261203.py", "recovery_rules_20261203.py", "multimodel_20261203.py", "product_local.py",
             "complete_scoped_qa_20261203.py", "scoped_completion_rules_20261203.py",
             "test_scoped_completion_rules_20261203.py", "probe_alternate_accounts_20261203.py", "audit_scoped_quota_20261203.py",
             "continue_authorized_accounts_20261203.py", "resume_authorized_accounts_20261203.py",
             "finalize_vision_scope60_20261203.py"]:
    shutil.copy2(HERE / name, code / name)
summary = json.loads((STAGE / "scoped_analysis.json").read_text(encoding="utf-8"))
statistics = []
for group in summary["groups"]:
    if group["phase"] == "qa":
        statistics.extend({"model": group["model"], "phase": "qa", **method} for method in group.get("methods", []))
    else:
        statistics.append({k: v for k, v in group.items() if k != 'cases'})
columns = sorted({key for row in statistics for key in row})
with (DEST / "statistics.csv").open("w", newline="", encoding="utf-8-sig") as handle:
    writer = csv.DictWriter(handle, fieldnames=columns)
    writer.writeheader()
    writer.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v for k, v in row.items()}
                     for row in statistics)
print(json.dumps({"published": str(DEST), "coverage_complete": summary["coverage_complete"], "quality_passed": None}), flush=True)
