import type { AgentEventEnvelope } from './api';
import type { AgentIdentity } from './agentIdentity';

export interface ActiveAgent { actorRunId: string; author: AgentIdentity; state: 'thinking' | 'tool' }

export function activeGroupAgents(events: AgentEventEnvelope[], rootRunId?: string): ActiveAgent[] {
  if (!rootRunId) return [];
  const scoped = events.filter(event => event.run_id === rootRunId);
  if (scoped.some(event => event.event_type === 'completed' || event.event_type === 'failed')) return [];
  const actors = new Map<string, { sequence: number; value: ActiveAgent | null }>();
  for (const event of scoped) {
    if (event.event_type !== 'agent_activity' || event.payload.group !== true) continue;
    const { actor_run_id: id, author, state } = event.payload;
    if (typeof id !== 'string' || !author || typeof author !== 'object') continue;
    const identity = author as AgentIdentity;
    if (typeof identity.id !== 'string' || typeof identity.name !== 'string') continue;
    if ((actors.get(id)?.sequence ?? -1) >= event.sequence) continue;
    actors.set(id, { sequence: event.sequence, value: state === 'thinking' || state === 'tool'
      ? { actorRunId: id, author: identity, state } : null });
  }
  const distinct = new Map<string, ActiveAgent>();
  for (const { value } of actors.values()) if (value) distinct.set(value.author.id, value);
  return [...distinct.values()];
}
