"""Explicitly authorized one-send account probes, then pinned vision continuation."""
import asyncio
from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

import multimodel_20261203 as base

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SCOPED = RESULTS / "multimodel_20261203_v6_scoped1"
ROOT = RESULTS / "multimodel_20261203_v6_accounts3"
PARENTS = [RESULTS / "multimodel_20261203_v6", RESULTS / "multimodel_20261203_v6_recovery1", SCOPED,
           RESULTS / "multimodel_20261203_v6_completion2"]
MODEL = "gemini-3.1-flash-image"
BRANCH_SEND_CAP = 240


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def image_sends():
    return sum(r.get("model") == MODEL for p in RESULTS.glob("multimodel_20261203_v*/physical_sends.jsonl")
               for r in base.rows(p))


async def main():
    import httpx
    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
    from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope

    if Path.cwd() != Path('/app'):
        raise RuntimeError('RUN_FROM_APP')
    ROOT.mkdir(exist_ok=True)
    with ExitStack() as stack:
        for parent in [*PARENTS, ROOT]:
            lock = stack.enter_context((parent / 'runner.lock').open('a'))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (ROOT / 'job.json').exists():
            raise RuntimeError('ACCOUNT_PROBE_ATTEMPT_ALREADY_EXISTS_NO_REPLAY')
        frozen = read(PARENTS[0] / 'locked_protocol.json')
        hashes = {str(p.relative_to('/app')): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(Path('/app/app').rglob('*.py'))}
        if hashes != frozen['source_hashes']:
            raise RuntimeError('BASELINE_SOURCE_CHANGED')
        old_pin = read(SCOPED / 'account_preflight.json')['pinned_account_sha256']
        sample = read(SCOPED / 'scope_manifest.json')['question_subsampling']['selected_cases']
        expected = {'gemini-qa:' + c['case_id'] + ':' + method for c in sample
                    if c['modality'] != 'text' for method in ['B0', 'M02']}
        recorded = {r['key'] for p in PARENTS for r in base.rows(p / MODEL / 'qa.jsonl')}
        started = {r['key'] for p in PARENTS for r in base.rows(p / MODEL / 'calls_started.jsonl')}
        pending = expected - recorded - started
        base.write(ROOT / 'locked_protocol.json', {'model': MODEL, 'selected_qa_keys': sorted(pending),
            'original_pin_excluded': True, 'explicit_user_authorization': 'Try other authorized accounts; 2026-12-03',
            'probe_maximum_sends_per_account': 1, 'stop_probing_on_first_http_200': True,
            'continue_remaining_qa_with_winning_account_only': True, 'image_branch_send_cap_including_history': BRANCH_SEND_CAP,
            'same_model_inputs_budget_endpoint': True,
            'account_change_is_new_infrastructure_attempt_not_a_new_model_comparison': True,
            'source_hashes_verified': True, 'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
        base.write(ROOT / 'job.json', {'pid': os.getpid(), 'started_at_utc': base.stamp(),
                                     'model': MODEL, 'status': 'running', 'selected_pairs': len(pending)})
        base.ROOT = ROOT
        base.choose_model(MODEL)
        probing = True

        async def guard(client, request, **kwargs):
            if 'generatecontent' in request.url.path.lower():
                key = base.campaign.CURRENT['key']
                if image_sends() >= BRANCH_SEND_CAP or (not probing and key not in pending):
                    raise RuntimeError('VISION_SCOPE_OR_BRANCH_SEND_CAP')
                base.append(ROOT / 'account_attribution.jsonl', {'key': key, 'at_utc': base.stamp(),
                    'logical_id': base.CURRENT_SEND['logical_id'],
                    'account_sha256': hashlib.sha256(str(base.ACCOUNT.id).encode()).hexdigest()})
            response = await base.guard(client, request, **kwargs)
            if probing and 'generatecontent' in request.url.path.lower() and response.status_code == 503:
                # Prevent base.complete's retry loop: one physical probe only.
                base.open_circuit(MODEL, 'ACCOUNT_PROBE_HTTP_503')
            return response

        base.ORIGINAL_SEND = httpx.AsyncClient.send
        stack.enter_context(patch.object(httpx.AsyncClient, 'send', guard))
        stack.enter_context(patch.object(cc, 'CLOUDCODE_FALLBACK_URLS', cc.CLOUDCODE_FALLBACK_URLS[:1]))
        base.MANAGER = await cc.init_cloudcode_manager()
        winner = None
        try:
            async with AsyncSessionLocal() as db:
                user = await db.get(User, base.UUID(base.campaign.OWNER))
                if user is None:
                    raise RuntimeError('AUTHORIZED_OWNER_MISSING')
                async with user_ai_provider_scope(db, user):
                    accounts = [a for a in base.MANAGER._accounts_for_request() if a.is_available
                                and hashlib.sha256(str(a.id).encode()).hexdigest() != old_pin]
            # A non-full metadata reading is evidence of some past activity,
            # not a guarantee. Use a fixed ordering and never rank by answer score.
            accounts.sort(key=lambda a: (a.get_model_quota(MODEL) >= 100,
                                        hashlib.sha256(str(a.id).encode()).hexdigest()))
            base.emit('account_probe_started', model=MODEL, authorized_other_accounts=len(accounts))
            for account in accounts:
                tag = hashlib.sha256(str(account.id).encode()).hexdigest()
                base.ACCOUNT = account
                base.CIRCUITS.clear()
                base.suites.CIRCUIT = None
                base.NEXT_SEND = time.monotonic() + 5
                base.campaign.CURRENT['key'] = 'account-probe:' + tag[:12]
                before = len(base.rows(ROOT / 'http_outcomes.jsonl'))
                try:
                    await base.complete([{'role': 'user', 'content': 'Reply with just OK.'}], max_tokens=32)
                except Exception as exc:
                    error_type = type(exc).__name__
                else:
                    error_type = None
                outcomes = base.rows(ROOT / 'http_outcomes.jsonl')[before:]
                status = outcomes[-1].get('http_status') if outcomes else None
                base.append(ROOT / 'account_probe_results.jsonl', {'account_sha256': tag,
                    'model': MODEL, 'physical_sends': len(outcomes), 'http_status': status,
                    'error_type': error_type, 'at_utc': base.stamp()})
                base.emit('account_probe_result', account_tag=tag[:12], model=MODEL,
                          http_status=status, physical_sends=len(outcomes))
                if status == 200 and error_type is None:
                    winner = account
                    break
                if status in [401, 403] or (status is None):
                    break
                if status == 503:
                    # Capacity failure is not proof that a different account helps.
                    # Honor its admission deadline instead of rotating around it.
                    base.emit('probe_stopped_service_capacity', model=MODEL,
                              retry_not_before_utc=datetime.fromtimestamp(
                                  time.time() + max(0, base.NEXT_SEND-time.monotonic()), timezone.utc).isoformat())
                    break
            if winner is None:
                base.emit('account_probe_finished_no_success', tested=len(base.rows(ROOT / 'account_probe_results.jsonl')))
                return
            base.write(ROOT / 'account_preflight.json', {'pinned_account_sha256': hashlib.sha256(str(winner.id).encode()).hexdigest(),
                'pin_basis': 'first successful authorized alternate-account probe', 'model': MODEL,
                'prior_account_failures_preserved': True})
            probing = False
            base.CIRCUITS.clear()
            base.suites.CIRCUIT = None
            real_existing = base.campaign.existing
            all_cases = read(HERE / base.PLAN_NAME)['cases']
            full_keys = {'gemini-qa:' + c['case_id'] + ':' + m for c in all_cases for m in ['B0', 'M02']}

            def existing(name):
                result = real_existing(name)
                if name == 'attempts.jsonl':
                    result += [{'phase': 'qa', 'key': k, 'excluded_by_locked_scope': True} for k in full_keys - pending]
                return result

            async def complete(messages, **kwargs):
                wait = max(0, base.NEXT_SEND - time.monotonic())
                if wait:
                    base.emit('queue_cooldown', model=MODEL, seconds=round(wait, 2))
                    await asyncio.sleep(wait)
                return await base.complete(messages, **kwargs)

            stack.enter_context(patch.object(base.campaign, 'existing', existing))
            base.suites.complete = complete
            base.suites.mmqa_inputs = base.mmqa_inputs
            base.emit('vision_continuation_started', model=MODEL, selected=len(pending))
            await base.suites.qa_suite()
        finally:
            await base.MANAGER.close()
            base.emit('account_continuation_finished', model=MODEL,
                      qa_recorded=len(base.rows(ROOT / MODEL / 'qa.jsonl')),
                      probe_calls=len(base.rows(ROOT / 'account_probe_results.jsonl')),
                      image_branch_total_sends=image_sends(), circuits=base.CIRCUITS)


if __name__ == '__main__':
    asyncio.run(main())
