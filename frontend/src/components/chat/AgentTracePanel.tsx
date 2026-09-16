import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Brain,
  ChevronDown,
  ChevronRight,
  CircleCheck,
  CircleAlert,
  CircleX,
  Loader2,
  RefreshCw,
  Search,
  ShieldCheck,
  Workflow,
} from 'lucide-react';

import { apiClient, type AgentEventEnvelope } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { cn } from '@/lib/utils';

interface AgentTracePanelProps {
  runId?: string;
  status?: string;
  events?: AgentEventEnvelope[];
}

const iconFor = (type: string) => {
  if (type === 'evidence_found') return Search;
  if (type === 'verification') return ShieldCheck;
  if (type === 'learning_decision') return Brain;
  if (type === 'approval_required') return CircleAlert;
  if (type === 'completed') return CircleCheck;
  if (type === 'failed') return CircleX;
  return Workflow;
};

export function AgentTracePanel({ runId, status, events = [] }: AgentTracePanelProps) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [persistedEvents, setPersistedEvents] = useState<AgentEventEnvelope[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const attemptedRunId = useRef<string | undefined>(undefined);

  useEffect(() => {
    attemptedRunId.current = undefined;
    setPersistedEvents([]);
    setLoadFailed(false);
  }, [runId]);

  useEffect(() => {
    if (!open || !runId || attemptedRunId.current === runId) return;
    let active = true;
    attemptedRunId.current = runId;
    setLoading(true);
    setLoadFailed(false);
    void apiClient.getAgentRunEvents(runId)
      .then(({ items }) => {
        if (active) setPersistedEvents(items);
      })
      .catch(() => {
        if (active) setLoadFailed(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [loadAttempt, open, runId]);

  const ordered = useMemo(() => {
    const deduplicated = new Map<string, AgentEventEnvelope>();
    for (const event of [...persistedEvents, ...events]) {
      deduplicated.set(event.event_id || `${event.run_id}:${event.sequence}`, event);
    }
    return [...deduplicated.values()].sort((a, b) => a.sequence - b.sequence);
  }, [events, persistedEvents]);

  if (!runId && ordered.length === 0) return null;

  const latest = ordered.at(-1);
  const visibleStatus = status || latest?.event_type || 'running';
  const statusLabel = t.chat.agentTrace.status[visibleStatus as keyof typeof t.chat.agentTrace.status]
    || visibleStatus;

  return (
    <div className="mt-2 border-t border-border/70 pt-2">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        className="flex w-full items-center gap-2 text-xs text-muted-foreground transition hover:text-foreground"
        aria-expanded={open}
      >
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
        <Workflow className="h-3.5 w-3.5 text-primary" />
        <span>{t.chat.agentTrace.title}</span>
        <span className={cn(
          'ml-auto',
          visibleStatus === 'failed' || visibleStatus === 'refused' || visibleStatus === 'cancelled'
            ? 'text-destructive'
            : 'text-emerald-600 dark:text-emerald-400',
        )}>
          {statusLabel}
        </span>
      </button>

      {open && (
        <div className="mt-2 space-y-1.5 pl-1">
          {loading && (
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              {t.chat.agentTrace.loading}
            </div>
          )}
          {loadFailed && (
            <div className="flex items-center gap-2 text-xs text-destructive">
              <span>{t.chat.agentTrace.loadFailed}</span>
              <button
                type="button"
                className="inline-flex h-6 w-6 items-center justify-center rounded border border-border text-muted-foreground hover:text-foreground"
                title={t.chat.agentTrace.retry}
                aria-label={t.chat.agentTrace.retry}
                onClick={() => {
                  attemptedRunId.current = undefined;
                  setLoadAttempt((value) => value + 1);
                }}
              >
                <RefreshCw className="h-3.5 w-3.5" />
              </button>
            </div>
          )}
          {ordered.map((event) => {
            const Icon = iconFor(event.event_type);
            const label = t.chat.agentTrace.events[event.event_type as keyof typeof t.chat.agentTrace.events]
              || event.event_type;
            const payload = event.payload || {};
            const detail = payload.objective
              || payload.summary
              || (payload.count != null ? `${payload.count} ${t.chat.agentTrace.evidence}` : '')
              || payload.answer_summary
              || payload.error_code;
            return (
              <div key={event.event_id || event.sequence} className="flex min-w-0 items-start gap-2 text-xs">
                <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-muted-foreground" />
                <div className="min-w-0">
                  <div className="text-foreground/90">{label}</div>
                  {detail != null && detail !== '' && (
                    <div className="line-clamp-2 text-muted-foreground">{String(detail)}</div>
                  )}
                </div>
              </div>
            );
          })}
          {runId && (
            <div className="truncate pt-1 text-[11px] text-muted-foreground">
              {t.chat.agentTrace.runId}: {runId}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
