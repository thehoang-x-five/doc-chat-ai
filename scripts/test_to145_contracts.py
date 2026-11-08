"""Negative controls for acceptance publication; never mutate saved receipts."""
import copy
import unittest
from unittest.mock import patch

import finalize_verification_campaign as campaign
import review_to145_contracts as review


LABEL = "20261031_to145_contracts_v2"


class To145ContractTests(unittest.TestCase):
    def modified(self, path, change):
        real = review.load
        def load(actual):
            value = copy.deepcopy(real(actual))
            if actual == path:
                change(value)
            return value
        with patch.object(review, "load", side_effect=load):
            return review.verify(LABEL)

    def test_exact_twenty_criteria_have_assertion_or_preflight_evidence(self):
        result = review.verify(LABEL)
        self.assertEqual(len(result["case_records"]), 20)
        self.assertEqual({r["case_id"] for r in result["case_records"]}, set(review.SPECS))
        self.assertNotIn("GATE-E", review.SPECS)
        self.assertNotIn("HUMAN-02", review.SPECS)

    def test_failed_suite_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified(review.BASE / LABEL / "receipt.json", lambda d: d.update(exit_code=1))

    def test_stale_source_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified(review.BASE / LABEL / "receipt.json", lambda d: d.update(source_before="old", source_after="old"))

    def test_nonisolated_database_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified(review.BASE / LABEL / "manifest.json", lambda d: d.update(database="thedocai"))

    def test_wrong_suite_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified(review.BASE / LABEL / "manifest.json", lambda d: d.update(suite="agent"))

    def test_metadata_subcheck_failure_rejects(self):
        with self.assertRaises(AssertionError):
            self.modified(review.BASE / "20261031_to145_metadata_v1/api.json", lambda d: d["results"][0].update(status="FAIL"))

    def test_metadata_source_must_match_current_runtime(self):
        with self.assertRaises(AssertionError):
            self.modified(review.BASE / "20261031_to145_metadata_v1/summary.json", lambda d: d.update(source_before="old", source_after="old"))

    def test_one_missing_metadata_tool_cannot_be_replaced_by_another_pass(self):
        with self.assertRaises(AssertionError):
            self.modified(review.BASE / "20261031_to145_metadata_v1/api.json",
                          lambda d: next(r for r in d["results"] if r["name"] == "metadata_get_document_info").update(name="different_check"))

    def test_missing_assertion_cannot_be_replaced_by_total_test_count(self):
        changed = {**review.SPECS, "CHAT-07": (["tests.unknown::missing_assertion"], "must fail")}
        with patch.object(review, "SPECS", changed), self.assertRaises(AssertionError):
            review.verify(LABEL)

    def test_missing_evidence_kind_is_not_accepted_by_plan_audit(self):
        def remove(value):
            next(r for r in value["case_records"] if r["status"] == "PASS")["evidence_kind"] = []
        with self.assertRaises(AssertionError):
            self.modified(review.LEDGER, remove)

    def test_blocker_requires_unlock_condition(self):
        def remove(value):
            next(r for r in value["case_records"] if r["status"] == "BLOCKED")["blocker_or_fix_required"] = ""
        with self.assertRaises(AssertionError):
            self.modified(review.LEDGER, remove)

    def test_unresolved_expected_placeholder_rejects(self):
        def replace(value):
            value["case_records"][0]["expected"] = "TODO: define access rule"
        with self.assertRaises(AssertionError):
            self.modified(review.LEDGER, replace)

    def test_relocation_preserves_original_path_and_checks_manifest_hash(self):
        original = "docs/reports/EMAIL_DELIVERY_CONFIRMATION_2026_10_24.md"
        rows = [{"case_id": "MAIL-03", "evidence_paths": [original]}]
        campaign.relocate_ledger_evidence(rows)
        self.assertEqual(rows[0]["evidence_relocations"][0]["original"], original)
        self.assertTrue(rows[0]["evidence_paths"][0].startswith("docs/reports/acceptance/"))
        real = campaign.read
        def read(path):
            value = copy.deepcopy(real(path))
            for entry in value["files"]:
                if entry["original"] == original:
                    entry["relocated_sha256"] = "not-the-file-hash"
            return value
        with patch.object(campaign, "read", side_effect=read), self.assertRaises(AssertionError):
            campaign.relocate_ledger_evidence([{"evidence_paths": [original]}])


if __name__ == "__main__":
    unittest.main()
