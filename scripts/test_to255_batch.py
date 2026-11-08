"""Missing/failing evidence and source drift cannot achieve a numeric target."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import review_to255_batch as gate
import verification_study_request_impact as impact


class To255Controls(unittest.TestCase):
    def test_complete_review(self):
        result = gate.verify()
        self.assertEqual(len(result["case_records"]), 11)
        self.assertTrue(all(value == "INCOMPLETE" for value in result["gates"].values()))

    def reject_receipt(self, key, change):
        original = gate.load

        def changed(path):
            value = original(path)
            if path == gate.BASE / gate.PATHS[key]:
                value = deepcopy(value)
                change(value)
            return value

        with patch.object(gate, "load", side_effect=changed), self.assertRaises(AssertionError):
            gate.verify()

    def test_failed_browser_rejected(self):
        self.reject_receipt("browser", lambda v: v.update(passed=False))

    def test_sessions_not_revoked_rejected(self):
        self.reject_receipt("browser", lambda v: v.update(sessions_revoked=False))

    def test_missing_approval_assertion_rejected(self):
        self.reject_receipt("approval", lambda v: v["checks"].pop())

    def test_failed_index_rollback_rejected(self):
        self.reject_receipt("index", lambda v: v["checks"][0].update(passed=False))

    def test_wrong_database_rejected(self):
        self.reject_receipt("study_after", lambda v: v.update(database="serving-not-acceptance"))

    def test_changed_source_rejected(self):
        self.reject_receipt("study_after", lambda v: v.update(source_after="changed"))

    def test_does_not_close_unproven_holistic_conditions(self):
        self.assertFalse(set(gate.SPECS) & set(gate.PARTIAL))
        self.assertFalse(set(gate.SPECS) & {"OAUTH-08", "GATE-F", "PERF-07", "TASK-VIDEO-01", "AGENT-12", "APPROVAL-10"})

    def test_missing_or_skipped_selector_rejected(self):
        from xml.etree.ElementTree import Element, SubElement
        row = Element("testcase", classname="m", name="n")
        SubElement(row, "skipped")
        for tests, selector in (([], "m::n"), ([row], "m::n")):
            with self.assertRaises(AssertionError):
                gate.passing(tests, selector)

    def test_unrelated_source_drift_rejected(self):
        import hashlib

        def digest(path):
            return "changed" if path.as_posix().endswith("app/api/v1/auth.py") else hashlib.sha256(path.read_bytes()).hexdigest()

        with self.assertRaises(AssertionError):
            impact.verify_extension(digest)


if __name__ == "__main__":
    unittest.main()
