import { useEffect, useState } from 'react';
import { apiClient, type AgentEventEnvelope } from '@/lib/api';
import { activeGroupAgents } from '@/lib/agentActivity';
import { isResourceUnavailable } from '@/lib/resourceAccess';
import { AgentAvatar } from './AgentAvatar';

export function GroupThinking({ events, runId, vi, poll = false }: { events: AgentEventEnvelope[]; runId?: string; vi: boolean; poll?: boolean }) {
  const [remote, setRemote] = useState<AgentEventEnvelope[]>([]);
  useEffect(() => {
    setRemote([]);
    if (!poll || !runId) return;
    let active = true, busy = false, cursor = 0, rows: AgentEventEnvelope[] = [];
    let timer: ReturnType<typeof setTimeout> | undefined;
    const load = async () => {
      if (!active || busy || document.hidden) return;
      busy = true;
      try {
        let more = false;
        for (let page = 0; page < 10; page++) {
          const result = await apiClient.getAgentRunEvents(runId, cursor);
          if (!active) return;
          rows = [...rows, ...result.items];
          more = result.items.length === 100 && result.next_sequence > cursor;
          cursor = Math.max(cursor, result.next_sequence);
          if (!more) break;
        }
        // Never show an intermediate replay page as current activity.
        if (!more) setRemote(rows);
        if (!rows.some(item => item.event_type === 'completed' || item.event_type === 'failed')) timer = setTimeout(() => { void load(); }, more ? 100 : 2000);
      } catch (error) {
        if (active) { setRemote([]); if (!isResourceUnavailable(error)) timer = setTimeout(() => { void load(); }, 5000); }
      } finally { busy = false; }
    };
    const visible = () => { clearTimeout(timer); void load(); };
    void load();
    document.addEventListener('visibilitychange', visible);
    return () => { active = false; clearTimeout(timer); document.removeEventListener('visibilitychange', visible); };
  }, [poll, runId]);
  const active = activeGroupAgents([...remote, ...events], runId);
  if (!active.length) return null;
  return <div data-group-thinking data-active-count={active.length} className="flex min-w-0 items-center gap-2 py-2 text-xs text-muted-foreground" role="status" aria-live="polite">
    <div className="flex shrink-0 -space-x-1.5" aria-hidden="true">{active.slice(0, 3).map(item => <span key={item.author.id} className="rounded-full ring-2 ring-background"><AgentAvatar agent={item.author} size={22} /></span>)}</div>
    <span className="min-w-0 truncate" title={active.map(item => item.author.name).join(', ')}>{active.length} {vi ? 'người đang suy nghĩ' : active.length === 1 ? 'person is thinking' : 'people are thinking'}<span className="motion-safe:animate-pulse" aria-hidden="true">...</span></span>
  </div>;
}
