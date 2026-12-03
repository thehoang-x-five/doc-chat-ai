"""Separate post-fix cohort: same frozen QA inputs and actual product routes."""
import asyncio
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from unittest.mock import patch

import multimodel_20261203 as base
from qa_output_contract_20261203 import answer_schema, source_contract

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'results/multimodel_20261203_v7_structured4'
PARENT = ROOT.with_name('multimodel_20261203_v6_scoped1')
MAX_SENDS = 540
REAL_EXISTING = base.campaign.existing


def read(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


async def main():
    import httpx
    import product_local
    from app.services.agentic.actor_execution import parse_action
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc

    # The archived authenticated route harness requires its explicit full mode.
    sys.argv = [str(Path(__file__)), 'full']
    ROOT.mkdir(exist_ok=True)
    with ExitStack() as stack:
        lock = stack.enter_context((ROOT / 'runner.lock').open('a'))
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (ROOT / 'job.json').exists():
            raise RuntimeError('POSTFIX_ATTEMPT_ALREADY_STARTED_NO_REPLAY')
        selected_ids = {c['case_id'] for c in read(PARENT / 'scope_manifest.json')['question_subsampling']['selected_cases']}
        if len(selected_ids) != 70:
            raise RuntimeError('LOCKED_QUESTION_SCOPE_CHANGED')
        previous = ROOT.with_name('multimodel_20261203_v7_structured3')
        previous_cases = read(previous / 'gemini-3-flash/product/state.json', {}).get('cases', [])
        attempted_pairs = {r['key'] for r in previous_cases}
        pairs = {'CMP-01:agent', 'CMP-02:agent', 'CMP-01:team', 'CMP-02:team', 'CMP-01:team_nopeer', 'CMP-02:team_nopeer'} - attempted_pairs
        protocol = {'schema': 'structured-output-remeasurement:v1',
            'qa_model': 'gemini-2.5-flash', 'qa_question_ids': sorted(selected_ids), 'qa_pairs': 140,
            'qa_comparisons_same_model_and_inputs': True, 'qa_contract_changed_for_both_methods': True,
            'qa_parser_scorer_gold_unchanged': True, 'product_model': 'gemini-3-flash', 'product_pairs': sorted(pairs),
            'product_routes_actual_not_research_workflow_adapters': True,
            'maximum_new_sends': MAX_SENDS, 'campaign_total_send_cap': base.CAP,
            'product_budget': '64k input/10k output/8 tools/20 steps/240 seconds shared root',
            'no_retry_product': True, 'nonproduct_max_attempts': 3, 'same_pinned_account_as_parent': True,
            'image_not_rerun_after_user_stop_and_observed_account_quotas': True,
            'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'source_hashes': {str(p.relative_to('/app')): hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in sorted(Path('/app/app').rglob('*.py'))},
            'parent_baseline_preserved': True, 'not_a_heldout_new_benchmark': True}
        protocol['previous_postfix_attempt'] = previous.name
        protocol['previous_product_pairs_not_replayed'] = sorted(attempted_pairs)
        base.write(ROOT / 'locked_protocol.json', protocol)
        base.write(ROOT / 'job.json', {'pid': os.getpid(), 'started_at_utc': base.stamp(), 'status': 'running',
                                     'qa_pairs': 140, 'product_pairs': len(pairs), 'maximum_new_sends': MAX_SENDS})
        base.ROOT = ROOT
        base.write(ROOT / 'account_preflight.json', read(PARENT / 'account_preflight.json'))
        base.ORIGINAL_SEND = httpx.AsyncClient.send

        async def guard(client, request, **kwargs):
            generation = 'generatecontent' in request.url.path.lower()
            if generation:
                if len(base.rows(ROOT / 'physical_sends.jsonl')) + len(base.rows(previous / 'physical_sends.jsonl')) >= MAX_SENDS:
                    raise RuntimeError('POSTFIX_SEND_CAP')
                key = base.campaign.CURRENT['key']
                if key.startswith('product:'):
                    if key.removeprefix('product:') not in pairs or base.MODEL != 'gemini-3-flash':
                        raise RuntimeError('POSTFIX_PRODUCT_SCOPE_MISMATCH')
                elif not key.startswith('gemini-qa:') or key.split(':')[1] not in selected_ids or base.MODEL != 'gemini-2.5-flash':
                    raise RuntimeError('POSTFIX_QA_SCOPE_MISMATCH')
            response = await base.guard(client, request, **kwargs)
            if generation and response.status_code == 200:
                data = response.json()
                payload = data.get('response', data)
                candidates = payload.get('candidates') or [{}]
                raw = base.MANAGER._client._extract_content(data)
                schema_error = None
                if base.campaign.CURRENT['key'].startswith('product:'):
                    try:
                        parse_action(raw)
                    except ValueError as exc:
                        schema_error = type(exc).__name__
                base.append(ROOT / 'format_diagnostics.jsonl', {'key': base.campaign.CURRENT['key'],
                    'model': base.MODEL, 'finish_reason': candidates[0].get('finishReason'),
                    'visible_characters': len(raw), 'typed_action_error_type': schema_error,
                    'no_private_model_content_saved': True})
            return response

        stack.enter_context(patch.object(httpx.AsyncClient, 'send', guard))
        stack.enter_context(patch.object(cc, 'CLOUDCODE_FALLBACK_URLS', cc.CLOUDCODE_FALLBACK_URLS[:1]))
        base.MANAGER = await cc.init_cloudcode_manager()
        base.MODELS = ['gemini-2.5-flash', 'gemini-3-flash']
        try:
            base.emit('preflight_started')
            await base.preflight()
            # Actual product actors first, so QA service admission cannot starve them.
            base.choose_model('gemini-3-flash')
            with patch.object(product_local.runtime, 'complete', base.complete):
                for key in sorted(pairs):
                    if base.CIRCUITS.get(base.MODEL):
                        break
                    wait = max(0, base.NEXT_SEND - time.monotonic())
                    if wait:
                        base.emit('product_queue_admission', model=base.MODEL, seconds=round(wait, 2))
                        await asyncio.sleep(wait)
                    base.emit('phase_started', phase='product', key=key, model=base.MODEL)
                    try:
                        await product_local.run(model=base.MODEL, cohort_id='multimodel-20261203-v7-structured4',
                            selected_pairs={key}, allowed_provider_hosts={'daily-cloudcode-pa.googleapis.com', 'oauth2.googleapis.com'},
                            provider_boundary='same pinned CloudCode model; native typed schema; actual product routes')
                    except ConnectionError:
                        outcomes = [r for r in base.rows(ROOT / 'http_outcomes.jsonl') if r.get('key') == 'product:' + key]
                        last = outcomes[-1] if outcomes else {}
                        if last.get('http_status') not in [503, 429, 401, 403]:
                            raise
                        base.emit('product_case_transport_failure_retained', key=key,
                                  http_status=last['http_status'], replay=False)
            base.choose_model('gemini-2.5-flash')
            qa, plan, bundles = base.mmqa_inputs()
            plan = {**plan, 'cases': [c for c in plan['cases'] if c['case_id'] in selected_ids]}
            base.suites.mmqa_inputs = lambda: (qa, plan, bundles)
            original_messages = qa.messages_for

            def messages(case, evidence):
                value = original_messages(case, evidence)
                value[0] = {**value[0], 'content': value[0]['content'] + '\n' + source_contract(len(evidence))}
                return value

            original_generate = base.MANAGER._client.generate_content

            async def generate(*args, **kwargs):
                key = base.campaign.CURRENT['key']
                case_id, config = key.split(':')[1:]
                count = 0 if config == 'B0' else len(bundles[case_id]['evidence'])
                kwargs['response_schema'] = answer_schema(count)
                return await original_generate(*args, **kwargs)

            async def complete(messages, **kwargs):
                wait = max(0, base.NEXT_SEND - time.monotonic())
                if wait:
                    base.emit('queue_cooldown', model=base.MODEL, seconds=round(wait, 2))
                    await asyncio.sleep(wait)
                return await base.complete(messages, **kwargs)

            with patch.object(qa, 'messages_for', messages), patch.object(base.MANAGER._client, 'generate_content', generate):
                base.suites.complete = complete
                base.emit('phase_started', phase='qa', model=base.MODEL, planned=140)
                await base.suites.qa_suite()
        finally:
            await base.MANAGER.close()
            base.emit('postfix_runner_finished', physical_sends=len(base.rows(ROOT / 'physical_sends.jsonl')),
                      circuits=base.CIRCUITS, no_automatic_quality_pass=True)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except Exception as exc:
        frames = []
        tb = exc.__traceback__
        while tb:
            frames.append({'file': Path(tb.tb_frame.f_code.co_filename).name,
                           'function': tb.tb_frame.f_code.co_name, 'line': tb.tb_lineno})
            tb = tb.tb_next
        base.write(ROOT / 'runner_error.json', {'error_type': type(exc).__name__,
            'error_code': str(exc) if re.fullmatch('[A-Z0-9_]{1,100}', str(exc)) else None,
            'frames': frames, 'raw_error_or_private_content_not_recorded': True})
        raise SystemExit(1)
