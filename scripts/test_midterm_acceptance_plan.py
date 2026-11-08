"""Offline finding coverage and narrow diagram contracts; not runtime acceptance."""
import ast
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md"
FINDINGS = ROOT / "docs/reports/midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md"


class MidtermPlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = PLAN.read_text(encoding="utf-8")
        self.addendum = self.plan.split("## Bổ sung công việc từ tổng hợp giữa kỳ ngày 31/10\n", 1)[1].split("## Gate nghiệm thu tổng", 1)[0]

    def test_acceptance_ids_remain_644_and_unique(self):
        ids = re.findall(r"^- \[[ x]\] `([^`]+)`", self.plan, re.M)
        self.assertEqual(len(ids), 644)
        self.assertEqual(len(set(ids)), 644)

    def test_changed_chat_policy_does_not_inherit_old_acceptance(self):
        chat = self.plan.split("## 16. Chat thống nhất và routing", 1)[1].split("## 17.", 1)[0]
        for obsolete in ("RAG-only", "LLM-only", "cả ba mode", "Đổi mode"):
            self.assertNotIn(obsolete, chat)
        for identifier in ("CHAT-08", "MEM-16"):
            self.assertIn(f"- [ ] `{identifier}`", self.plan)
        self.assertIn("snapshot trước thay đổi", self.plan)
        self.assertIn("cũ không được resume thành Hybrid", chat)

    def test_every_numbered_finding_and_architecture_area_is_mapped(self):
        source = FINDINGS.read_text(encoding="utf-8")
        found = set(re.findall(r"^\| ([EPRD]\d{2}) \|", source, re.M))
        found.update(re.findall(r"^### 9\.\d+\..*— (A\d{2})$", source, re.M))
        labels = " ".join(re.findall(r"^\| ([^|\n]+) \|", self.addendum, re.M))
        mapped = set(re.findall(r"\b[EPRDA]\d{2}\b", labels))
        self.assertEqual(len(found), 49)
        self.assertEqual(mapped, found)

    def test_work_packages_are_not_extra_acceptance_ids(self):
        packages = re.findall(r"^- \[[ x]\] \*\*(W\d{2}) —", self.addendum, re.M)
        self.assertEqual(packages, [f"W{i:02d}" for i in range(11)])

    def test_referenced_acceptance_ids_exist(self):
        ids = set(re.findall(r"^- \[[ x]\] `([^`]+)`", self.plan, re.M))
        refs = set(re.findall(r"`([A-Z]+-(?:\d{2}|[A-G]))`", self.addendum))
        self.assertGreater(len(refs), 40)
        self.assertFalse(refs - ids, refs - ids)

    def test_agent_diagram_lists_actual_retrieval_versions(self):
        source = ast.parse((ROOT / "server/app/services/agentic/adapters/retrieval_tools.py").read_text(encoding="utf-8"))
        constants = {node.targets[0].id: ast.literal_eval(node.value) for node in source.body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in {"TOOL_NAME", "TOOL_VERSION"}}
        definitions = next(node.value for node in ast.walk(source) if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "definitions" for target in node.targets))
        names = [constants[item.elts[0].id] if isinstance(item.elts[0], ast.Name) else ast.literal_eval(item.elts[0])
            for item in definitions.elts]
        self.assertEqual(len(names), 7)
        diagram = (ROOT / "docs/uml/07_agent_full_flow.puml").read_text(encoding="utf-8")
        for name in names:
            self.assertIn(f"{name}:{constants['TOOL_VERSION']}", diagram)
        self.assertFalse("four retrieval tool variants" in diagram, "Obsolete registry bootstrap count")

    def test_chat_legend_does_not_claim_old_retrieval_or_fixed_pool(self):
        diagram = (ROOT / "docs/uml/06_chat_full_flow.puml").read_text(encoding="utf-8")
        for obsolete in ("Re-retrieve if faithfulness", "top-20 → top-5", "raw_citations[:5]"):
            self.assertFalse(obsolete in diagram, f"Obsolete Chat contract: {obsolete}")
        self.assertTrue("tool_preserved_order" in diagram)
        self.assertTrue("native_table_preserved_order" in diagram)


if __name__ == "__main__":
    unittest.main()
