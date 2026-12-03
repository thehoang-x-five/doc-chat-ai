import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scoped_completion_rules_20261203 import account_attempt_paths, account_continuation_decision, merge_product_measurements, transport_recovery_keys


class CompletionRulesTests(unittest.TestCase):
    def select(self, *, error="CancelledError", status=503, finished=True, other=False):
        call = {"key": "qa:1", "model": "locked", "request_id": "r1",
                "error": error, "physical_attempts": 1}
        send = {"key": "qa:1", "model": "locked", "logical_id": "r1", "physical_id": "p1"}
        outcome = {**send, "http_status": status}
        calls = [call]
        outcomes = [outcome] if finished else []
        if other:
            calls.append({**call, "model": "other", "error": None})
            outcomes.append({**outcome, "model": "other", "http_status": 200})
        return transport_recovery_keys("locked", {"qa:1"}, calls, [send], outcomes, set())

    def test_cancelled_after_confirmed_503_is_recoverable(self):
        self.assertEqual(self.select()["selected"], ["qa:1"])

    def test_unknown_transport_outcome_is_held(self):
        self.assertEqual(self.select(finished=False)["selected"], [])

    def test_quota_never_retried(self):
        self.assertEqual(self.select(status=429)["selected"], [])

    def test_http_200_parser_error_not_transport_retry(self):
        self.assertEqual(self.select(error="ANSWER_FORMAT", status=200)["selected"], [])

    def test_other_models_do_not_change_decision(self):
        self.assertEqual(self.select(other=True)["selected"], ["qa:1"])

    def test_success_not_replayed(self):
        self.assertEqual(self.select(error=None, status=200)["selected"], [])

    def test_extra_unfinished_physical_send_is_held(self):
        sends = [{"model": "m", "logical_id": "r", "physical_id": p} for p in ["a", "b"]]
        result = transport_recovery_keys("m", {"k"},
            [{"key": "k", "model": "m", "request_id": "r", "error": "CancelledError", "physical_attempts": 2}],
            sends, [{**sends[0], "http_status": 503}], set())
        self.assertEqual(result["selected"], [])

    def test_misrouted_local_product_is_not_cloud_evidence(self):
        local = {"calls": [{"provider": "ollama", "model": "m"}],
                 "cases": [{"key": "team", "status": "execution_incomplete"}]}
        cloud = {"calls": [{"provider": "cloudcode", "model": "m"}],
                 "cases": [{"key": "team", "status": "published"}]}
        combined, excluded = merge_product_measurements([("local", local)], ("cloud", cloud), "m")
        self.assertEqual(combined[0]["status"], "published")
        self.assertEqual(combined[0]["measurement_attempt"], "cloud")
        self.assertEqual(excluded[0]["reason"], "provider_or_model_mismatch")
        self.assertEqual(local["cases"][0]["status"], "execution_incomplete")

    def test_wrong_model_cloud_rerun_is_rejected(self):
        with self.assertRaises(ValueError):
            merge_product_measurements([], ("bad", {"calls": [{"provider": "cloudcode", "model": "other"}]}), "m")

    def test_account_attempts_sort_numerically(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for number in [10, 3, 4]:
                job = root / ('multimodel_20261203_v6_accounts' + str(number)) / 'job.json'
                job.parent.mkdir()
                job.touch()
            self.assertEqual([p.name.rsplit('accounts', 1)[1] for p in account_attempt_paths(root)], ['3', '4', '10'])

    def test_manual_validation_excludes_only_that_account(self):
        self.assertEqual(account_continuation_decision({'http_status': 403, 'reason_codes': ['VALIDATION_REQUIRED']}),
                         'exclude_account_requiring_manual_validation')

    def test_other_permission_errors_stop(self):
        self.assertEqual(account_continuation_decision({'http_status': 403, 'reason_codes': ['ACCESS_DENIED']}), 'stop_and_inspect')
        self.assertEqual(account_continuation_decision({'http_status': 401}), 'stop_and_inspect')

    def test_capacity_and_rate_limit_do_not_trigger_rotation(self):
        self.assertEqual(account_continuation_decision({'http_status': 503, 'reason_codes': ['MODEL_CAPACITY_EXHAUSTED']}), 'stop_and_inspect')
        self.assertEqual(account_continuation_decision({'http_status': 429, 'reason_codes': ['RATE_LIMIT_EXCEEDED']}), 'stop_and_inspect')

    def test_confirmed_quota_excludes_only_that_account(self):
        self.assertEqual(account_continuation_decision({'http_status': 429, 'reason_codes': ['QUOTA_EXHAUSTED']}), 'exclude_quota_account')


if __name__ == "__main__":
    unittest.main()
