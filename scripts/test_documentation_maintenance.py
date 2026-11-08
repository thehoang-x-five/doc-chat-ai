"""Isolated tests for documentation maintenance, never product/provider tests."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from maintain_documentation import (
    audit_contracts, audit_links, checked_path, destinations, digest, planned_moves,
    read_literal, rewrite_references, verify_preservation,
)


class DocumentationMaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / "docs/reports").mkdir(parents=True)

    def write(self, path, content="fixture"):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def test_reject_outside_workspace(self):
        with self.assertRaises(ValueError):
            checked_path(self.root, "../outside.md")

    def test_rebase_moved_owner_and_target(self):
        moves = {"docs/reports/a.md": "docs/reports/history/a.md",
                 "docs/reports/b.md": "docs/reports/weekly/b.md"}
        result = rewrite_references(self.root, "docs/reports/a.md", "[B](b.md#scope)", moves)
        self.assertEqual(result, "[B](../weekly/b.md#scope)")

    def test_rebase_source_and_evidence_links(self):
        moves = {"docs/reports/a.md": "docs/reports/history/a.md"}
        result = rewrite_references(self.root, "docs/reports/a.md",
                                    "[code](../../server/a.py) [receipt](../../server/evaluation/results/a.json)", moves)
        self.assertEqual(result, "[code](../../../server/a.py) [receipt](../../../server/evaluation/results/a.json)")

    def test_external_url_is_unchanged(self):
        source = "[external](https://example.com/a?x=1#title)"
        self.assertEqual(rewrite_references(self.root, "docs/a.md", source, {}), source)

    def test_folder_link_follows_relocated_children(self):
        result = rewrite_references(self.root, "docs/a.md", "[figures](reports/figures/)",
                                    {"docs/reports/figures/a.png": "docs/reports/submission/figures/a.png"})
        self.assertEqual(result, "[figures](reports/submission/figures)")

    def test_image_query_fragment_and_percent_encoded_space(self):
        source = "![image](<figure one.png?x=1#sample>)"
        moves = {"docs/reports/a.md": "docs/reports/history/a.md"}
        result = rewrite_references(self.root, "docs/reports/a.md", source, moves)
        self.assertIn("../figure%20one.png?x=1#sample", result)

    def test_table_and_reference_links_are_parsed(self):
        source = "| X |\n|---|\n| [one](one.md) |\n\n[two][ref]\n\n[ref]: two.md\n"
        self.assertEqual(destinations(source), {"one.md", "two.md"})

    def test_inline_code_and_fenced_examples_are_not_links(self):
        source = "`[example](missing.md)`\n\n```md\n[example](missing.md)\n```"
        self.assertFalse(destinations(source))

    def test_repository_relative_path_is_rewritten(self):
        source = '`docs/reports/a.md` and "docs/reports/a.md"'
        result = rewrite_references(self.root, "scripts/probe.py", source,
                                    {"docs/reports/a.md": "docs/reports/acceptance/a.md"})
        self.assertEqual(result.count("docs/reports/acceptance/a.md"), 2)

    def test_missing_evidence_is_not_silently_a_pass(self):
        self.write("docs/a.md", "[broken](missing.md) [evidence](../server/evaluation/results/x.json)")
        report = audit_links(self.root)
        self.assertEqual(len(report["missing_links"]), 1)
        self.assertEqual(len(report["missing_local_evidence"]), 1)

    def test_missing_and_changed_original_are_detected(self):
        path = self.write("docs/reports/history/a.md", "original")
        manifest = {"files": [{"current": "docs/reports/history/a.md", "relocated_sha256": digest(path.read_bytes())}]}
        self.assertFalse(verify_preservation(self.root, manifest))
        path.write_text("changed", encoding="utf-8")
        self.assertTrue(verify_preservation(self.root, manifest))
        path.unlink()
        self.assertTrue(verify_preservation(self.root, manifest))

    def test_literal_read_does_not_import_application(self):
        self.write("module.py", "raise RuntimeError('must not run')\nVERSION = 'v9'\nclass Service:\n    SIZE = 5\n")
        self.assertEqual(read_literal(self.root, "module.py", "VERSION"), "v9")
        self.assertEqual(read_literal(self.root, "module.py", "Service.SIZE"), 5)

    def test_export_policy_drift_is_detected_without_importing_app(self):
        self.write("module.py", "raise RuntimeError('must not run')\nPOLICY = 'lesson-mp4:v3'\n")
        with patch("maintain_documentation.CONTRACTS", {"Lesson.mp4_policy": ("module.py", "POLICY")}):
            self.write("docs/DOCUMENTATION_STATUS.md", "| `Lesson.mp4_policy` | `lesson-mp4:v2` | stale |")
            self.assertEqual(len(audit_contracts(self.root)), 1)
            self.write("docs/DOCUMENTATION_STATUS.md", "| `Lesson.mp4_policy` | `lesson-mp4:v3` | current |")
            self.assertFalse(audit_contracts(self.root))

    def test_plan_keeps_canonical_and_classifies_dated_files(self):
        for name in ("WEEK_09_RESEARCH_PROGRESS_REPORT.md", "FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md",
                     "SUBMISSION_STATUS_2026_10_23.docx", "LESSON_VIDEO_FIX_2026_10_21.md", "README.md", "~$open.docx"):
            self.write("docs/reports/" + name)
        moves = planned_moves(self.root)
        self.assertEqual(len(moves), 4)
        self.assertTrue(any("/acceptance/" in p for p in moves.values()))
        self.assertTrue(any("/weekly/" in p for p in moves.values()))
        self.assertTrue(any("/submission/" in p for p in moves.values()))
        self.assertTrue(any("/history/" in p for p in moves.values()))


if __name__ == "__main__":
    unittest.main()
