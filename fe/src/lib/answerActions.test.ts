import assert from 'node:assert/strict';
import test from 'node:test';
import { answerActionsReady, peerAnswerActionsReady, agentReplyMetadata } from './answerActions.ts';

test('only completed saved responses expose actions, for ordinary Chat and all group authors', () => {
  const saved = { id: 'saved-message', content: 'Published answer' };
  assert.equal(answerActionsReady(saved), true);
  assert.equal(answerActionsReady({ ...saved, status: 'saved' }), true);
  for (const status of ['pending', 'error', 'cancelled']) assert.equal(answerActionsReady({ ...saved, status }), false);
  assert.equal(answerActionsReady({ ...saved, isLocalStreaming: true }), false);
  assert.equal(answerActionsReady({ ...saved, id: 'streaming-123' }), false);
  assert.equal(answerActionsReady({ ...saved, content: '  ' }), false);
});

test('a completed public peer is actionable while its parent is pending or failed', () => {
  const peer = { kind: 'response', content: 'Published peer work' };
  assert.equal(peerAnswerActionsReady(peer, 'confirmed-root-run', false), true);
  assert.equal(peerAnswerActionsReady(peer, undefined, true), true);
  assert.equal(peerAnswerActionsReady(peer, undefined, false), false);
  for (const kind of ['request', 'file', 'tool', 'partial']) assert.equal(peerAnswerActionsReady({ ...peer, kind }, 'confirmed-root-run', true), false);
  assert.equal(peerAnswerActionsReady({ ...peer, content: ' ' }, 'root', true), false);
});

test('per-agent footer uses only that delivery metrics, with honest estimates and no invented legacy totals', () => {
  assert.equal(agentReplyMetadata(undefined, true), '');
  assert.equal(agentReplyMetadata({ model_used: 'Actual model', total_tokens: 42, latency_ms: 1520, usage_source: 'provider' }, true), 'Mô hình: Actual model · Tokens: 42 · Thời gian: 1.5s');
  assert.equal(agentReplyMetadata({ total_tokens: 0, latency_ms: 0, usage_source: 'estimated' }, false), 'Tokens: ≈ 0 · Time: 0ms');
  assert.equal(agentReplyMetadata({ total_tokens: NaN, latency_ms: -1 }, true), '');
});
