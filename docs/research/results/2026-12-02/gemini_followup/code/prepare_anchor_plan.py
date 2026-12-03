"""Freeze new evidence rankings without changing question or candidate selection."""
import copy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
parent = HERE / 'container/locked_mmqa_plan.json'
replay = HERE / 'runs/anchor_candidate_20261202_v2/raw_policy_replay.jsonl'
source = HERE / 'hybrid_retriever_candidate.py'
rows = {r['case_id']: r for r in map(json.loads, replay.read_text(encoding='utf-8').splitlines())}
plan = copy.deepcopy(json.loads(parent.read_text(encoding='utf-8')))
for case in plan['cases']:
    selected = rows[case['case_id']]['after_keys']
    assert len(selected) <= 5
    assert len(set(map(tuple, selected))) == len(selected)
    assert set(map(tuple, selected)) <= set(map(tuple, case['candidate_keys']))
    case['retrieved_keys'] = selected
plan['parent_plan_sha256'] = hashlib.sha256(parent.read_bytes()).hexdigest()
plan['ranking'] = 'native_hybrid_rrf_with_agreed_text_anchor_v1'
plan['ranking_policy_source_sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
plan['ranking_replay_sha256'] = hashlib.sha256(replay.read_bytes()).hexdigest()
plan['scientific_scope'] = 'New cloud development cohort using replayed candidate-scoped ranks; not held-out full-corpus retrieval'
plan['parent_manifests_are_historical'] = True
plan['active_source_and_harness_lock'] = 'See the new cohort locked_protocol.json'
target = HERE / 'locked_mmqa_anchor_v3_plan.json'
serialized = json.dumps(plan, ensure_ascii=False, indent=2).encode('utf-8')
if target.exists() and target.read_bytes() != serialized:
    raise RuntimeError('FROZEN_PLAN_CHANGED')
target.write_bytes(serialized)
print(json.dumps({'questions': len(plan['cases']), 'changed_rankings': sum(
    c['retrieved_keys'] != p['retrieved_keys'] for c, p in zip(plan['cases'], json.loads(parent.read_text(encoding='utf-8'))['cases'])),
    'selection_uses_gold': False, 'model_calls': 0, 'plan_sha256': hashlib.sha256(serialized).hexdigest()}))
