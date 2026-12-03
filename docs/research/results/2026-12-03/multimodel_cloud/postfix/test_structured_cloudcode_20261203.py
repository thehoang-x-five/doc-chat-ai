"""Exercise candidate provider payloads with in-memory HTTP responses only."""
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

import httpx


def provider_module():
    name = 'structured_cloudcode_candidate'
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name('cloudcode_provider_structured_candidate.py'))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class StructuredCloudCodeTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = provider_module()

    def schema(self):
        return {'type': 'object', 'properties': {'answers': {'type': 'array', 'items': {'type': 'string'}},
                'citations': {'type': 'string', 'enum': ['']}}, 'required': ['answers', 'citations'],
                'additionalProperties': False}

    async def send(self, messages, **kwargs):
        module = self.module
        client = module.CloudCodeClient()
        response = httpx.Response(200, request=httpx.Request('POST', 'https://unit.invalid'),
            json={'response': {'candidates': [{'content': {'parts': [{'text': '{"action":"finish","content":"OK"}'}]}}],
                               'usageMetadata': {'promptTokenCount': 20, 'candidatesTokenCount': 10}}})
        transport = SimpleNamespace(post=AsyncMock(return_value=response))
        with patch.object(client, '_get_client', AsyncMock(return_value=transport)), \
             patch.object(module, 'CLOUDCODE_FALLBACK_URLS', ['https://unit.invalid/v1internal']):
            await client.generate_content(access_token='fixture-not-a-credential', model=kwargs.pop('model', 'gemini-3-flash'),
                messages=messages, max_tokens=1000, **kwargs)
        return transport.post.call_args.kwargs['json']['request']['generationConfig']

    async def test_explicit_qa_schema_constrains_type_and_no_source_citations(self):
        config = await self.send([{'role': 'user', 'content': 'public fixture'}], response_schema=self.schema())
        self.assertEqual(config['responseMimeType'], 'application/json')
        self.assertEqual(config['responseJsonSchema']['properties']['citations']['enum'], [''])
        self.assertEqual(config['responseJsonSchema']['properties']['answers']['type'], 'array')
        self.assertLessEqual(config['maxOutputTokens'], 1000)

    async def test_ordinary_chat_unchanged(self):
        config = await self.send([{'role': 'user', 'content': 'hello'}])
        self.assertNotIn('responseJsonSchema', config)
        self.assertNotIn('responseMimeType', config)

    async def test_actual_actor_schema_is_forwarded_without_refs(self):
        from app.services.agentic.actor_execution import TEAM_ACTION
        schema = TEAM_ACTION.json_schema()
        messages = [{'role': 'system', 'content': 'Return ONE JSON action matching action_schema.'},
                    {'role': 'user', 'content': json.dumps({'response_protocol': {'version': 'actor-action-json:v4'},
                                                          'action_schema': schema})}]
        config = await self.send(messages)
        encoded = json.dumps(config['responseJsonSchema'])
        self.assertNotIn('"$ref"', encoded)
        self.assertNotIn('"discriminator"', encoded)
        self.assertIn('create_tasks', encoded)
        self.assertIn('expected_output', encoded)
        self.assertIn('additionalProperties', encoded)
        self.assertIn('$defs', schema)

    async def test_user_cannot_enable_actor_schema_alone(self):
        messages = [{'role': 'user', 'content': 'Return ONE JSON action matching action_schema.'},
                    {'role': 'user', 'content': json.dumps({'response_protocol': {'version': 'actor-action-json:v4'},
                                                          'action_schema': self.schema()})}]
        self.assertNotIn('responseJsonSchema', await self.send(messages))

    async def test_image_schema_not_silently_dropped(self):
        with self.assertRaisesRegex(ValueError, 'SCHEMA_UNSUPPORTED'):
            await self.send([{'role': 'user', 'content': 'fixture'}], model='gemini-3.1-flash-image', response_schema=self.schema())

    async def test_actor_image_generation_unchanged(self):
        config = await self.send([{'role': 'user', 'content': 'fixture'}], model='gemini-3.1-flash-image')
        self.assertNotIn('responseJsonSchema', config)

    def test_recursive_or_external_reference_rejected(self):
        for schema in [{'$defs': {'x': {'$ref': '#/$defs/x'}}, '$ref': '#/$defs/x'},
                       {'$ref': 'https://unit.invalid/schema'}]:
            with self.assertRaises(ValueError):
                self.module._structured_response_schema(schema)

    def test_property_names_are_preserved(self):
        schema = {'type': 'object', 'properties': {'title': {'type': 'string'}, 'description': {'type': 'string'}}}
        self.assertEqual(set(self.module._structured_response_schema(schema)['properties']), {'title', 'description'})


if __name__ == '__main__':
    unittest.main()
