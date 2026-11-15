import assert from 'node:assert/strict';
import test from 'node:test';
import { activeGroupAgents } from './agentActivity.ts';
import type { AgentEventEnvelope } from './api';

function event(sequence: number, state = 'thinking', actor = 'a', extra = {}): AgentEventEnvelope {
  return { schema_version: 'agent-event:v1', event_id: `event-${sequence}`, run_id: 'root', sequence, event_type: 'agent_activity', occurred_at: '',
    payload: { actor_run_id: actor, author: { id: actor, name: actor }, state, group: true }, ...extra } as AgentEventEnvelope;
}

test('counts actual distinct active people, not the waiting coordinator', () => {
  const values = [event(1), event(2, 'waiting_peer'), event(3, 'thinking', 'b')];
  assert.deepEqual(activeGroupAgents(values, 'root').map(item => item.author.id), ['b']);
  assert.equal(activeGroupAgents([...values, event(4, 'tool', 'c')], 'root').length, 2);
});
test('replay duplicates and out-of-order events cannot revive completed deliveries', () => {
  assert.deepEqual(activeGroupAgents([event(4, 'completed'), event(1), event(1)], 'root'), []);
});
test('terminal root clears all activity even when a late event arrives', () => {
  for (const type of ['completed', 'failed'] as const) {
    assert.deepEqual(activeGroupAgents([event(1), event(2, '', 'a', { event_type: type }), event(3)], 'root'), []);
  }
});
test('another root, ordinary chat and malformed events do not leak activity', () => {
  assert.deepEqual(activeGroupAgents([event(1)], 'other-root'), []);
  assert.deepEqual(activeGroupAgents([event(1, 'thinking', 'a', { payload: { group: false } })], 'root'), []);
  assert.deepEqual(activeGroupAgents([event(1, 'thinking', 'a', { payload: { group: true, author: {} } })], 'root'), []);
  assert.deepEqual(activeGroupAgents([event(1)]), []);
});
