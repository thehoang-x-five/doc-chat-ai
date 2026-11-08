"""Evidence gate regression; modifications are in-memory, never saved receipts."""
import copy
import unittest
from unittest.mock import patch

import review_to170_batch as review


class To170BatchTests(unittest.TestCase):
    def modified(self, key, change):
        target, real = review.BASE / review.PATHS[key], review.load
        def load(path):
            data = copy.deepcopy(real(path))
            if path == target:
                change(data)
            return data
        with patch.object(review, 'load', side_effect=load):
            return review.verify()

    def test_exactly_twenty_five_scoped_criteria_ten_preparations(self):
        data = review.verify()
        self.assertEqual({r['case_id'] for r in data['case_records']}, set(review.CASES))
        self.assertEqual(len(review.PREPARATION), 10)
        self.assertNotIn('SETUP-03', review.CASES)
        self.assertNotIn('MEM-05', review.CASES)
        self.assertNotIn('GATE-E', review.CASES)

    def test_failed_api_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified('api', lambda d: d['results'][0].update(status='FAIL'))

    def test_missing_api_control_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified('api', lambda d: d['results'].pop())

    def test_source_change_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified('setup', lambda d: d.update(source_after='old'))

    def test_incomplete_openapi_inventory_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified('preflight', lambda d: d['operations'].pop())

    def test_missing_route_mapping_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified('preflight', lambda d: d['frontend_routes'][0].update(group=None))

    def test_missing_secret_stop_condition_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified('preflight', lambda d: d['stop_conditions'].update(stop_on_secret_evidence=False))

    def test_budget_cannot_silently_add_cloud_generation(self):
        with self.assertRaises(AssertionError):
            self.modified('preflight', lambda d: d['budgets'].update(cloud_text_calls=10))

    def test_browser_failure_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified('browser', lambda d: d['checks'][0].update(passed=False))

    def test_browser_session_cleanup_required(self):
        with self.assertRaises(AssertionError):
            self.modified('browser', lambda d: d.update(sessions_revoked=False))

    def test_pending_failure_cannot_be_waived_by_the_old_harness_failure(self):
        with self.assertRaises(AssertionError):
            self.modified('pending', lambda d: d.update(passed=False))

    def test_graph_foreign_data_boundary_must_pass(self):
        with self.assertRaises(AssertionError):
            self.modified('graph', lambda d: d['checks'][0].update(status='FAIL'))

    def test_extra_or_different_supplement_failure_is_not_excused(self):
        with self.assertRaises(AssertionError):
            self.modified('supplement', lambda d: d['checks'][0].update(status='FAIL'))

    def test_backend_failure_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified('backend', lambda d: d.update(exit_code=1))

    def test_live_fixture_sessions_all_revoked(self):
        with self.assertRaises(AssertionError):
            self.modified('cleanup', lambda d: d['rows'][0].update(active_after=1))

    def test_backup_requires_matching_restored_counts(self):
        with self.assertRaises(AssertionError):
            self.modified('backup', lambda d: d['counts_restored'].update(users=999))

    def test_serving_database_cannot_be_backup_target(self):
        with self.assertRaises(AssertionError):
            self.modified('backup', lambda d: d.update(isolated_restore_database='thedocai'))


if __name__ == '__main__':
    unittest.main()
