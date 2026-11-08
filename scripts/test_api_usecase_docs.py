"""Offline specification checks; never call business APIs, providers or a database."""

import ast
import copy
import re
import unittest
import xml.etree.ElementTree as ET

from docx import Document
from docx.oxml.ns import qn
from PIL import Image, ImageStat

import generate_api_usecase_docs as spec


class SpecificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = spec.read_json(spec.OUT / "openapi_snapshot.json")
        cls.rows = spec.operations(cls.snapshot)
        cls.usecases = spec.read_json(spec.OUT / "use_cases_vi.json")

    def test_every_mounted_operation_matches_openapi_exactly(self):
        expected = {f"{m.upper()} {p}" for p, data in self.snapshot["paths"].items()
                    for m in data if m in spec.HTTP}
        self.assertEqual({r["key"] for r in self.rows}, expected)
        self.assertEqual(len(self.rows), len(expected))
        self.assertEqual(len(self.rows), 238)
        self.assertEqual(len(self.snapshot["paths"]), 203)

    def test_only_registered_routers_are_documented(self):
        self.assertNotIn("process", {r["module"] for r in self.rows})
        self.assertFalse(any(r["path"] == "/api/v1/chat/direct" for r in self.rows))
        self.assertTrue(any(r["key"] == "GET /api/health" for r in self.rows))

    def test_vietnamese_description_is_required(self):
        with self.assertRaisesRegex(ValueError, "Missing Vietnamese"):
            spec.overview_description(self.rows[0], {})
        self.assertTrue(all(len(r["description_vi"].strip()) >= 10 for r in self.rows))

    def test_dependency_auth_includes_router_and_nested_guards(self):
        for module in ["tools", "memori", "agent_runs"]:
            self.assertTrue(all("JWT bắt buộc" in r["auth"] for r in self.rows if r["module"] == module))
        admin = [r for r in self.rows if r["module"] == "admin"]
        self.assertTrue(all("ADMIN" in r["auth"] for r in admin if r["handler"] != "get_user_avatar"))
        avatar = next(r for r in admin if r["handler"] == "get_user_avatar")
        self.assertIn("Không thấy Depends", avatar["auth"])
        self.assertIn("publicly", avatar["description_source"])

    def test_public_legacy_is_not_falsely_documented_as_authenticated(self):
        for row in self.rows:
            if row["module"] in {"oauth", "rag"}:
                self.assertTrue(row["compatibility"])
                self.assertIn("Không thấy Depends", row["auth"])

    def test_every_operation_is_in_a_detailed_use_case(self):
        mapping = spec.usecase_operations(self.usecases, self.rows)
        covered = {r["key"] for rows in mapping.values() for r in rows}
        self.assertEqual(covered, {r["key"] for r in self.rows})
        self.assertEqual(len(mapping), 54)

    def test_missing_api_coverage_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "APIs missing"):
            spec.usecase_operations(self.usecases[:-1], self.rows)

    def test_duplicate_or_incomplete_use_cases_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            spec.usecase_operations(self.usecases + [self.usecases[0]], self.rows)
        changed = copy.deepcopy(self.usecases)
        del changed[0]["alternatives"]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            spec.usecase_operations(changed, self.rows)

    def test_unknown_handler_selector_is_not_silently_ignored(self):
        changed = copy.deepcopy(self.usecases)
        changed[0]["operations"][0].append("invented_handler")
        with self.assertRaisesRegex(ValueError, "Unknown API selector"):
            spec.usecase_operations(changed, self.rows)

    def test_schema_formatter_keeps_nullable_refs_and_constraints(self):
        self.assertEqual(spec.schema_label({"anyOf": [{"$ref": "#/components/schemas/A"}, {"type": "null"}]}), "A / null")
        value = spec.schema_label({"type": "integer", "minimum": 1, "maximum": 20, "default": 5})
        for token in ['"minimum": 1', '"maximum": 20', '"default": 5']:
            self.assertIn(token, value)

    def test_all_sixteen_study_actions_have_specific_variants(self):
        path = spec.ROOT / "server/app/services/study/study_transformation_service.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        allowed = next(ast.literal_eval(n.value) for n in ast.walk(tree)
                       if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SUPPORTED_TYPES" for t in n.targets))
        variants = [v for uc in self.usecases for v in uc.get("variants", [])]
        self.assertEqual({v["id"] for v in variants}, allowed)
        self.assertEqual(len(variants), len(allowed))
        self.assertTrue(all(v[k] for v in variants for k in ["inputs", "behavior", "output", "limits"]))

    def test_api_word_has_native_tables_urls_and_all_schemas(self):
        doc = Document(spec.OUT / "API_TABLES_FULL_VI.docx")
        self.assertEqual(doc.sections[0].orientation, 1)
        headings = {p.text for p in doc.paragraphs}
        self.assertTrue(set(self.snapshot["components"]["schemas"]) <= headings)
        self.assertEqual(len([p for p in headings if re.match(r"API-\d{3} - ", p)]), len(self.rows))
        self.assertTrue(any(t.rows[0].cells[2].text == "URL" for t in doc.tables if len(t.columns) == 5))

    def test_word_tables_repeat_headers_and_fit_printable_width(self):
        for filename in ["API_TABLES_FULL_VI.docx", "USE_CASE_SPECIFICATIONS_VI.docx"]:
            doc = Document(spec.OUT / filename)
            sec = doc.sections[0]
            available = sec.page_width - sec.left_margin - sec.right_margin
            for table in doc.tables:
                self.assertIsNotNone(table.rows[0]._tr.find("w:trPr/w:tblHeader", table.rows[0]._tr.nsmap))
                self.assertLessEqual(sum(c.width for c in table.columns), available + 1000)
                for row in table.rows:
                    self.assertEqual(len(row.cells), len(table.columns))
            for picture in doc.inline_shapes:
                self.assertLessEqual(picture.width, available)
                self.assertLessEqual(picture.height, sec.page_height - sec.top_margin - sec.bottom_margin)

    def test_diagrams_cover_all_usecases_once_and_are_not_blank(self):
        diagrams = spec.read_json(spec.OUT / "diagrams/index.json")
        self.assertEqual(len(diagrams), 13)
        self.assertEqual(sorted(u for d in diagrams for u in d["use_cases"]), sorted(u["id"] for u in self.usecases))
        for diagram in diagrams:
            path = spec.OUT / "diagrams" / diagram["name"]
            root = ET.parse(path.with_suffix(".svg")).getroot()
            text = " ".join(root.itertext())
            self.assertNotIn("Syntax Error", text)
            for uc_id in diagram["use_cases"]:
                self.assertIn(uc_id, text)
            with Image.open(path.with_suffix(".png")) as image:
                self.assertGreater(min(image.size), 400)
                self.assertGreater(ImageStat.Stat(image.convert("L")).stddev[0], 10)

    def test_markdown_source_links_resolve_without_editor_line_suffix(self):
        text = (spec.OUT / "USE_CASE_SPECIFICATIONS_VI.md").read_text(encoding="utf-8")
        links = re.findall(r"\]\((\.\./\.\./server/[^)]+)\)", text)
        self.assertGreaterEqual(len(links), len(self.rows))
        for link in links:
            self.assertTrue((spec.OUT / link).resolve().is_file(), link)
        self.assertNotIn(qn("w:document"), text)

    def test_receipt_checks_input_output_and_complete_word_content(self):
        result = spec.verify()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["schemas"], 202)
        self.assertEqual(result["diagrams"], 13)


if __name__ == "__main__":
    unittest.main()
