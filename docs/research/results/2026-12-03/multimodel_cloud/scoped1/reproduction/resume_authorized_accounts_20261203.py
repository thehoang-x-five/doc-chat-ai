"""Resume untouched authorized accounts; leave manually blocked accounts alone."""
import asyncio
import hashlib
import os
from pathlib import Path
from unittest.mock import patch

import probe_alternate_accounts_20261203 as runner
from scoped_completion_rules_20261203 import account_attempt_paths, account_continuation_decision
from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc


async def main():
    prior = account_attempt_paths(runner.RESULTS)
    parents = [*runner.PARENTS, *prior]
    original_init = cc.init_cloudcode_manager
    controller = runner.RESULTS / 'authorized_account_continuation_20261203_v2.json'
    if controller.exists():
        raise RuntimeError('CONTROLLER_V2_ALREADY_STARTED')
    for parent in prior:
        job = runner.read(parent / 'job.json')
        status = Path('/proc') / str(job.get('pid', -1)) / 'status'
        if status.exists() and not any(line.startswith('State:') and 'Z (' in line for line in status.read_text().splitlines()):
            raise RuntimeError('PRIOR_ACCOUNT_WORKER_STILL_ACTIVE')
    expected = {'gemini-qa:' + c['case_id'] + ':' + m
                for c in runner.read(runner.SCOPED / 'scope_manifest.json')['question_subsampling']['selected_cases']
                if c['modality'] != 'text' for m in ['B0', 'M02']}
    runner.base.write(controller, {'started_at_utc': runner.base.stamp(), 'pid': os.getpid(),
        'maximum_additional_accounts': 10, 'model': runner.MODEL, 'image_branch_send_cap_including_history': 240,
        'skip_manual_validation_accounts_without_revalidation': True, 'no_replay': True,
        'controller_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    first_index = max(int(p.name.rsplit('accounts', 1)[1]) for p in prior) + 1
    last_reason = 'remaining_account_limit'
    for index in range(first_index, first_index + 10):
        recorded = {r['key'] for p in parents for r in runner.base.rows(p / runner.MODEL / 'qa.jsonl')}
        started = {r['key'] for p in parents for r in runner.base.rows(p / runner.MODEL / 'calls_started.jsonl')}
        if not expected - recorded - started:
            last_reason = 'no_unattempted_pairs'
            break
        if runner.image_sends() >= runner.BRANCH_SEND_CAP:
            last_reason = 'image_branch_send_cap'
            break
        excluded = {r['account_sha256'] for p in parents for r in runner.base.rows(p / 'account_probe_results.jsonl')}
        root = runner.RESULTS / ('multimodel_20261203_v6_accounts' + str(index))
        if (root / 'job.json').exists():
            raise RuntimeError('NEXT_ACCOUNT_ATTEMPT_ALREADY_STARTED')

        async def scoped_init():
            manager = await original_init()
            authorized = manager._accounts_for_request

            def filtered():
                return [a for a in authorized() if hashlib.sha256(str(a.id).encode()).hexdigest() not in excluded]

            manager._accounts_for_request = filtered
            return manager

        runner.ROOT = root
        runner.PARENTS = list(parents)
        with patch.object(cc, 'init_cloudcode_manager', scoped_init):
            await runner.main()
        parents.append(root)
        outcomes = runner.base.rows(root / 'http_outcomes.jsonl')
        last_reason = account_continuation_decision(outcomes[-1] if outcomes else {})
        if last_reason == 'stop_and_inspect':
            break
    runner.base.write(controller, {**runner.read(controller), 'finished_at_utc': runner.base.stamp(),
        'attempts': [p.name for p in parents if p.name.startswith('multimodel_20261203_v6_accounts')],
        'image_branch_total_sends': runner.image_sends(), 'stop_reason': last_reason,
        'status': 'finished_inspect_coverage_and_quality'})


if __name__ == '__main__':
    asyncio.run(main())
