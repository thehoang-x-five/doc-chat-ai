import assert from 'node:assert/strict';
import test from 'node:test';
import { groupTaskTurns, replyRecipient, type TaskMessage, type TeamExchange } from './groupTasks.ts';
import type { AgentEventEnvelope } from './api.ts';

const lead = { id: 'lead', name: 'Lead' }, member = { id: 'member', name: 'Member' };
const assignment: TeamExchange = { id: 'task1', author: lead, recipient_id: member.id, reply_to: null, sequence: 1, kind: 'request', content: 'Read only the assigned source' };
const reply: TeamExchange = { id: 'reply1', author: member, recipient_id: null, reply_to: assignment.id, sequence: 2, kind: 'response', content: 'Verified contribution', actor_run_id: 'child1' };
function activity(sequence: number, state: string, extra = {}): AgentEventEnvelope {
  return { schema_version: 'agent-event:v1', event_id: `event${sequence}`, sequence, run_id: 'root', occurred_at: '', event_type: 'agent_activity', payload: { author: member, actor_run_id: 'child1', task_id: assignment.id, state, group: true, ...extra } };
}
function messages(rows: TeamExchange[] = [assignment], events: AgentEventEnvelope[] = [], status?: string): TaskMessage[] {
  return [{ id: 'u1', role: 'user', content: 'Original goal' }, { id: 'a1', role: 'assistant', content: 'Synthesis', isLocalStreaming: !status,
    messageMetadata: { agent_run_id: 'root', group_coordinator: lead, group_revision: 1, collaboration: rows, agent_trace: events, agent_status: status } }];
}
test('each actual request is a separate task, even for the same assignee', () => {
  const tasks = groupTaskTurns(messages([assignment, reply, { ...assignment, id: 'task2', sequence: 3 }]), [lead, member])[0].tasks;
  assert.equal(tasks.length, 2);
  assert.equal(tasks[0].state, 'completed');
  assert.equal(tasks[1].state, 'queued');
  assert.equal(tasks[1].replies.length, 0);
});
test('activity correlates by task ID, not a reused member identity', () => {
  const tasks = groupTaskTurns(messages([assignment, { ...assignment, id: 'task2', sequence: 3 }], [activity(4, 'tool', { task_id: 'task2', tool: 'read_source_chunks:v1' })]))[0].tasks;
  assert.equal(tasks[0].state, 'queued');
  assert.equal(tasks[1].state, 'tool');
  assert.equal(tasks[1].activities[0].tool, 'read_source_chunks:v1');
});
test('does not infer task completion from internal actor completion', () => {
  assert.equal(groupTaskTurns(messages([assignment], [activity(2, 'completed')]))[0].tasks[0].state, 'not_recorded');
});
test('a file alone is not task completion', () => {
  assert.equal(groupTaskTurns(messages([assignment, { ...reply, kind: 'file' }], [], 'completed'))[0].tasks[0].state, 'not_recorded');
});
test('local peer failure survives successful root synthesis', () => {
  assert.equal(groupTaskTurns(messages([assignment], [activity(2, 'failed')], 'completed'))[0].tasks[0].state, 'failed');
});
test('public clarification is needs input, not completed', () => {
  assert.equal(groupTaskTurns(messages([assignment, { ...reply, kind: 'question' }], [], 'completed'))[0].tasks[0].state, 'waiting_human');
});
test('root failure clears stale active tasks without hiding already returned work', () => {
  const tasks = groupTaskTurns(messages([assignment, reply, { ...assignment, id: 'task2', sequence: 3 }], [], 'failed'))[0].tasks;
  assert.equal(tasks[0].state, 'completed');
  assert.equal(tasks[1].state, 'failed');
});
test('local Stop clears unfinished tasks and never shows draft synthesis', () => {
  const rows = messages([assignment], [activity(2, 'thinking')]);
  rows[1].status = 'cancelled';
  const turn = groupTaskTurns(rows)[0];
  assert.equal(turn.tasks[0].state, 'cancelled');
  assert.equal(turn.answer, '');
});
test('old records lacking activity stay explicitly unknown after root completion', () => {
  assert.equal(groupTaskTurns(messages([assignment], [], 'completed'))[0].tasks[0].state, 'not_recorded');
});
test('legacy activity without task ID needs an exact actor run in a public reply', () => {
  const event = activity(2, 'tool', { task_id: undefined });
  assert.equal(groupTaskTurns(messages([assignment], [event]))[0].tasks[0].activities.length, 0);
  assert.equal(groupTaskTurns(messages([assignment, reply], [event]))[0].tasks[0].activities.length, 1);
});
test('deduplicates SSE replay, sorts activity and rejects foreign root events', () => {
  const event = activity(2, 'thinking');
  const turn = groupTaskTurns(messages([assignment], [activity(3, 'tool'), event, event, { ...activity(4, 'failed'), run_id: 'foreign' }]))[0];
  assert.equal(turn.tasks[0].activities.length, 2);
  assert.equal(turn.tasks[0].state, 'tool');
});
test('saved trace without root ID is scoped through its saved assistant message', () => {
  const event = activity(2, 'thinking');
  delete event.run_id;
  assert.equal(groupTaskTurns(messages([assignment], [event]))[0].tasks[0].state, 'thinking');
});
test('live agent_message projects assignment before final metadata arrives', () => {
  const event = { ...activity(2, 'thinking'), event_type: 'agent_message', payload: assignment } as AgentEventEnvelope;
  assert.equal(groupTaskTurns(messages([], [event, event]))[0].tasks.length, 1);
});
test('only the assigned member can return the task result', () => {
  assert.equal(groupTaskTurns(messages([assignment, { ...reply, author: lead }]))[0].tasks[0].state, 'queued');
});
test('does not turn prose, tool traces or unknown requests into assignments', () => {
  assert.equal(groupTaskTurns(messages([{ ...assignment, kind: 'tool' }, { ...assignment, id: 'other', recipient_id: null }]))[0].tasks.length, 0);
});
test('turn goals/results stay separate and newest is first', () => {
  const rows = [...messages([assignment, reply], [], 'completed'), ...messages([], [], 'completed').map(row => ({ ...row, id: row.id + '2', content: row.role === 'user' ? 'New goal' : 'New synthesis' }))];
  const turns = groupTaskTurns(rows);
  assert.equal(turns[0].goal, 'New goal');
  assert.equal(turns[0].tasks.length, 0);
  assert.equal(turns[1].goal, 'Original goal');
});
test('removed branch/messages never appear via a private run fetch', () => {
  assert.deepEqual(groupTaskTurns([]), []);
  assert.deepEqual(groupTaskTurns([{ id: 'chat', role: 'assistant', content: 'Plain Chat' }]), []);
});
test('mentions resolve the actual recipient or the correlated request author', () => {
  assert.equal(replyRecipient(reply, [assignment, reply])?.id, lead.id);
  assert.equal(replyRecipient({ ...reply, recipient_id: 'missing' }, [assignment, reply]), undefined);
  assert.equal(replyRecipient({ ...reply, reply_to: 'missing' }, [assignment, reply]), undefined);
});
test('recipient snapshot supports an assigned member before its first response', () => {
  const request = { ...assignment, recipient: member };
  assert.equal(replyRecipient(request, [request])?.name, member.name);
  assert.equal(groupTaskTurns(messages([request]))[0].tasks[0].assignee?.name, member.name);
});
test('an addressed member never replaces the configured team lead', () => {
  const rows = messages();
  delete rows[1].messageMetadata!.group_coordinator;
  rows[1].messageMetadata!.responding_agent = member;
  assert.equal(groupTaskTurns(rows, [], lead)[0].lead?.id, lead.id);
});
test('peer messages are discussion, not accepted task results', () => {
  const note = { ...reply, kind: 'message', recipient_id: lead.id };
  const task = groupTaskTurns(messages([assignment, note]))[0].tasks[0];
  assert.equal(task.state, 'queued');
  assert.equal(task.replies.length, 0);
  assert.equal(task.messages.length, 1);
});
test('the lead receiving the current request is visible before assigning any task', () => {
  const rows: TaskMessage[] = [{ id: 'u', role: 'user', content: 'New team goal' },
    { id: 'a', role: 'assistant', content: '', isLocalStreaming: true, status: 'pending' }];
  const turn = groupTaskTurns(rows, [], lead)[0];
  assert.equal(turn.goal, 'New team goal');
  assert.equal(turn.state, 'thinking');
  assert.equal(turn.tasks.length, 0);
  assert.equal(turn.lead?.id, lead.id);
});

const descriptor = { id: assignment.id, key: 'read', title: 'Read Iris metadata', expected_output: 'Total samples, classes and count per class with citations', depends_on: [] as string[], state: 'queued', assignee: null as typeof member | null };
test('an open queue task is visible before a member claims it', () => {
  const request = { ...assignment, recipient_id: null, task: descriptor };
  const task = groupTaskTurns(messages([request]))[0].tasks[0];
  assert.equal(task.title, descriptor.title);
  assert.equal(task.expectedOutput, descriptor.expected_output);
  assert.equal(task.assignee, undefined);
  assert.equal(task.state, 'queued');
});
test('claim metadata binds an open task to its actual owner and result', () => {
  const request = { ...assignment, recipient_id: null, task: descriptor };
  const event = activity(3, 'claimed', { task: { ...descriptor, state: 'running', assignee: member } });
  const task = groupTaskTurns(messages([request, reply], [event], 'completed'))[0].tasks[0];
  assert.equal(task.assignee?.id, member.id);
  assert.equal(task.state, 'completed');
  assert.equal(task.replies.length, 1);
});
test('a completed task has no ongoing historical activity', () => {
  const task = groupTaskTurns(messages([assignment, reply], [activity(2, 'thinking'), activity(3, 'tool'), activity(4, 'completed')], 'completed'))[0].tasks[0];
  assert.equal(task.state, 'completed');
  assert.ok(task.activities.every(item => !item.ongoing));
});
test('only the current last activity can animate during streaming', () => {
  const task = groupTaskTurns(messages([assignment], [activity(2, 'thinking'), activity(3, 'tool')]))[0].tasks[0];
  assert.deepEqual(task.activities.map(item => item.ongoing), [false, true]);
});
test('blocked dependencies and budget deferrals survive a completed turn', () => {
  for (const state of ['blocked', 'deferred'] as const) {
    const details = { ...descriptor, state, depends_on: ['task-before'], reason: state === 'blocked' ? 'dependency_not_completed' : 'shared_budget_limit' };
    const request = { ...assignment, task: details };
    const task = groupTaskTurns(messages([request], [activity(2, state, { task: details })], 'completed'))[0].tasks[0];
    assert.equal(task.state, state);
    assert.deepEqual(task.dependsOn, ['task-before']);
    assert.equal(task.reason, details.reason);
    assert.ok(task.activities.every(item => !item.ongoing));
  }
});
test('unrelated task descriptors cannot change the title, owner or completion', () => {
  const task = groupTaskTurns(messages([assignment], [activity(2, 'thinking', { task: { ...descriptor, id: 'foreign', assignee: lead } })]))[0].tasks[0];
  assert.equal(task.title, undefined);
  assert.equal(task.assignee?.id, member.id);
  assert.equal(task.state, 'thinking');
});
