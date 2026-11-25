import test from 'node:test';
import assert from 'node:assert/strict';
import { parseActorWait } from './actorWait.ts';
const id = '12345678-1234-1234-1234-123456789abc';
const value = { version: 'actor-wait:v1', id, run_id: id, actor_id: id, actor_run_id: id,
  question_message_id: id, revision: 1, status: 'pending', expires_at: '2099-01-01T00:00:00Z', automatic_retry: false };
test('actor wait accepts only bounded server identity and known lifecycle states', () => {
  for (const status of ['pending', 'queued', 'running', 'answered', 'cancelled', 'failed', 'expired', 'superseded'])
    assert.equal(parseActorWait({ ...value, status })?.status, status);
  assert.equal(parseActorWait({ ...value, revision: 3 })?.revision, 3);
});
test('unknown, stale, malformed and auto-retry wait DTOs fail closed', () => {
  for (const patch of [{ id: 'not-an-id' }, { run_id: 'x' }, { version: 'legacy' }, { revision: 4 },
    { revision: 1.1 }, { revision: 0 }, { automatic_retry: true }, { status: 'complete' },
    { expires_at: 'invalid' }, { reply_message_id: 'private' }])
    assert.equal(parseActorWait({ ...value, ...patch }), null);
  for (const value of [null, undefined, 'text', [], {}]) assert.equal(parseActorWait(value), null);
});

const approval = { ...value, kind: 'approval', proposed_action: {
  version: 'actor-action-approval:v1', tool: 'create_study_artifact:v1', payload_hash: 'a'.repeat(64),
  model: 'fixture-text', arguments: { artifact_type: 'quiz', title: 'Quiz', count: 5 },
  sources: [{ id, title: 'Selected source', version_id: id }],
} };

test('approval parses only the frozen supported action and explicit decisions', () => {
  assert.equal(parseActorWait(approval)?.kind, 'approval');
  for (const decision of ['approve', 'reject', null]) assert.ok(parseActorWait({ ...approval, decision }));
  for (const patch of [{ decision: 'yes' }, { kind: 'tool' }, { proposed_action: null }])
    assert.equal(parseActorWait({ ...approval, ...patch }), null);
});

test('unsupported tools, invalid action identity and malformed review payload fail closed', () => {
  for (const patch of [{ version: 'legacy' }, { tool: 'http:v1' }, { payload_hash: 'bad' },
    { model: 123 }, { arguments: null }, { arguments: { title: 'Missing type' } },
    { arguments: { artifact_type: 'quiz', title: 'Quiz', count: 41 } },
    { sources: [] }, { sources: [null] }, { sources: [{ id: 'bad', title: 'x', version_id: null }] }])
    assert.equal(parseActorWait({ ...approval, proposed_action: { ...approval.proposed_action, ...patch } }), null);
});

test('Auto model null remains a valid frozen approval policy', () => {
  const parsed = parseActorWait({ ...approval, proposed_action: { ...approval.proposed_action, model: null } });
  assert.equal(parsed?.kind, 'approval');
  assert.equal(parsed?.proposed_action?.model, null);
});
