"""Negative controls for the scoped to200 evidence publication gate."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import review_to200_batch as gate
import verification_source_impact as impact
import finalize_verification_campaign as finalizer


class BatchControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {k: gate.load(gate.BASE / p) for k, p in gate.PATHS.items()}

    def test_complete_controls_pass(self):
        gate.validate_controls(deepcopy(self.data))

    def reject(self, change):
        data = deepcopy(self.data)
        change(data)
        with self.assertRaises(AssertionError):
            gate.validate_controls(data)

    def test_failed_live_receipt_is_rejected(self):
        self.reject(lambda d: d["upload"].update(passed=False))

    def test_partial_context_cannot_pass(self):
        self.reject(lambda d: d["context_api"].update(failed_subchecks=1))

    def test_browser_failure_cannot_pass(self):
        self.reject(lambda d: d["browser"]["checks"][0].update(passed=False))

    def test_missing_browser_phase_cannot_pass(self):
        self.reject(lambda d: d["browser"]["phases"].pop())

    def test_unrevoked_session_cannot_pass(self):
        self.reject(lambda d: d["browser"].update(sessions_revoked=False))

    def test_stale_browser_source_cannot_pass(self):
        self.reject(lambda d: d["browser"].update(source_after="stale"))

    def test_lost_gold_marker_cannot_pass(self):
        self.reject(lambda d: next(c["stats"] for c in d["data"]["checks"] if "stats" in c).update(found_markers=44))

    def test_incomplete_credentials_cleanup_cannot_pass(self):
        self.reject(lambda d: d["credentials"].update(temporary_store_removed=False))

    def test_required_scanner_failure_cannot_pass(self):
        self.reject(lambda d: d["scanner"]["checks"][2].update(passed=False))

    def test_stale_backend_cannot_pass(self):
        self.reject(lambda d: d["full"].update(source_after="stale"))

    def test_only_twenty_nine_distinct_original_ids(self):
        self.assertEqual(len(gate.SPECS), 29)
        self.assertFalse(set(gate.SPECS) & {"RAG-13", "MODEL-17", "STUDY-09", "AGENT-12", "TOOL-08", "OAUTH-08"})

    def assert_terminal_status_preserved(self, status):
        review = gate.load(gate.BASE / "20261101_to200_review_v2/review.json")
        rows = [{"case_id": c["case_id"], "status": status, "expected": c["expected"]}
                for c in review["case_records"]]
        with patch.object(gate, "verify", return_value=review), self.assertRaises(AssertionError):
            finalizer.apply_to200_followup(rows)
        self.assertTrue(all(row["status"] == status for row in rows))

    def test_contract_batch_does_not_override_live_blocker(self):
        self.assert_terminal_status_preserved("BLOCKED")

    def test_contract_batch_does_not_override_live_failure(self):
        self.assert_terminal_status_preserved("FAIL")

    def test_unrelated_source_drift_invalidates_retention(self):
        original = impact.digest

        def altered(path):
            return "altered" if str(path).replace("\\", "/").endswith("server/app/services/auth/auth_service.py") else original(path)

        with patch.object(impact, "digest", side_effect=altered), self.assertRaises(AssertionError):
            impact.verify_impact()

    def test_runner_drift_invalidates_retention(self):
        original = impact.digest

        def altered(path):
            return "altered" if str(path).replace("\\", "/").endswith("server/evaluation/runner.py") else original(path)

        with patch.object(impact, "digest", side_effect=altered), self.assertRaises(AssertionError):
            impact.verify_impact()

    def test_unknown_historical_version_is_not_waived(self):
        self.assertFalse(impact.source_matches("unknown", "current", "runtime"))


if __name__ == "__main__":
    unittest.main()
