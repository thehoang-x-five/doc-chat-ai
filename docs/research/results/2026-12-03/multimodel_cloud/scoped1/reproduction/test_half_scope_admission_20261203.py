import unittest
from unittest.mock import patch, AsyncMock
import scoped_multimodel_20261203 as scope


class HalfScopeAdmissionTests(unittest.TestCase):
    def test_actual_question_counts(self):
        self.assertEqual(len(scope.QA_CASES), 70)
        self.assertEqual(sum(c['modality'] != 'text' for c in scope.QA_CASES), 60)
        self.assertEqual(len(scope.half_expected('gemini-2.5-flash')['qa']), 140)
        self.assertEqual(len(scope.half_expected('gemini-3.1-flash-image')['qa']), 120)

    def test_full_suite_can_only_admit_selected_half(self):
        for model in ['gemini-2.5-flash', 'gemini-3.1-flash-image']:
            selected = set(scope.half_expected(model)['qa'])
            with patch.object(scope.recovery.base, 'MODEL', model), \
                    patch.object(scope.recovery, 'ALLOWED', selected), \
                    patch.object(scope.recovery, 'REAL_EXISTING', return_value=[]):
                tried = {r['key'] for r in scope.half_existing('attempts.jsonl')}
            self.assertEqual(set(scope.FULL_EXPECTED(model)['qa']) - tried, selected)

    def test_nonqa_keeps_full_original_samples(self):
        selected = scope.half_expected('gemini-2.5-flash-thinking')
        self.assertEqual(len(selected['critic']), 150)
        self.assertEqual(len(selected['policy']), 32)


class SendAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def test_outside_half_sample_rejected_before_completion(self):
        model = 'gemini-2.5-flash'
        outside = next(iter(set(scope.FULL_EXPECTED(model)['qa']) - set(scope.half_expected(model)['qa'])))
        completion = AsyncMock()
        with patch.object(scope.recovery.base, 'MODEL', model), \
                patch.dict(scope.recovery.base.campaign.CURRENT, {'key': outside}), \
                patch.object(scope, 'COMPLETE', completion):
            with self.assertRaisesRegex(RuntimeError, 'OUTSIDE_LOCKED_HALF'):
                await scope.half_complete([])
        completion.assert_not_awaited()

    async def test_wrong_model_for_group_rejected_before_completion(self):
        completion = AsyncMock()
        with patch.object(scope.recovery.base, 'MODEL', 'gemini-2.5-flash-lite'), \
                patch.dict(scope.recovery.base.campaign.CURRENT, {'key': 'critic:fixture'}), \
                patch.object(scope, 'COMPLETE', completion):
            with self.assertRaisesRegex(RuntimeError, 'OUTSIDE_ASSIGNED'):
                await scope.half_complete([])
        completion.assert_not_awaited()

    async def test_selected_pair_keeps_original_limits(self):
        model = 'gemini-2.5-flash'
        key = scope.half_expected(model)['qa'][0]
        completion = AsyncMock(return_value='ok')
        with patch.object(scope.recovery.base, 'MODEL', model), \
                patch.dict(scope.recovery.base.campaign.CURRENT, {'key': key}), \
                patch.object(scope, 'COMPLETE', completion):
            self.assertEqual(await scope.half_complete([], max_tokens=768, timeout_seconds=180), 'ok')
        completion.assert_awaited_once_with([], max_tokens=768, timeout_seconds=180)


if __name__ == '__main__':
    unittest.main()
