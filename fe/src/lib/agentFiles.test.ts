import assert from 'node:assert/strict';
import test from 'node:test';
import { partitionAgentFiles } from './agentFiles.ts';

const author = { id: 'lead', name: 'Lead', icon: 'bot', revision: 1 };
const file = { id: 'file', author, kind: 'file', content: 'draft.md', actor_run_id: 'root-actor', recipient_id: null, reply_to: null, sequence: 1, artifact: { artifact_id: 'artifact', filename: 'draft.md', draft: true } };

test('root file joins its spoken answer, not a second avatar response', () => {
  const result = partitionAgentFiles([file], 'lead', 'root-actor');
  assert.deepEqual(result.rootFiles, [file]);
  assert.deepEqual(result.peerExchanges, []);
});

test('a separate delivery by the same Agent retains its own response and file', () => {
  const peerFile = { ...file, id: 'peer-file', actor_run_id: 'peer-actor' };
  const reply = { ...peerFile, id: 'reply', artifact: undefined, kind: 'response', content: 'Saved a draft.' };
  const result = partitionAgentFiles([file, peerFile, reply], 'lead', 'root-actor');
  assert.deepEqual(result.rootFiles, [file]);
  assert.deepEqual(result.peerExchanges, [peerFile, reply]);
});

test('legacy saved file without root metrics is grouped by public delivery lineage', () => {
  assert.deepEqual(partitionAgentFiles([file], 'lead').rootFiles, [file]);
  assert.deepEqual(partitionAgentFiles([file], 'other').rootFiles, []);
});
