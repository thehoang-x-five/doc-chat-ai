"""Explicit evidence gate for 25 scoped readiness, API, browser and logic criteria."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET

from prepare_to170_batch import CASES
from review_to145_contracts import ROOT, BASE, fingerprint, runtime_fingerprint, load

PATHS = {
    'preflight': '20261101_to170_preflight_v4/manifest.json',
    'setup': '20261101_to170_live_v3/setup.json', 'api': '20261101_to170_live_v3/api.json',
    'browser': '20261101_to170_browser_v3/probe.json',
    'supplement': '20261101_to170_supplement_v1/probe.json',
    'pending': '20261101_to170_pending_v2/probe.json', 'graph': '20261101_to170_graph_v1/probe.json',
    'contract': '20261101_to170_gate_v1/probe.json', 'cleanup': '20261101_to170_cleanup_v1/probe.json',
    'backend': '20261101_to170_contracts_v1/receipt.json',
    'conversation_bulk': '20261025_remaining_api_v2/api.json',
    'backup': '20261101_to170_backup_v1/receipt.json',
}
PREPARATION = {'READY-01', 'READY-04', 'READY-05', 'READY-07', 'ENV-02', 'ENV-04', 'ENV-10', 'ENV-12', 'SETUP-12', 'SETUP-14'}
SCOPES = {
    'READY-01': 'Current application/config/commit/diff hashes and 238 mounted operation inventory saved; no raw environment or secret diff published. Readiness snapshot, not a reproducible benchmark corpus lock.',
    'READY-04': '25 explicit expected records and all 238 mounted operations/17 FE routes have planned policy/test-group mapping. Preparation for subsequent full campaigns; not a claim every operation has been authorized/tested or that this late manifest preceded earlier pilots.',
    'READY-05': 'Bounded per-batch text/vision/image/TTS/mail/generation budget and request/deadline/stop rules written. No intentional cloud Study generation; ordinary manual-memory enrichment is explicitly outside a measured zero-cost claim.',
    'READY-07': 'Non-destructive dry-run checks explicit new fixture IDs and retained errors; no fault, reset, external email or existing-user writes. Backup/restore remains separate and unaccepted.',
    'ENV-02': 'One named execution owner and stable source hashes across measured receipts; no product edits/restart in this batch. Not a distributed ownership lock for other agents.',
    'ENV-04': 'All mounted OpenAPI methods and FE routes mapped to test groups, including tools/dashboard and legacy redirects. Inventory completeness is not full auth/page-state acceptance.',
    'ENV-12': 'Stop policy covers source change, unexpected allowed negative mutation, 5xx, secret output, disk and time limits; incomplete/failed receipts retained, not relabelled success.',
    'ENV-10': 'Private pg_dump of the disposable acceptance DB restored into a newly created isolated DB; schema version and selected row counts match. No product DB reset or serving volumes touched. Preparation for isolated tests, not a full serving DB/MinIO/Neo4j disaster-recovery acceptance.',
    'SETUP-12': 'Functional/debug/dev/inspected-test roles explicitly separated; historical inspected outputs never claimed unseen. No new confirmatory split or leakage-free benchmark claimed.',
    'SETUP-14': 'Actual mailbox/reset/OAuth consent steps assigned to authorized user; no inbox access or upstream consent fake in this batch.',
    'ACL-02': 'Real create/rename/reload, whitespace/empty/256-char rejection and allowed duplicate display names; distinct UUID/owner/membership/count maintained.',
    'ACL-07': 'Outsider valid UUIDs for workspace/document/chunk/conversation/artifact/quiz/deck/AgentRun/notification denied or return no scoped content. Explicit seeded terminal run is not a completed Agent execution.',
    'ACL-08': 'Mixed allowed/foreign Memory, Study and earlier conversation bulk requests reject atomically; own and foreign DB rows remain unchanged.',
    'ACL-15': 'Real authenticated default resolution chooses only caller membership; no-membership returns 404, anonymous returns 401; no global default bypass.',
    'ACL-18': 'Actual denied requests in the defined mutation group preserve facts/document/job/artifact/conversation snapshots, including mixed bulk. No claim that a hidden button proves backend authorization.',
    'MEM-01': 'Browser switches memory/study/memory and creates each correct memory_type/source_type, reloads filter and excludes other-type items. Valid fixture session injection, not a new login test.',
    'MEM-02': 'Real API VI/EN long manual note and invalid type/empty/importance checks; real browser creates both types and reloads. No tag feature advertised or inferred; background enrichment readiness not claimed.',
    'MEM-04': 'Repeated pin/unpin restores 6.5 importance via API; importance update persists, memory_type stable. Browser pin/unpin restores its original 1.0 score after actual HTTP/DB readbacks.',
    'MEM-08': 'Real staged candidate absent from active store, actual recall facts and canonical graph before approval. Echoed request query is not mistaken for a returned fact; graph extraction itself not evaluated.',
    'MEM-09': 'Real wrong-owner candidate ID, reject, approve and duplicate approve; one active fact at chosen importance, reject creates none. Separate direct service regression in isolated DB.',
    'DECISION-01': 'Actual quiz/card API answers create observations for the authenticated learner, correct workspace/concept/source and server score, not the artifact creator/workspace owner. Synthetic learner, not educational-effectiveness evidence.',
    'AGENT-01': 'Actual Coordinator typed plans for comparison/exact formula/learning goal retain objective, task contracts/dependencies and final Critic. Bounded rule-based planner is described honestly, not a newly trained autonomous model.',
    'AGENT-04': 'Registry schema/version/input/output/timeout/retry/idempotency plus plan capability and adapter scope checked by exact regressions and real scoped source API controls. Process-local cache does not replace durable leases.',
    'MEM-06': 'Actual save/scheduling gate queues once for durable VI/EN signals, zero for summary/greeting; correct caller/trigger. DB and task delivery are explicitly labelled doubles; no successful worker extraction or new live conversation generation inferred.',
    'MEM-13': 'Two-user canonical graph/link fixture: deleting one fact keeps shared edge, final fact removes only that edge, other user edge/fact survive. Real delete API plus PostgreSQL; not Neo4j extraction or graph semantic quality.',
}


def verify():
    from verification_source_impact import source_matches
    data = {key: load(BASE / path) for key, path in PATHS.items()}
    runtime = data['setup']['source_after']
    assert source_matches(runtime, runtime_fingerprint(), 'runtime')
    pre = data['preflight']
    assert pre['passed'] and pre['source_before'] == pre['source_after'] == runtime
    assert len(pre['cases']) == len(set(CASES)) == len(SCOPES) == 25
    assert {r['case_id'] for r in pre['cases']} == set(SCOPES) == set(CASES)
    assert len(pre['operations']) == 238 and len(pre['frontend_routes']) == 17
    assert all(r['group'] and r['expected_policy'] for r in pre['operations'])
    assert all(r['group'] for r in pre['frontend_routes']) and all(pre['checks'].values())
    assert pre['safe_config']['MAX_FILE_SIZE'] == 50 * 1024 * 1024
    assert all(pre['budgets'][k] == 0 for k in ('cloud_text_calls', 'cloud_vision_calls', 'image_calls', 'tts_calls', 'email_deliveries', 'new_study_generation_jobs'))
    assert pre['stop_conditions']['stop_on_secret_evidence'] and pre['stop_conditions']['stop_on_source_change']
    assert pre['dry_run']['existing_user_mutations'] is False and pre['dry_run']['faults'] is False
    assert len(pre['data_partitions']) == 4 and all(not p['research_test_claim'] for p in pre['data_partitions'])
    assert set(pre['human_steps']) == {'email', 'oauth'}
    assert data['setup']['passed'] and data['setup']['source_before'] == data['setup']['source_after'] == runtime
    api = data['api']
    assert api['error_type'] is None and api['failed_subchecks'] == 0 and len(api['results']) == 55
    assert all(c['status'] == 'PASS' for c in api['results'])
    assert len(set(data['setup']['fixture']['actors'].values())) == 4
    assert data['setup']['fixture']['seeded_not_ingested']
    for key, count in (('pending', 2), ('graph', 2), ('contract', 7)):
        d = data[key]
        assert d['passed'] and d.get('error_type') is None and d['source_before'] == d['source_after'] == runtime
        assert len(d['checks']) == count and all(c.get('status') == 'PASS' if 'status' in c else c['passed'] for c in d['checks'])
    supplement = data['supplement']
    assert supplement['error_type'] is None and supplement['sessions_revoked']
    assert supplement['source_before'] == supplement['source_after'] == runtime
    assert [c['name'] for c in supplement['checks'] if c['status'] == 'FAIL'] == ['pending_is_not_recalled_or_published_as_graph']
    assert all(c['status'] == 'PASS' for c in supplement['checks'][:4])
    assert data['pending']['checks'][0]['query_echo_present'] and data['pending']['checks'][0]['returned_fact_count'] == 0
    b = data['browser']
    assert b['passed'] and not b.get('error_type') and not b['errors'] and b['sessions_revoked']
    assert b['source_before'] == b['source_after']
    h = hashlib.sha256()
    for path in b['source_files']:
        h.update(path.encode()); h.update((ROOT / path).read_bytes())
    assert h.hexdigest() == b['source_after']
    assert len(b['checks']) == 11 and all(c['passed'] for c in b['checks']) and all(r['allowed'] for r in b['requests'])
    assert [c['kind'] for c in b['created']] == ['memory', 'study', 'memory'] and len(b['views']) == 2
    cleanup = data['cleanup']
    assert cleanup['passed'] and len(cleanup['rows']) == 12 and cleanup['source_before'] == cleanup['source_after'] == runtime
    assert all(r['passed'] and r['active_after'] == 0 for r in cleanup['rows'])
    backup = data['backup']
    assert backup['passed'] and backup['exit_code'] == 0 and backup['error_type'] is None
    assert backup['source_before'] == backup['source_after'] == runtime
    assert backup['source_database'] == 'thedocai_acceptance_20261024_r1'
    assert backup['isolated_restore_database'] == 'thedocai_acceptance_restore_20261101_to170'
    assert backup['counts_source'] == backup['counts_restored'] and backup['dump_private_do_not_distribute']
    dump = BASE / '20261101_to170_backup_v1/acceptance_only.private.dump'
    assert dump.stat().st_size == backup['dump_bytes'] and hashlib.sha256(dump.read_bytes()).hexdigest() == backup['dump_sha256']
    receipt = data['backend']
    assert receipt['exit_code'] == 0 and receipt['error_type'] is None
    assert receipt['source_before'] == receipt['source_after']
    assert source_matches(receipt['source_after'], fingerprint(), 'backend')
    directory = (BASE / PATHS['backend']).parent
    manifest = load(directory / 'manifest.json')
    assert manifest['suite'] == 'to170' and manifest['database'] == 'thedocai_acceptance_20261024_r1' and manifest['redis_db'] == 14
    tests = ET.parse(directory / 'tests.xml').getroot().findall('.//testcase')
    assert len(tests) == 320 and all(not any(t.find(tag) is not None for tag in ('failure', 'error', 'skipped')) for t in tests)
    required = {
        'tests.test_08_postprocess': ['test_conversation_fact_requires_approval', 'test_reject_conversation_fact_removes_candidate', 'test_fact_graph_evidence_keeps_shared_edge_until_last_fact_is_removed'],
        'tests.agentic.test_tool_registry_boundaries': ['test_tool_input_schema_rejects_before_handler', 'test_tool_output_validation_and_success_only_cache',
            'test_tool_timeout_cancels_handler_and_allows_bounded_retry', 'test_idempotency_cache_is_scoped_to_execution_context', 'test_parallel_duplicate_calls_reuse_one_successful_handler'],
        'tests.agentic.test_contracts_router_budget': ['test_p3_plan_validator_rejects_cycles_and_unregistered_tools', 'test_p3_supervisor_builds_valid_parallel_dag_with_mandatory_critic'],
        'tests.test_personal_surface_acceptance': ['test_invalid_quiz_attempt_does_not_mutate_assessment'],
    }
    for module, names in required.items():
        for name in names:
            assert any(t.attrib['classname'] == module and t.attrib['name'].split('[')[0] == name for t in tests), name
    # Existing conversation bulk atomic denial is a separate known scoped receipt.
    old = data['conversation_bulk']
    assert old['passed'] and old['source_before'] == old['source_after']
    assert any(c['name'] == 'mixed_scope_bulk_delete_keeps_both' and c['status'] == 'PASS' for c in old['checks'])
    expected = {r['case_id']: r['expected'] for r in pre['cases']}
    return {'passed': True, 'case_records': [{'case_id': c, 'expected': expected[c], 'scope': SCOPES[c],
            'evidence_kind': 'PREPARATION/INVENTORY' if c in PREPARATION else 'LIVE-API/BROWSER/INTEGRATION (scoped fixtures; labelled doubles where stated)'} for c in CASES],
        'test_count': len(tests), 'source_sha256': runtime, 'backend_fingerprint': receipt['source_after'],
        'receipt_hashes': {key: hashlib.sha256((BASE / path).read_bytes()).hexdigest() for key, path in PATHS.items()},
        'junit_sha256': hashlib.sha256((directory / 'tests.xml').read_bytes()).hexdigest(),
        'scope': '25 newly scoped criteria; ten are readiness/preparation, not ten product journeys. SETUP-03 was already accepted and is not counted again. No new Study generation, benchmark, production fault/load or human evidence.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', default='20261101_to170_review_v3')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+', args.label):
        raise SystemExit('Simple new label required')
    output = BASE / args.label
    output.mkdir(exist_ok=False)
    result = verify()
    (output / 'review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'criteria': len(result['case_records']), 'passed': result['passed'], 'tests': result['test_count']}))
