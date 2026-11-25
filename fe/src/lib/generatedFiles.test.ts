import test from 'node:test';
import assert from 'node:assert/strict';
import { fileAnswerAvailable, generatedFileFormats } from './generatedFiles.ts';

test('native formats include JSON without dropping the seven existing exports', () => {
  assert.deepEqual([...generatedFileFormats].sort(), ['csv', 'docx', 'json', 'md', 'pdf', 'pptx', 'txt', 'xlsx']);
  assert.equal(new Set(generatedFileFormats).size, generatedFileFormats.length);
});
test('failed historical answers never expose a file or export control', () => {
  for (const metadata of [{ status: 'error' }, { source_policy: { state: 'error' } },
    { quality: { source_policy: { state: 'unavailable' } } }, { quality: { generation: { failed: true } } },
    { quality: { source_unavailable: true } }, { input_blocked: true }]) assert.equal(fileAnswerAvailable(metadata), false);
  for (const state of ['supported', 'partial', 'missing', 'conflict']) assert.equal(fileAnswerAvailable({ source_policy: { state } }), true);
  assert.equal(fileAnswerAvailable(undefined), true);
});
