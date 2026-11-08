"""Offline acceptance-gate tests; no product mutation or provider calls."""
import copy
import unittest
from unittest.mock import patch

import finalize_verification_campaign as campaign


CASES = {"SETUP-01", "SETUP-02", "SETUP-05", "SETUP-06", "SETUP-09", "SETUP-11", "UPLOAD-03", "UPLOAD-05", "CITE-04", "ENV-05"}


class FixtureBoundaryFollowupTests(unittest.TestCase):
    def setUp(self):
        self.records = [{"case_id": name, "status": "NOT_RUN"} for name in sorted(CASES | {"GATE-G"})]
        self.real_read = campaign.read

    def run_modified(self, relative, change):
        target = campaign.CAMPAIGN.parent / relative

        def read(path):
            data = copy.deepcopy(self.real_read(path))
            if path == target:
                change(data)
            return data

        with patch.object(campaign, "read", side_effect=read):
            campaign.apply_fixture_boundary_followup(self.records)

    def test_exactly_ten_scoped_cases_are_accepted(self):
        campaign.apply_fixture_boundary_followup(self.records)
        self.assertEqual({row["case_id"] for row in self.records if row["status"] == "PASS"}, CASES)

    def test_failed_api_subcheck_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_setup_v3/api.json", lambda d: d["results"][0].update(status="FAIL"))

    def test_admin_cleanup_required(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_setup_v3/setup.json", lambda d: d.update(admin_restored=False))

    def test_actor_identity_collision_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_setup_v3/setup.json", lambda d: d["fixture"]["actors"].update(UL=d["fixture"]["actors"]["UO"]))

    def test_upload_job_orphan_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_setup_v3/setup.json", lambda d: d["upload_after"].update(jobs=1))

    def test_stale_runtime_source_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_setup_v3/setup.json", lambda d: d.update(source_before="old", source_after="old"))

    def test_missing_license_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_fixtures_v2/fixtures/manifest.json", lambda d: d["files"][0].update(license=""))

    def test_fixture_hash_mismatch_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_fixtures_v2/fixtures/manifest.json", lambda d: d["files"][0].update(sha256="changed"))

    def test_browser_session_cleanup_required(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_browser_v2/probe.json", lambda d: d.update(browser_sessions_revoked=False))

    def test_conditional_dependencies_cannot_be_omitted(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_inventory_v1/probe.json", lambda d: d["conditional_dependencies"].pop())

    def test_frontend_failure_cannot_be_ignored(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_frontend_after_v2/receipt.json", lambda d: d["exit_codes"].update(tests=1))

    def test_browser_regression_failure_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_modified("20261031_to125_chat_sources_v1/probe.json", lambda d: d["checks"][0].update(passed=False))


if __name__ == "__main__":
    unittest.main()
