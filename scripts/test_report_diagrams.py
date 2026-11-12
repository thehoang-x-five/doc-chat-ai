"""Offline schema/diagram export tests; no app settings or live services."""

import tempfile
import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import fitz
from sqlalchemy import Column, ForeignKey, Integer, MetaData, Table, UniqueConstraint

import render_report_diagrams as diagrams


class ReportDiagramTests(unittest.TestCase):
    def test_vietnamese_reports_cover_ten_domains_with_existing_references(self):
        coverage = diagrams.report_coverage()
        self.assertEqual(len(coverage["figures"]), 28)
        canonical = {p.stem for p in diagrams.UML.glob("[0-9][0-9]_*.puml")}
        self.assertEqual({r["canonical"] for r in coverage["figures"]}, canonical)
        for row in coverage["figures"]:
            source = (diagrams.UML / "report_sources" / f"{row['name']}.puml").read_text(encoding="utf-8")
            self.assertIn(row["title"], source)
            self.assertFalse(row["title"].isascii())
            self.assertIn("skinparam defaultFontName Arial", source)
            self.assertEqual(source.count("legend bottom"), 1)
            self.assertNotIn("undefined", source)

    def test_supplemental_diagram_types_have_declared_sources(self):
        kinds = {row.get("kind") for row in diagrams.report_coverage()["figures"]}
        self.assertTrue({"use_case", "deployment", "sequence", "state", "class"}.issubset(kinds))

    def test_locked_word_file_uses_alternative_without_closing_office(self):
        document = MagicMock()
        document.save.side_effect = [PermissionError("Office holds file"), None]
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(diagrams, "OUTPUT", Path(directory)), patch("docx.Document", return_value=document):
                name = diagrams.write_word([])
            self.assertTrue(name.startswith("report_figures_vi_"))
            self.assertEqual(document.save.call_count, 2)
            self.assertEqual(document.save.call_args_list[0].args[0].name, "report_figures_vi.docx")

    def test_state_diagrams_do_not_invent_study_retry_or_hide_archived_status(self):
        folder = diagrams.UML / "report_sources"
        document = (folder / "report_25_document_states.puml").read_text(encoding="utf-8")
        study = (folder / "report_27_study_states.puml").read_text(encoding="utf-8")
        self.assertIn("ARCHIVED --> BASIC", document)
        self.assertNotIn('state "RETRYING', study)

    def test_one_image_erd_preserves_full_bounds(self):
        from PIL import Image
        with (tempfile.TemporaryDirectory() as directory,
              patch.object(diagrams, "OUTPUT", Path(directory)),
              patch.object(diagrams, "ROOT", Path(directory))):
            with fitz.open() as document:
                page = document.new_page(width=400, height=300)
                page.insert_text((20, 20), "First table")
                page.insert_text((280, 280), "Last table")
                receipt = diagrams.export_erd_poster(document)
            path = Path(directory) / "posters/erd_all_tables.png"
            with Image.open(path) as image:
                self.assertEqual(image.size, (800, 600))
            self.assertEqual(receipt["source_bounds"], [0, 0, 400, 300])
            self.assertEqual(receipt["sha256"], diagrams.sha(path))

    def test_missing_or_duplicate_coverage_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(diagrams, "UML", Path(directory)):
            folder = Path(directory) / "report_sources"
            folder.mkdir()
            (folder / "coverage.json").write_text(json.dumps({"figures": [{"name": "missing"}]}))
            with self.assertRaises(ValueError):
                diagrams.report_coverage()

    def test_vietnamese_font_and_text_survive_pdf_and_png(self):
        label = "Bằng chứng, quyền truy cập, hội thoại và phê duyệt"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "vietnamese.svg"
            path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="100">'
                            f'<text x="20" y="40" font-family="Arial" font-size="18">{label}</text></svg>',
                            encoding="utf-8")
            with diagrams.vector_pdf(path) as document:
                self.assertIn(label, document[0].get_text())
                self.assertFalse(diagrams.svg_metrics(path, document)["unicode_labels_not_extracted"])
                diagrams.insert_vi_label(document[0], (20, 75), label)
                self.assertEqual(diagrams.normalized(document[0].get_text()).count(label), 2)
                document[0].get_pixmap().save(Path(directory) / "vietnamese.png")

    def test_missing_unicode_label_is_not_hidden_by_ascii_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "vietnamese.svg"
            path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="100">'
                            '<text x="20" y="40">Phê duyệt bằng chứng</text></svg>', encoding="utf-8")
            with fitz.open() as blank:
                blank.new_page(width=300, height=100)
                metrics = diagrams.svg_metrics(path, blank)
            self.assertFalse(metrics["ascii_labels_not_extracted"])
            self.assertEqual(metrics["unicode_labels_not_extracted"], ["Phê duyệt bằng chứng"])

    def test_real_schema_has_exact_domain_coverage(self):
        schema = diagrams.load_schema()
        diagrams.validate_groups(schema)
        self.assertIn("workspace_graph_publications", schema["tables"])
        self.assertIn("learner_mastery", schema["tables"])
        self.assertIn("memori_fact_graph_links", schema["tables"])
        self.assertTrue({"agent_definitions", "conversation_agent_groups", "agent_skills",
                         "agent_memory_entries", "agent_memory_audit", "learning_tasks",
                         "learning_calendar_events", "user_preferences"} <= set(schema["tables"]))
        self.assertFalse(any(ref.startswith("frontend/") for row in diagrams.report_coverage()["figures"] for ref in row["refs"]))

    def test_nullable_and_unique_foreign_keys(self):
        metadata = MetaData()
        Table("parent", metadata, Column("id", Integer, primary_key=True))
        Table("child", metadata, Column("id", Integer, primary_key=True),
              Column("parent_id", Integer, ForeignKey("parent.id"), nullable=True),
              UniqueConstraint("parent_id"))
        schema = diagrams.schema_snapshot(metadata)
        edge = schema["foreign_keys"][0]
        self.assertTrue(edge["nullable"])
        self.assertTrue(edge["unique_child"])
        self.assertIn("parent |o--o| child", diagrams.erd_source(schema, ["parent", "child"], "Test", False))

    def test_nonunique_fk_does_not_invent_one_to_one(self):
        metadata = MetaData()
        Table("parent", metadata, Column("id", Integer, primary_key=True))
        Table("child", metadata, Column("id", Integer, primary_key=True),
              Column("parent_id", Integer, ForeignKey("parent.id"), nullable=False))
        schema = diagrams.schema_snapshot(metadata)
        self.assertIn("parent ||--o{ child", diagrams.erd_source(schema, ["parent", "child"], "Test", False))

    def test_json_ids_are_not_invented_foreign_keys(self):
        schema = diagrams.load_schema()
        self.assertFalse(any(e["child"] == "learning_observations" and "source_id" in e["columns"]
                             for e in schema["foreign_keys"]))
        self.assertFalse(any(e["child"] == "citations" and e["parent"] == "documents"
                             for e in schema["foreign_keys"]))

    def test_full_erd_includes_every_column_and_declared_edge(self):
        schema = diagrams.load_schema()
        source = diagrams.erd_source(schema, list(schema["tables"]), "Full", False)
        self.assertEqual(source.count('entity "'), len(schema["tables"]))
        self.assertEqual(source.count("--o"), len(schema["foreign_keys"]))
        for table in schema["tables"].values():
            for column in table["columns"]:
                self.assertIn(diagrams.column_label(column, False), source)

    def test_tiles_cover_full_bounds_including_connectors_and_empty_space(self):
        bounds = fitz.Rect(0, 0, 1732, 1501)
        tiles = diagrams.page_tiles(bounds, 750, 480)
        for x in range(0, 1732, 23):
            for y in range(0, 1501, 29):
                self.assertTrue(any(fitz.Point(x, y) in tile for tile in tiles))
        self.assertEqual(max(t.x1 for t in tiles), bounds.x1)
        self.assertEqual(max(t.y1 for t in tiles), bounds.y1)

    def test_small_drawing_is_single_tile_and_invalid_overlap_rejects(self):
        self.assertEqual(len(diagrams.page_tiles(fitz.Rect(0, 0, 100, 100), 750, 480)), 1)
        with self.assertRaises(ValueError):
            diagrams.page_tiles(fitz.Rect(0, 0, 100, 100), 10, 480)

    def test_svg_pdf_preserves_text_and_detail_is_readable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.svg"
            path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="100">'
                            '<text x="20" y="40" font-size="14">First source label</text>'
                            '<text x="660" y="65" font-size="14">Final label</text></svg>', encoding="utf-8")
            with diagrams.vector_pdf(path) as document:
                self.assertIn("First source label", document[0].get_text())
                self.assertIn("Final label", document[0].get_text())
                self.assertFalse(diagrams.svg_metrics(path, document)["ascii_labels_not_extracted"])
                receipt = diagrams.export_detail(document, Path(directory) / "detail", "Fixture", 150)
            self.assertEqual(receipt["tiles"], 2)
            with fitz.open(Path(directory) / "detail/detail.pdf") as result:
                combined = " ".join(page.get_text() for page in result)
                self.assertIn("First source label", combined)
                self.assertIn("Final label", combined)
                self.assertEqual(len(result), 2)

    def test_generated_schema_does_not_load_app_settings(self):
        import sys
        before = "app.core.config" in sys.modules
        diagrams.load_schema()
        self.assertEqual("app.core.config" in sys.modules, before)

    def test_schema_dictionary_is_complete(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(diagrams, "OUTPUT", Path(directory)):
            schema = diagrams.load_schema()
            sources = diagrams.write_schema(schema)
            text = (Path(directory) / "schema_dictionary.md").read_text(encoding="utf-8")
            self.assertGreater(len(sources), len(diagrams.GROUPS) + 1)
            for name in schema["tables"]:
                self.assertIn(f"## {name}\n", text)


if __name__ == "__main__":
    unittest.main()
