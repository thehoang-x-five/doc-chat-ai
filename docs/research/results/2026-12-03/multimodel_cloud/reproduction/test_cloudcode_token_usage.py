"""Exercise the exact staged production method without credentials or network."""
import ast
from pathlib import Path
import unittest
from typing import Any, Dict, Optional


def extract(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CloudCodeClient")
    function = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_extract_usage")
    function.decorator_list = []
    namespace = {"Dict": Dict, "Any": Any, "Optional": Optional}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), namespace)
    return namespace["_extract_usage"]


class TokenUsageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.method = staticmethod(extract(Path(__file__).with_name("cloudcode_provider_candidate.py")))

    def test_visible_only_unchanged(self):
        self.assertEqual(self.method({"usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4}}), (10, 4))

    def test_thinking_is_counted(self):
        self.assertEqual(self.method({"response": {"usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4, "thoughtsTokenCount": 26}}}), (10, 30))

    def test_snake_case_thinking(self):
        self.assertEqual(self.method({"usage_metadata": {"prompt_token_count": 10, "candidates_token_count": 0, "thoughts_token_count": 8}}), (10, 8))

    def test_generic_total_not_double_counted(self):
        self.assertEqual(self.method({"usageMetadata": {"inputTokens": 10, "outputTokens": 30, "thoughtsTokenCount": 26}}), (10, 30))

    def test_absent_output_remains_unknown(self):
        self.assertEqual(self.method({"usageMetadata": {"promptTokenCount": 10, "thoughtsTokenCount": 26}}), (10, None))

    def test_absent_usage_remains_unknown(self):
        self.assertEqual(self.method({}), (None, None))

    def test_negative_thinking_ignored(self):
        self.assertEqual(self.method({"usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4, "thoughtsTokenCount": -26}}), (10, 4))

    def test_root_output_budget_sees_reasoning(self):
        import sys
        sys.path.insert(0, "/app")
        from app.services.agentic.budget import BudgetTracker, BudgetExceeded
        from app.services.agentic.contracts import RunBudget
        _, total_output = self.method({"usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4, "thoughtsTokenCount": 260}})
        with self.assertRaises(BudgetExceeded):
            BudgetTracker(RunBudget(max_output_tokens=128)).consume_tokens(10, total_output)


if __name__ == "__main__":
    unittest.main()
