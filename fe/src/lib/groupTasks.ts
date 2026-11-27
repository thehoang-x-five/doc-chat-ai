import type { ChatRuntimeMetadata, TeamTaskMetadata } from './api';
import type { AgentIdentity } from './agentIdentity';

export type TeamExchange = NonNullable<ChatRuntimeMetadata['collaboration']>[number];
export type TaskState = 'queued' | 'claimed' | 'thinking' | 'tool' | 'waiting_peer' | 'waiting_human' | 'completed' | 'failed' | 'cancelled' | 'blocked' | 'deferred' | 'not_recorded';
export interface TaskMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  status?: 'pending' | 'saved' | 'error' | 'cancelled';
  isLocalStreaming?: boolean;
  messageMetadata?: ChatRuntimeMetadata;
}
export interface TeamTask {
  id: string;
  assignment: TeamExchange;
  assignee?: AgentIdentity;
  actorRunId?: string;
  state: TaskState;
  title?: string;
  expectedOutput?: string;
  dependsOn: string[];
  reason?: string;
  activities: Array<{ id: string; state: TaskState; tool?: string; occurredAt?: string; ongoing: boolean }>;
  replies: TeamExchange[];
  messages: TeamExchange[];
}
export interface TeamTurn {
  id: string;
  runId?: string;
  goal: string;
  lead?: AgentIdentity;
  state: TaskState;
  answer: string;
  tasks: TeamTask[];
}

function identity(value: unknown): AgentIdentity | undefined {
  if (!value || typeof value !== 'object') return;
  const item = value as AgentIdentity;
  return typeof item.id === 'string' && typeof item.name === 'string' ? item : undefined;
}

export function replyRecipient(exchange: TeamExchange, exchanges: TeamExchange[]): AgentIdentity | undefined {
  const request = exchanges.find(item => item.id === exchange.reply_to && item.kind === 'request');
  const id = exchange.recipient_id || request?.author.id;
  if (identity(exchange.recipient)?.id === id) return exchange.recipient;
  return [request?.author, ...exchanges.map(item => item.author)].find(item => item?.id === id);
}

const activityStates = new Set<TaskState>(['queued', 'claimed', 'thinking', 'tool', 'waiting_peer', 'waiting_human', 'completed', 'failed', 'cancelled', 'blocked', 'deferred']);
const activeStates = new Set<TaskState>(['queued', 'claimed', 'thinking', 'tool', 'waiting_peer']);
function taskMetadata(value: unknown, taskId: string): TeamTaskMetadata | undefined {
  if (!value || typeof value !== 'object') return;
  const item = value as TeamTaskMetadata;
  if (item.id !== taskId || typeof item.title !== 'string' || typeof item.expected_output !== 'string' ||
      !Array.isArray(item.depends_on) || !item.depends_on.every(key => typeof key === 'string')) return;
  return item;
}

// Project only the room's already-authorized public messages/events. No private run state fetch.
export function groupTaskTurns(messages: TaskMessage[], participants: AgentIdentity[] = [], coordinator?: AgentIdentity): TeamTurn[] {
  const turns: TeamTurn[] = [];
  let goal = '';
  for (const message of messages) {
    if (message.role === 'user') { goal = message.content; continue; }
    const meta = message.messageMetadata || {};
    const pendingGroup = coordinator && (message.isLocalStreaming || message.status === 'pending');
    if (!meta.group_coordinator && !meta.group_revision && !meta.collaboration?.length && !pendingGroup &&
        !meta.agent_trace?.some(event => event.event_type === 'agent_activity' && event.payload.group === true)) continue;
    const events = (meta.agent_trace || []).filter(event => !event.run_id || event.run_id === meta.agent_run_id)
      .filter((event, index, rows) => rows.findIndex(item => item.event_id === event.event_id) === index)
      .sort((a, b) => a.sequence - b.sequence);
    const exchanges = new Map<string, TeamExchange>();
    for (const row of meta.collaboration || []) if (row?.id && identity(row.author)) exchanges.set(row.id, row);
    for (const event of events) {
      const row = event.payload as unknown as TeamExchange;
      if (event.event_type === 'agent_message' && row.id && identity(row.author) && !exchanges.has(row.id)) exchanges.set(row.id, row);
    }
    const rows = [...exchanges.values()].sort((a, b) => a.sequence - b.sequence);
    const people = [...participants, ...rows.map(row => row.author), ...events.flatMap(event => identity(event.payload.author) ? [identity(event.payload.author)!] : [])];
    let state: TaskState = message.isLocalStreaming || message.status === 'pending' ? 'thinking' : 'not_recorded';
    const terminal = [...events].reverse().find(event => event.event_type === 'completed' || event.event_type === 'failed');
    if (meta.agent_status === 'completed' || terminal?.event_type === 'completed') state = 'completed';
    const contract = meta.run_contract;
    if (contract && typeof contract === 'object' && 'schema_version' in contract && contract.schema_version === 'public-run:v1'
        && 'outcome' in contract && contract.outcome === 'budget_handoff'
        && 'terminal' in contract && contract.terminal === true && state === 'completed') state = 'deferred';
    if (meta.agent_status === 'waiting_human') state = 'waiting_human';
    if (meta.agent_status === 'failed' || terminal?.event_type === 'failed' || message.status === 'error') state = 'failed';
    if (message.status === 'cancelled') state = 'cancelled';
    const tasks = rows.filter(row => row.kind === 'request' && (row.recipient_id || taskMetadata(row.task, row.id))).map(assignment => {
      const updates = events.filter(event => event.event_type === 'agent_activity' && event.payload.task_id === assignment.id);
      const details = [...updates].reverse().map(event => taskMetadata(event.payload.task, assignment.id)).find(Boolean) || taskMetadata(assignment.task, assignment.id);
      const assignee = identity(details?.assignee) || replyRecipient(assignment, rows) || people.find(person => person.id === assignment.recipient_id);
      const replies = rows.filter(row => row.reply_to === assignment.id && row.author.id === assignee?.id && ['response', 'question', 'file'].includes(row.kind));
      const actorRunId = replies.find(row => row.actor_run_id)?.actor_run_id;
      // Old activity receipts lacked task_id; associate only through an exact child run, never author alone.
      const activities = events.filter(event => event.event_type === 'agent_activity' && (identity(event.payload.author)?.id === assignee?.id || taskMetadata(event.payload.task, assignment.id)) &&
        (event.payload.task_id === assignment.id || (actorRunId && event.payload.actor_run_id === actorRunId)))
        .filter(event => activityStates.has(event.payload.state as TaskState));
      const latest = activities[activities.length - 1];
      const answer = [...replies].reverse().find(row => row.kind === 'response' || row.kind === 'question');
      let taskState: TaskState = latest ? latest.payload.state as TaskState : details?.state === 'running' ? 'thinking' : activityStates.has(details?.state as TaskState) ? details!.state as TaskState : 'queued';
      // Completion requires a public work product, not merely finishing the actor's internal loop.
      if (taskState === 'completed' && !answer) taskState = 'not_recorded';
      if (answer) taskState = answer.kind === 'question' ? 'waiting_human' : 'completed';
      else if (state === 'failed' || state === 'cancelled') taskState = state;
      else if (state === 'deferred' && activeStates.has(taskState)) taskState = 'deferred';
      else if (state === 'completed' && activeStates.has(taskState)) taskState = 'not_recorded';
      return { id: assignment.id, assignment, assignee, title: details?.title, expectedOutput: details?.expected_output,
        dependsOn: details?.depends_on || [], reason: details?.reason || undefined,
        actorRunId: actorRunId || (typeof latest?.payload.actor_run_id === 'string' ? latest.payload.actor_run_id : undefined), state: taskState, replies,
        messages: rows.filter(row => row.kind === 'message' && row.reply_to === assignment.id),
        activities: activities.map((event, index) => ({ id: event.event_id, state: event.payload.state as TaskState,
          ongoing: index === activities.length - 1 && activeStates.has(taskState) && activeStates.has(state),
          occurredAt: event.occurred_at || undefined,
          tool: typeof event.payload.tool === 'string' ? event.payload.tool : undefined })) } satisfies TeamTask;
    });
    turns.push({ id: message.id, runId: meta.agent_run_id, goal, lead: meta.group_coordinator || coordinator,
      state, answer: state === 'completed' || state === 'deferred' ? message.content : '', tasks });
  }
  return turns.reverse();
}
