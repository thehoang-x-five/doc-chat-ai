"""Explicit account continuation; no replay, fixed model and shared send cap."""
import asyncio
import hashlib
from pathlib import Path
from unittest.mock import patch

import probe_alternate_accounts_20261203 as runner
from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc


async def main():
    initial = runner.ROOT
    parents = [*runner.PARENTS, initial]
    original_init = cc.init_cloudcode_manager
    controller = runner.RESULTS / 'authorized_account_continuation_20261203.json'
    if controller.exists():
        raise RuntimeError('ACCOUNT_CONTINUATION_CONTROLLER_ALREADY_STARTED')
    runner.base.write(controller, {'started_at_utc': runner.base.stamp(), 'pid': __import__('os').getpid(),
        'maximum_additional_accounts': 13, 'model': runner.MODEL, 'image_branch_send_cap_including_history': 240,
        'same_model_no_result_replay': True,
        'controller_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    for index in range(4, 17):
        expected = set(runner.read(initial / 'locked_protocol.json')['selected_qa_keys'])
        recorded = {r['key'] for p in parents for r in runner.base.rows(p / runner.MODEL / 'qa.jsonl')}
        started = {r['key'] for p in parents for r in runner.base.rows(p / runner.MODEL / 'calls_started.jsonl')}
        if not expected - recorded - started or runner.image_sends() >= runner.BRANCH_SEND_CAP:
            break
        excluded = {r['account_sha256'] for p in parents for r in runner.base.rows(p / 'account_probe_results.jsonl')}
        root = initial.with_name('multimodel_20261203_v6_accounts' + str(index))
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
        # Do not route around an unknown outcome, authorization failure or
        # model capacity backoff. Only a confirmed per-account quota stop
        # allows admission of a different, explicitly authorized account.
        last = outcomes[-1] if outcomes else {}
        if last.get('http_status') != 429:
            break
    runner.base.write(controller, {**runner.read(controller), 'finished_at_utc': runner.base.stamp(),
        'attempts': [p.name for p in parents if p.name.startswith('multimodel_20261203_v6_accounts')],
        'image_branch_total_sends': runner.image_sends(), 'status': 'finished_inspect_coverage_and_quality'})


if __name__ == '__main__':
    asyncio.run(main())
