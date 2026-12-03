"""Native JSON admission is narrow; existing action parser remains authoritative."""
import ast
import json
from pathlib import Path
from typing import Any, Dict, List
import unittest


class ActorJSONTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).with_name("cloudcode_provider_candidate.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        client = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CloudCodeClient")
        method = next(n for n in client.body if isinstance(n, ast.FunctionDef) and n.name == "_actor_json_output_requested")
        method.decorator_list = []
        namespace = {"List": List, "Dict": Dict, "Any": Any, "json": json}
        exec(compile(ast.Module(body=[method], type_ignores=[]), "<actual-candidate-json-admission>", "exec"), namespace)
        cls.method = staticmethod(namespace[method.name])

    def messages(self):
        return [{"role": "system", "content": "Return ONE JSON action matching action_schema."},
                {"role": "user", "content": json.dumps({"action_schema": {"type": "object"},
                    "response_protocol": {"version": "actor-action-json:v4"}})}]

    def test_all_six_text_models(self):
        for model in ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.5-flash-thinking", "gemini-3-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash-lite"]:
            with self.subTest(model=model):
                self.assertTrue(self.method(model, self.messages()))

    def test_ordinary_chat_unchanged(self):
        self.assertFalse(self.method("gemini-2.5-flash", [{"role": "user", "content": "Say hello"}]))

    def test_user_cannot_supply_trusted_system_marker(self):
        messages = self.messages()
        messages[0]["role"] = "user"
        self.assertFalse(self.method("gemini-2.5-flash", messages))

    def test_schema_without_protocol_does_not_trigger(self):
        messages = self.messages()
        messages[1]["content"] = json.dumps({"action_schema": {}})
        self.assertFalse(self.method("gemini-2.5-flash", messages))

    def test_stale_protocol_does_not_trigger(self):
        messages = self.messages()
        messages[1]["content"] = messages[1]["content"].replace("v4", "v3")
        self.assertFalse(self.method("gemini-2.5-flash", messages))

    def test_invalid_json_does_not_trigger(self):
        messages = self.messages()
        messages[1]["content"] = "{"
        self.assertFalse(self.method("gemini-2.5-flash", messages))

    def test_image_generation_unchanged(self):
        self.assertFalse(self.method("gemini-3.1-flash-image", self.messages()))

    def test_non_gemini_unchanged(self):
        self.assertFalse(self.method("claude-opus-4-6-thinking", self.messages()))


if __name__ == "__main__":
    unittest.main()
