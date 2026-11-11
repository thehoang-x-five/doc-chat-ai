import assert from 'node:assert/strict';
import test from 'node:test';
import { agentTargetKey, readAgentTarget, writeAgentTarget } from './agentTargetStorage.ts';

test('Agent target cache is scoped by principal, workspace and conversation', () => {
  const data = new Map<string, string>();
  const storage = { getItem: (key: string) => data.get(key) ?? null, setItem: (key: string, value: string) => { data.set(key, value); }, removeItem: (key: string) => { data.delete(key); } };
  const agent = { id: '12345678-1234-4234-a234-123456789abc', current_revision: 2 };
  writeAgentTarget(storage, 'owner:workspace', 'room', agent);
  assert.deepEqual(readAgentTarget(storage, 'owner:workspace', 'room'), { id: agent.id, revision: 2 });
  assert.equal(readAgentTarget(storage, 'other:workspace', 'room'), null);
  assert.equal(readAgentTarget(storage, 'owner:other', 'room'), null);
  assert.equal(readAgentTarget(storage, 'owner:workspace', 'other'), null);
  writeAgentTarget(storage, 'owner:workspace', 'room', null);
  assert.equal(readAgentTarget(storage, 'owner:workspace', 'room'), null);
});

test('Broken or unavailable session storage never becomes an Agent grant', () => {
  for (const raw of ['not-json', '{"id":"shell","revision":1}', JSON.stringify({ id: '-'.repeat(36), revision: 1 }), 'null', 'x'.repeat(201)]) {
    const storage = { getItem: () => raw, setItem: () => {}, removeItem: () => {} };
    assert.equal(readAgentTarget(storage, 'owner:workspace', 'room'), null);
  }
  assert.notEqual(agentTargetKey('owner:workspace', 'a'), agentTargetKey('owner:workspace', 'b'));
});
