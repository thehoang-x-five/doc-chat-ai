"""Reject incomplete, stale or unclean browser receipts before ticking criteria."""
import copy
import unittest
from unittest.mock import patch

import finalize_verification_campaign as campaign


class UiAcceptanceFollowupTests(unittest.TestCase):
    def setUp(self):
        self.records = [{"case_id": name, "status": "NOT_RUN"} for name in (
            "OPSUI-10", "OPSUI-11", "OPSUI-12", "OPSUI-13", "FE-01", "UPLOAD-11", "UPLOAD-16", "FE-18")]
        self.real_read = campaign.read

    def run_modified(self, label, change):
        def read(path):
            data = copy.deepcopy(self.real_read(path))
            if path.parent.name == label:
                change(data)
            return data
        with patch.object(campaign, "read", side_effect=read):
            campaign.apply_settings_route_followup(self.records)

    def test_valid_receipts_accept_only_six_scoped_criteria(self):
        campaign.apply_settings_route_followup(self.records)
        self.assertEqual(sum(row["status"] == "PASS" for row in self.records), 6)
        self.assertEqual(self.records[-1]["status"], "NOT_RUN")

    def test_failed_check_rejected_even_when_summary_claims_pass(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_settings_after_v12", lambda d: d["checks"][0].update(passed=False))

    def test_missing_check_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_settings_after_v12", lambda d: d["checks"].pop())

    def test_stale_receipt_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_settings_after_v12", lambda d: d.update(source_before="old", source_after="old"))

    def test_admin_role_cleanup_required(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_routes_live_v2", lambda d: d.update(cleanup=False))

    def test_missing_route_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_routes_live_v2", lambda d: d["declared_routes"].pop())

    def test_rejection_must_not_create_document(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_disabled_video_v5", lambda d: d["after"].update(documents=d["before"]["documents"] + 1))

    def test_every_disabled_extension_required(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_disabled_video_v5", lambda d: d["extensions"].pop())

    def test_frontend_build_failure_cannot_be_ignored(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_midterm_url_after_v2", lambda d: d["exit_codes"].update(build=1))

    def test_url_browser_double_does_not_accept_live_transcript_criterion(self):
        campaign.apply_settings_route_followup(self.records)
        row = next(row for row in self.records if row["case_id"] == "UPLOAD-16")
        self.assertEqual(row["status"], "NOT_RUN")
        self.assertEqual(row["coverage"], "partial")
        self.assertIn("not a live transcript", row["partial_run_notes"])


if __name__ == "__main__":
    unittest.main()
