/** One request owner across Send/Edit/Stop in the main Chat and floating bubble. */
import type { AgentEventEnvelope, ChatStreamOptions } from './api';

export async function replayChatRunEvents(options: {
  runId: string; afterSequence: number; current: () => boolean;
  fetchEvents: (runId: string, after: number) => Promise<{ items: AgentEventEnvelope[]; next_sequence: number }>;
  onEvents: (events: AgentEventEnvelope[]) => void;
}): Promise<number> {
  let cursor = options.afterSequence;
  for (let page = 0; page < 6 && options.current(); page++) {
    const result = await options.fetchEvents(options.runId, cursor);
    if (!options.current()) break;
    if (result.items.some(event => event.run_id !== options.runId || !Number.isSafeInteger(event.sequence)
      || event.sequence < 1 || !event.event_id)) throw new Error('Invalid Chat event scope');
    const events = [...new Map(result.items.filter(event => event.sequence > cursor)
      .map(event => [event.event_id, event])).values()].sort((a, b) => a.sequence - b.sequence);
    if (!events.length) break;
    options.onEvents(events);
    cursor = events[events.length - 1].sequence;
    // Never trust next_sequence to skip events not actually delivered.
    if (result.items.length < 100) break;
  }
  return cursor;
}

export interface ChatTurn {
  conversationId: string;
  workspaceId: string;
  controller: AbortController;
  idempotencyKey: string;
  current: () => boolean;
  canFinalize: () => boolean;
  finish: () => boolean;
}
const turns = new Map<string, ChatTurn>();

export function beginChatTurn(options: {
  conversationId: string; workspaceId: string; current: () => boolean;
  transports: Map<string, AbortController>;
}): ChatTurn | null {
  if (!options.current()) return null;
  const previous = turns.get(options.conversationId);
  if (previous?.canFinalize() || options.transports.has(options.conversationId)) return null;
  const controller = new AbortController();
  const turn: ChatTurn = {
    conversationId: options.conversationId, workspaceId: options.workspaceId,
    controller, idempotencyKey: crypto.randomUUID(),
    current: () => options.current() && turns.get(options.conversationId) === turn
      && options.transports.get(options.conversationId) === controller && !controller.signal.aborted,
    canFinalize: () => options.current() && turns.get(options.conversationId) === turn
      && (!options.transports.has(options.conversationId) || options.transports.get(options.conversationId) === controller),
    finish: () => {
      const owned = turn.canFinalize();
      if (turns.get(options.conversationId) === turn) turns.delete(options.conversationId);
      if (options.transports.get(options.conversationId) === controller) options.transports.delete(options.conversationId);
      return owned;
    },
  };
  turns.set(options.conversationId, turn);
  options.transports.set(options.conversationId, controller);
  return turn;
}

interface ChatTransport {
  sendMessageStream: (conversation: string, content: string, options: ChatStreamOptions & { workspaceId: string }) => Promise<void>;
  editMessageStream: (conversation: string, message: string, content: string, options: ChatStreamOptions) => Promise<void>;
}

export async function executeChatTurn(turn: ChatTurn, transport: ChatTransport, content: string,
  options: ChatStreamOptions, editMessageId?: string): Promise<void> {
  if (!turn.current()) throw new DOMException('Chat turn no longer owned', 'AbortError');
  const guarded = { ...options, workspaceId: turn.workspaceId, idempotencyKey: turn.idempotencyKey,
    signal: turn.controller.signal };
  // Every event is fenced, including title/cache updates after Stop or logout.
  for (const [key, value] of Object.entries(guarded)) {
    if (key.startsWith('on') && typeof value === 'function') {
      Object.assign(guarded, { [key]: (...args: unknown[]) => { if (turn.current()) Reflect.apply(value, undefined, args); } });
    }
  }
  if (editMessageId) await transport.editMessageStream(turn.conversationId, editMessageId, content, guarded);
  else await transport.sendMessageStream(turn.conversationId, content, guarded);
}

export interface ControlledRun { id: string; status: string }
interface StopOptions {
  scope: string;
  conversationId: string;
  transport: AbortController | undefined;
  transports: Map<string, AbortController>;
  current: () => boolean;
  knownRunId?: string;
  discover: boolean;
  listRuns: (conversationId: string) => Promise<ControlledRun[]>;
  stopRun: (runId: string) => Promise<unknown>;
  onRuns?: (runs: ControlledRun[]) => void;
}
export type StopResult = 'stopped' | 'completed' | 'stale';
const pending = new Map<string, { transport: AbortController | undefined; result: Promise<StopResult> }>();
const active = new Set(['running', 'queued', 'resume_queued', 'waiting_human']);
const terminal = new Set(['completed', 'refused', 'failed', 'cancelled']);

export function stopChatTurn(options: StopOptions): Promise<StopResult> {
  const existing = pending.get(options.scope);
  if (existing && existing.transport === options.transport) return existing.result;
  const result = performStop(options);
  const record = { transport: options.transport, result };
  pending.set(options.scope, record);
  void result.finally(() => { if (pending.get(options.scope) === record) pending.delete(options.scope); }).catch(() => {});
  return result;
}

async function performStop(options: StopOptions): Promise<StopResult> {
  const owns = () => options.current() && options.transports.get(options.conversationId) === options.transport;
  if (!owns()) return 'stale';
  let runId = options.knownRunId;
  if (!runId && options.discover) {
    const runs = await options.listRuns(options.conversationId);
    if (!owns()) return 'stale';
    options.onRuns?.(runs);
    runId = runs.find(run => active.has(run.status))?.id;
  }
  let result: StopResult = 'stopped';
  if (runId) {
    try { await options.stopRun(runId); }
    catch (error) {
      if (!error || typeof error !== 'object' || !('status' in error) || error.status !== 409) throw error;
      const runs = await options.listRuns(options.conversationId);
      if (!owns()) return 'stale';
      if (!runs.some(run => run.id === runId && terminal.has(run.status))) throw error;
      options.onRuns?.(runs);
      result = 'completed';
    }
  }
  if (!owns()) return 'stale';
  options.transport?.abort();
  const replacement = options.transports.get(options.conversationId);
  if (replacement && replacement !== options.transport) return 'stale';
  if (options.transports.get(options.conversationId) === options.transport) options.transports.delete(options.conversationId);
  return result;
}
