import test from 'node:test';
import assert from 'node:assert/strict';
import { beginChatTurn, executeChatTurn, replayChatRunEvents, stopChatTurn, type ControlledRun } from './chatTurnControl.ts';
import type { AgentEventEnvelope, ChatStreamOptions } from './api';

function admitted() {
  const transports = new Map<string, AbortController>();
  let current = true;
  const options = { conversationId: crypto.randomUUID(), workspaceId: 'workspace', transports, current: () => current };
  const turn = beginChatTurn(options)!;
  return { options, turn, stale() { current = false; } };
}

test('Send and Edit across both surfaces have one synchronous admission', () => {
  const f = admitted();
  assert.equal(beginChatTurn(f.options), null);
  assert.equal(beginChatTurn({ ...f.options, workspaceId: 'other' }), null);
  assert.equal(f.turn.finish(), true);
  const next = beginChatTurn(f.options)!;
  assert.notEqual(next.idempotencyKey, f.turn.idempotencyKey);
  next.finish();
});

test('Send/Edit use one transport, immutable nonce and fenced callbacks', async () => {
  for (const edit of [undefined, 'message']) {
    const f = admitted();
    let received!: ChatStreamOptions;
    const calls: string[] = [];
    const transport = {
      sendMessageStream: async (_room: string, _text: string, value: ChatStreamOptions) => { calls.push('send'); received = value; },
      editMessageStream: async (_room: string, message: string, _text: string, value: ChatStreamOptions) => { calls.push(message); received = value; },
    };
    let tokens = '';
    await executeChatTurn(f.turn, transport, 'hello', { idempotencyKey: 'untrusted', onToken: value => { tokens += value; } }, edit);
    assert.deepEqual(calls, [edit || 'send']);
    assert.equal(received.idempotencyKey, f.turn.idempotencyKey);
    assert.equal(received.signal, f.turn.controller.signal);
    received.onToken?.('one', 0);
    f.turn.controller.abort();
    received.onToken?.('late', 1);
    assert.equal(tokens, 'one');
    f.turn.finish();
  }
});

test('all callbacks are ignored after a session change', async () => {
  const f = admitted();
  let received!: ChatStreamOptions;
  let calls = 0;
  const transport = { sendMessageStream: async (_r: string, _c: string, value: ChatStreamOptions) => { received = value; }, editMessageStream: async () => {} };
  await executeChatTurn(f.turn, transport, 'hello', { onSaved: () => { calls++; }, onError: () => { calls++; }, onReplaceResponse: () => { calls++; } });
  f.stale();
  received.onSaved?.('message'); received.onError?.('late'); received.onReplaceResponse?.('late');
  assert.equal(calls, 0);
  assert.equal(f.turn.finish(), false);
});

test('failure is not retried and old finalization cannot clear a replacement', async () => {
  const f = admitted();
  let calls = 0;
  const transport = { sendMessageStream: async () => { calls++; throw new Error('offline'); }, editMessageStream: async () => {} };
  await assert.rejects(executeChatTurn(f.turn, transport, 'hello', {}), /offline/);
  assert.equal(calls, 1);
  const next = new AbortController();
  f.options.transports.set(f.turn.conversationId, next);
  assert.equal(f.turn.finish(), false);
  assert.equal(f.options.transports.get(f.turn.conversationId), next);
});

test('stale admission cannot send and acknowledged Stop retains cleanup ownership', async () => {
  const f = admitted();
  f.turn.controller.abort();
  f.options.transports.delete(f.turn.conversationId);
  await assert.rejects(executeChatTurn(f.turn, { sendMessageStream: async () => assert.fail(), editMessageStream: async () => assert.fail() }, 'hello', {}), { name: 'AbortError' });
  assert.equal(beginChatTurn(f.options), null);
  assert.equal(f.turn.finish(), true);
});

function event(sequence: number, runId = 'root'): AgentEventEnvelope {
  return { event_id: `event-${sequence}`, schema_version: 'v1', run_id: runId, sequence,
    event_type: 'step_started', occurred_at: '', payload: {} };
}

test('read-only replay sorts/deduplicates and never skips to an unreceived cursor', async () => {
  const seen: number[] = [];
  const cursor = await replayChatRunEvents({ runId: 'root', afterSequence: 1, current: () => true,
    fetchEvents: async () => ({ items: [event(3), event(1), event(2), event(3)], next_sequence: 999 }),
    onEvents: rows => seen.push(...rows.map(row => row.sequence)) });
  assert.deepEqual(seen, [2, 3]);
  assert.equal(cursor, 3);
});

test('replay refuses another root and never publishes after session change', async () => {
  await assert.rejects(replayChatRunEvents({ runId: 'root', afterSequence: 0, current: () => true,
    fetchEvents: async () => ({ items: [event(1, 'foreign')], next_sequence: 1 }), onEvents: () => assert.fail() }), /scope/);
  let current = true;
  assert.equal(await replayChatRunEvents({ runId: 'root', afterSequence: 0, current: () => current,
    fetchEvents: async () => { current = false; return { items: [event(1)], next_sequence: 1 }; }, onEvents: () => assert.fail() }), 0);
});

function setup() {
  const transport = new AbortController();
  const transports = new Map([['room', transport]]);
  let runs: ControlledRun[] = [];
  let calls = 0;
  const options = { scope: crypto.randomUUID(), conversationId: 'room', transport, transports,
    current: () => true, discover: true, listRuns: async () => runs,
    stopRun: async (_runId: string) => { calls++; } };
  return { options, setRuns(value: ControlledRun[]) { runs = value; }, calls: () => calls };
}

test('Stop awaits the server acknowledgement before aborting the transport', async () => {
  const f = setup();
  f.setRuns([{ id: 'run', status: 'running' }]);
  let release!: () => void;
  f.options.stopRun = () => new Promise<void>(resolve => { release = resolve; });
  const pending = stopChatTurn(f.options);
  await Promise.resolve();
  assert.equal(f.options.transport.signal.aborted, false);
  release();
  assert.equal(await pending, 'stopped');
  assert.equal(f.options.transport.signal.aborted, true);
  assert.equal(f.options.transports.size, 0);
});

test('unconfirmed Stop preserves ownership and can be retried explicitly', async () => {
  const f = setup();
  f.setRuns([{ id: 'run', status: 'running' }]);
  f.options.stopRun = async () => { throw new Error('offline'); };
  await assert.rejects(stopChatTurn(f.options), /offline/);
  assert.equal(f.options.transport.signal.aborted, false);
  assert.equal(f.options.transports.get('room'), f.options.transport);
  f.options.stopRun = async () => {};
  assert.equal(await stopChatTurn(f.options), 'stopped');
});

test('both surfaces coalesce Stop for the same request ownership', async () => {
  const f = setup();
  f.setRuns([{ id: 'run', status: 'running' }]);
  const first = stopChatTurn(f.options);
  const second = stopChatTurn(f.options);
  assert.equal(first, second);
  await first;
  assert.equal(f.calls(), 1);
});

test('discovery handles queued and human-waiting independent runs', async () => {
  for (const status of ['queued', 'resume_queued', 'waiting_human']) {
    const f = setup();
    f.setRuns([{ id: 'run', status }]);
    await stopChatTurn(f.options);
    assert.equal(f.calls(), 1);
  }
});

test('before admission Stop only cancels the owned request transport', async () => {
  const f = setup();
  assert.equal(await stopChatTurn(f.options), 'stopped');
  assert.equal(f.calls(), 0);
});

test('completion race verifies the exact old root, never cancels a newer root', async () => {
  const f = setup();
  f.setRuns([{ id: 'old', status: 'completed' }, { id: 'new', status: 'running' }]);
  f.options.stopRun = async id => { assert.equal(id, 'old'); throw { status: 409 }; };
  assert.equal(await stopChatTurn({ ...f.options, knownRunId: 'old' }), 'completed');
});

test('409 is not treated as an acknowledgement for an active or missing root', async () => {
  for (const runs of [[], [{ id: 'old', status: 'running' }]]) {
    const f = setup();
    f.setRuns(runs);
    f.options.stopRun = async () => { throw { status: 409 }; };
    await assert.rejects(stopChatTurn({ ...f.options, knownRunId: 'old' }));
    assert.equal(f.options.transport.signal.aborted, false);
  }
});

test('late discovery cannot stop a replacement request or another session', async () => {
  for (const change of ['transport', 'session']) {
    const f = setup();
    let release!: (runs: ControlledRun[]) => void;
    f.options.listRuns = () => new Promise(resolve => { release = resolve; });
    const waiting = stopChatTurn(f.options);
    if (change === 'transport') f.options.transports.set('room', new AbortController());
    else f.options.current = () => false;
    release([{ id: 'new', status: 'running' }]);
    assert.equal(await waiting, 'stale');
    assert.equal(f.calls(), 0);
    assert.equal(f.options.transport.signal.aborted, false);
  }
});

test('abort listeners cannot make old cleanup remove a newer controller', async () => {
  const f = setup();
  const replacement = new AbortController();
  f.options.transport.signal.addEventListener('abort', () => f.options.transports.set('room', replacement));
  assert.equal(await stopChatTurn(f.options), 'stale');
  assert.equal(f.options.transports.get('room'), replacement);
});
