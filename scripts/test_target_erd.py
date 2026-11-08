"""Design-only ERD checks; no migration, DB writes or provider calls."""

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import render_target_erd as target
from render_report_diagrams import load_schema


class TargetErdTests(unittest.TestCase):
    def setUp(self):
        self.base = load_schema()
        self.proposal = json.loads(target.SPEC.read_text(encoding="utf-8"))

    def test_base_orm_snapshot_is_not_modified(self):
        original = copy.deepcopy(self.base)
        target.target_schema(self.base, self.proposal)
        self.assertEqual(self.base, original)

    def test_target_counts_and_four_unwired_tables_gain_fks(self):
        schema = target.target_schema(self.base, self.proposal)
        self.assertEqual(len(schema["tables"]), len(self.base["tables"]) + 3)
        self.assertEqual(len(schema["foreign_keys"]), len(self.base["foreign_keys"]) + 22)
        for name in self.proposal["add_columns"]:
            self.assertTrue(any(e["child"] == name and e.get("proposed") for e in schema["foreign_keys"]))

    def test_full_drawing_keeps_existing_solid_and_new_dotted_edges(self):
        schema = target.target_schema(self.base, self.proposal)
        source = target.diagram_source(schema, self.proposal, list(schema["tables"]), "TARGET test", False)
        self.assertEqual(source.count("--o"), len(self.base["foreign_keys"]))
        self.assertEqual(source.count("..o"), 22)
        self.assertIn("CHƯA TRIỂN KHAI", source)
        for name, table in self.base["tables"].items():
            self.assertIn(f'entity "{name}"', source)
            for column in table["columns"]:
                self.assertIn(f"{column['name']} : {column['type']}", source)

    def test_every_detail_view_is_explicitly_target(self):
        schema = target.target_schema(self.base, self.proposal)
        for title, selected in target.GROUPS.values():
            source = target.diagram_source(schema, self.proposal, selected, title, True)
            self.assertIn("ĐỀ XUẤT", source)
            self.assertIn("CHƯA TRIỂN KHAI", source)
            self.assertIn("target_schema_dictionary.md", source)

    def test_target_dictionary_and_snapshot_include_every_table(self):
        schema = target.target_schema(self.base, self.proposal)
        with tempfile.TemporaryDirectory() as directory, patch.object(target, "FOLDER", Path(directory)):
            target.write_dictionary(schema)
            text = (Path(directory) / "target_schema_dictionary.md").read_text(encoding="utf-8")
            saved = json.loads((Path(directory) / "target_schema.json").read_text(encoding="utf-8"))
            self.assertEqual(saved, schema)
            self.assertIn("CHƯA TRIỂN KHAI", text)
            for name in schema["tables"]:
                self.assertIn(f"## {name}\n", text)

    def test_clipped_text_rejects_even_if_text_can_be_extracted(self):
        with tempfile.TemporaryDirectory() as directory:
            svg = Path(directory) / "clipped.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                           '<text x="90" y="40" textLength="50">Clipped label</text></svg>', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside SVG"):
                target.validate_text_bounds(svg)

    def test_tenant_links_are_composite_and_source_metrics_match_pattern(self):
        schema = target.target_schema(self.base, self.proposal)
        for name in ["pattern_feedback", "meta_pattern_usage", "rag_pattern_execution_steps"]:
            self.assertTrue(any(e["child"] == name and e["columns"] == ["execution_id", "workspace_id"]
                                for e in schema["foreign_keys"]))
        adjustment = next(e for e in schema["foreign_keys"] if e["child"] == "routing_adjustments"
                          and e["parent"] == "pattern_metrics")
        self.assertEqual(adjustment["target_columns"], ["id", "workspace_id", "pattern_name"])
        self.assertNotEqual(adjustment["ondelete"], "SET NULL")

    def test_non_unique_parent_target_rejects(self):
        self.proposal["new_tables"]["rag_execution_traces"]["unique_keys"] = [["trace_key"]]
        with self.assertRaisesRegex(ValueError, "unique key"):
            target.target_schema(self.base, self.proposal)

    def test_incompatible_fk_types_reject(self):
        self.proposal["new_tables"]["rag_pattern_catalog"]["columns"][0][1] = "UUID"
        with self.assertRaisesRegex(ValueError, "type mismatch"):
            target.target_schema(self.base, self.proposal)

    def test_set_null_on_tenant_composite_rejects(self):
        edge = next(e for e in self.proposal["foreign_keys"] if e[0] == "pattern_feedback" and len(e[1]) > 1)
        edge[4] = "SET NULL"
        with self.assertRaisesRegex(ValueError, "required tenant"):
            target.target_schema(self.base, self.proposal)


if __name__ == "__main__":
    unittest.main()
