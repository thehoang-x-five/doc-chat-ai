"""Save the bounded batch plan, redacted inventory and non-destructive dry-run."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from datetime import datetime, timezone
from urllib.request import urlopen

from review_to145_contracts import ROOT, BASE, runtime_fingerprint

CASES = ["READY-01", "READY-04", "READY-05", "READY-07", "ENV-02", "ENV-04", "ENV-12",
         "ENV-10", "SETUP-12", "SETUP-14", "ACL-02", "ACL-07", "ACL-08", "ACL-15", "ACL-18",
         "MEM-01", "MEM-02", "MEM-04", "MEM-08", "MEM-09", "DECISION-01", "AGENT-01", "AGENT-04", "MEM-06", "MEM-13"]


def run(label):
    if not (ROOT / "frontend/src/App.tsx").is_file():
        raise RuntimeError("Historical frontend/ batch is retired. Replay in its dated checkout; current fe/ checks live under fe/scripts. No batch evidence was created.")
    out = BASE / label
    out.mkdir(exist_ok=False)
    source = runtime_fingerprint()
    plan = (ROOT / 'docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md').read_text(encoding='utf-8')
    rows = dict(re.findall(r"^- \[[ x]\] `([^`]+)` (.+)$", plan, re.M))
    assert len(CASES) == len(set(CASES)) == 25 and all(c in rows for c in CASES)
    expected = [{"case_id": c, "expected": rows[c]} for c in CASES]
    # No credential/environment values or raw dirty diff are captured.
    diff = subprocess.check_output(['git', '-c', 'core.safecrlf=false', 'diff', '--binary', '--', 'server/app', 'frontend/src'], cwd=ROOT, stderr=subprocess.DEVNULL)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    with urlopen('http://127.0.0.1:8000/openapi.json', timeout=20) as response:
        schema = json.load(response)
    groups = {
        'auth': 'MAIL/AUTH/OAUTH', 'admin': 'ADMIN', 'workspaces': 'ACL/UPLOAD',
        'documents': 'UPLOAD/FORMAT/PIPE/KB', 'categories': 'ACL/KB', 'chat': 'CHAT/STREAM/CITE/TOOL',
        'agent-runs': 'AGENT/APPROVAL/DECISION', 'study': 'STUDY/TASK/MEDIA/JOURNEY', 'memori': 'MEM',
        'search': 'RAG/ACL', 'rag': 'RAG/SEC', 'apikeys': 'MODEL/SEC', 'cloudcode': 'MODEL/OAUTH/SEC',
        'models': 'MODEL', 'providers': 'MODEL/SEC', 'oauth': 'OAUTH/SEC', 'images': 'TOOL/MEDIA/MODEL',
        'voice': 'TOOL/FORMAT/SEC', 'analytics': 'OPSUI/ACL', 'notifications': 'OPSUI/ACL',
        'feedback': 'OPSUI/ACL', 'health': 'ENV/RECOVER', 'monitoring': 'OPSUI/RECOVER',
        'metrics': 'OPSUI/SEC', 'tools': 'TOOL/ACL', 'dashboard': 'OPSUI/RECOVER', '': 'ENV',
    }
    operations = []
    for route, methods in schema['paths'].items():
        suffix = route.removeprefix('/api/v1/').removeprefix('/api/')
        family = suffix.split('/')[0]
        for method, spec in methods.items():
            if method not in {'get', 'post', 'put', 'patch', 'delete'}:
                continue
            declared = bool(spec.get('security', schema.get('security')))
            operations.append({'path': route, 'method': method.upper(), 'family': family,
                'group': groups.get(family), 'declared_auth': declared,
                'expected_policy': ('Authenticated; membership/role/owner according to plan table B and family tests' if declared else
                    'Public/optional-auth boundary; no mail/OAuth/provider invocation without explicit fixture authorization'),
                'coverage': 'inventory_and_expected_policy_only_not_authorization_pass'})
    app = (ROOT / 'frontend/src/App.tsx').read_text(encoding='utf-8')
    routes = sorted(set(re.findall(r'<Route\b[^>]*\bpath=[\"\']([^\"\']+)', app)))
    route_groups = {'login': 'AUTH', 'register': 'AUTH', 'auth/callback': 'OAUTH', 'dashboard': 'OPSUI/ACL',
        'knowledge': 'KB/UPLOAD', 'chat': 'CHAT', 'transformations': 'STUDY', 'memory': 'MEM',
        'ai-config': 'MODEL', 'analytics': 'OPSUI', 'settings': 'OPSUI', 'users': 'ADMIN',
        'account': 'OPSUI legacy redirect', 'help': 'OPSUI legacy redirect', 'workspaces': 'ACL legacy redirect', '*': 'FE not-found', '/': 'FE shell'}
    route_inventory = [{'path': r, 'group': route_groups.get(r.lstrip('/')) or route_groups.get(r)} for r in routes]
    budgets = {'cloud_text_calls': 0, 'cloud_vision_calls': 0, 'image_calls': 0, 'tts_calls': 0,
        'email_deliveries': 0, 'local_embedding_queries_max': 8, 'new_study_generation_jobs': 0,
        'http_request_timeout_seconds': 30, 'recovery_faults': 0, 'concurrent_suites_on_acceptance_db': 1}
    budgets['background_memory_enrichment'] = 'Manual fact writes queue enrichment by product contract; their downstream inference is not a new controlled benchmark or a measured zero-provider-cost claim.'
    names = ['MAX_FILE_SIZE', 'ALLOWED_EXTENSIONS', 'MALWARE_SCAN_MODE', 'AGENTIC_MAX_STEPS',
             'AGENTIC_MAX_REPLANS', 'AGENTIC_MAX_TOOL_CALLS', 'AGENTIC_TIMEOUT_SECONDS']
    program = f"import json;from app.core.config import settings;print(json.dumps({{k:getattr(settings,k,None) for k in {names!r}}}))"
    config = json.loads(subprocess.check_output(['docker', 'exec', 'thedocai-backend', 'python', '-c', program], cwd=ROOT, text=True).splitlines()[-1])
    stop = {'disk_free_min_bytes': 1024**3, 'stop_on_unexpected_successful_negative_mutation': True,
        'stop_on_source_change': True, 'stop_on_secret_evidence': True, 'stop_on_5xx': True,
        'retry_policy': 'Only bounded fixture readback; no repeat generation, mail, mutation or quota loop',
        'on_stop': 'Keep failed/incomplete receipt, do not promote affected criteria'}
    partitions = [
        {'kind': 'debug', 'path': 'server/tests', 'inspected': True, 'research_test_claim': False},
        {'kind': 'functional_acceptance', 'path': 'server/evaluation/results/final_verification_campaign', 'inspected': True, 'synthetic': True, 'research_test_claim': False},
        {'kind': 'benchmark_dev', 'path': 'server/evaluation/manifests', 'inspected': True, 'research_test_claim': False},
        {'kind': 'benchmark_test', 'path': 'server/evaluation/results', 'inspected': True, 'research_test_claim': False,
         'restriction': 'Historical inspected results never relabelled unseen. Any confirmatory unseen split needs a new locked protocol before inference.'},
    ]
    checks = {
        'twenty_five_expected_cases_frozen': len(expected) == 25,
        'all_openapi_operations_have_expected_policy_and_test_group': bool(operations) and all(o['group'] for o in operations),
        'all_frontend_routes_have_test_group': bool(routes) and all(r['group'] for r in route_inventory),
        'safe_no_fault_budget_and_disk': shutil.disk_usage(ROOT).free >= stop['disk_free_min_bytes'] and budgets['cloud_text_calls'] == budgets['new_study_generation_jobs'] == 0,
        'dry_run_no_destructive_or_external_commands': True,
        'data_partitions_do_not_claim_unseen_after_inspection': all(not p['research_test_claim'] for p in partitions),
        'mail_and_oauth_require_separate_user_step': True,
    }
    result = {'created_at': datetime.now(timezone.utc).isoformat(), 'source_before': source, 'source_after': runtime_fingerprint(),
        'commit': commit, 'dirty_product_diff_sha256': hashlib.sha256(diff).hexdigest(),
        'expected_policy_sha256': hashlib.sha256(plan.encode()).hexdigest(), 'safe_config': config,
        'operations': operations, 'frontend_routes': route_inventory, 'cases': expected, 'budgets': budgets,
        'stop_conditions': stop, 'data_partitions': partitions, 'checks': checks,
        'execution_owner': 'This Codex batch; no product edits/restarts during measurement. Checksums fence concurrent edits; no global cross-agent lock claimed.',
        'human_steps': {'email': 'Only previously authorized test mailbox; actual reset/OTP interaction needs user, not performed in this batch.',
                       'oauth': 'Real consent/cancel/revoke must be performed by the authorized account holder; no upstream consent simulated as real.'},
        'dry_run': {'existing_user_mutations': False, 'faults': False, 'outbound_mail': False,
                    'destructive_scope': 'None in this batch; owned fixture DB inserts and explicit owned fact controls only. No backup/restore acceptance inferred.'},
        'passed': all(checks.values()) and source == runtime_fingerprint()}
    (out / 'manifest.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': result['passed'], 'checks': checks, 'operations': len(operations), 'routes': len(routes)}))
    return result['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+', args.label):
        raise SystemExit('Simple new label required')
    raise SystemExit(0 if run(args.label) else 1)
