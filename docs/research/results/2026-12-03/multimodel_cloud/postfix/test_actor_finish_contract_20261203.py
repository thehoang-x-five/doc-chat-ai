"""Check the exact candidate message tail without providers, DB or private data."""
import ast
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
CANDIDATE = HERE / 'actor_structured_candidate_20261203.py'
ORIGINAL = Path('/app/app/services/agentic/actor_execution.py')


class ActorFinishContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(CANDIDATE.read_text(encoding='utf-8'))
        cls.actor = next(n for n in cls.tree.body if isinstance(n, ast.ClassDef) and n.name == 'AgentActor')
        cls.messages = next(n for n in cls.actor.body if isinstance(n, ast.FunctionDef) and n.name == 'messages')

    def render_tail(self, group):
        index = next(i for i, n in enumerate(self.messages.body) if isinstance(n, ast.Assign)
                     and any(isinstance(t, ast.Name) and t.id == 'limit' for t in n.targets))
        schema = {'$defs': {'FinishAction': {'properties': {'content': {'type': 'string', 'maxLength': 24000}}}}}
        inbox = {'response_protocol': {'max_finish_characters': 1904, 'max_output_tokens_this_call': 1000}, 'action_schema': schema}
        messages = [{'role': 'system', 'content': 'fixture'}, {'role': 'user', 'content': '{}'}, {'role': 'user', 'content': 'tool history fixture'}]
        code = ast.Module(body=self.messages.body[index:-1], type_ignores=[])
        namespace = {'inbox': inbox, 'messages': messages, 'json': json, 'runtime': SimpleNamespace(group=group)}
        exec(compile(code, '<exact-actor-contract-tail>', 'exec'), namespace)
        return inbox, messages

    def test_direct_actor_gets_current_call_contract_after_history(self):
        inbox, messages = self.render_tail(None)
        contract = json.loads(messages[-1]['content'])['current_response_contract']
        self.assertEqual(contract['max_output_tokens'], 1000)
        self.assertEqual(contract['max_finish_characters'], 1904)
        self.assertIn('unfinished scope', contract['instruction'])
        self.assertEqual(inbox['action_schema']['$defs']['FinishAction']['properties']['content']['maxLength'], 1904)

    def test_team_and_direct_share_format_not_private_context(self):
        self.assertEqual(self.render_tail(None)[1][-1], self.render_tail(SimpleNamespace())[1][-1])

    def test_parser_budget_and_permissions_unchanged(self):
        original = ast.parse(ORIGINAL.read_text(encoding='utf-8'))
        old_actor = next(n for n in original.body if isinstance(n, ast.ClassDef) and n.name == 'AgentActor')
        for name in ['generate', 'run', 'use_tool']:
            old = next(n for n in old_actor.body if getattr(n, 'name', None) == name)
            new = next(n for n in self.actor.body if getattr(n, 'name', None) == name)
            self.assertEqual(ast.dump(old), ast.dump(new), name)
        old_parser = next(n for n in original.body if getattr(n, 'name', None) == 'parse_action')
        new_parser = next(n for n in self.tree.body if getattr(n, 'name', None) == 'parse_action')
        self.assertEqual(ast.dump(old_parser), ast.dump(new_parser))


if __name__ == '__main__':
    unittest.main()
