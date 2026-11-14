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
import { isResourceUnavailable } from '@/lib/resourceAccess';

interface AgentTracePanelProps {
  runId?: string;
  status?: string;
  events?: AgentEventEnvelope[];
}

interface AgentStepLabels {
  collectEvidence: string;
  decideLearningAction: string;
  draftAnswer: string;
  verifyClaims: string;
  retrieveMore: string;
  reviseAnswer: string;
  applyCriticRevision: string;
  verifyAgain: string;
  processEvidence: string;
  coordinateResponse: string;
  analyzeLearning: string;
  verifyResult: string;
  processRequest: string;
}

const labelForStep = (payload: Record<string, unknown>, labels: AgentStepLabels) => {
  const stepKey = typeof payload.step_key === 'string' ? payload.step_key.toLowerCase() : '';

  if (stepKey === 'collect_evidence') return labels.collectEvidence;
  if (stepKey === 'decide_learning_action') return labels.decideLearningAction;
  if (stepKey === 'draft_answer') return labels.draftAnswer;
  if (stepKey === 'verify_claims') return labels.verifyClaims;
  if (stepKey.startsWith('retrieve_more_')) return labels.retrieveMore;
  if (stepKey.startsWith('revise_answer_')) return labels.reviseAnswer;
  if (stepKey.startsWith('apply_critic_revision_')) return labels.applyCriticRevision;
  if (stepKey.startsWith('verify_revision_') || stepKey.startsWith('verify_claims_')) {
    return labels.verifyAgain;
  }

  const agent = typeof payload.agent === 'string' ? payload.agent : '';
  if (agent === 'MultimodalEvidenceAgent') return labels.processEvidence;
  if (agent === 'LearningDecisionAgent') return labels.analyzeLearning;
  if (agent === 'CoordinatorAgent') return labels.coordinateResponse;
  if (agent === 'CriticVerificationAgent') return labels.verifyResult;
  return labels.processRequest;
};

const iconFor = (type: string, payload: Record<string, unknown> = {}) => {
  if (['completed', 'failed'].includes(type) && payload.status === 'refused') return CircleAlert;
  if (['completed', 'failed'].includes(type) && payload.status === 'cancelled') return CircleX;
  if (type === 'evidence_found') return Search;
  if (type === 'verification') return ShieldCheck;
  if (type === 'learning_decision') return Brain;
  if (type === 'approval_required') return CircleAlert;
  if (type === 'approval_resolved') return CircleCheck;
  if (type === 'completed') return CircleCheck;
  if (type === 'failed') return CircleX;
  if (type === 'resume_queued' || type === 'run_resumed') return RefreshCw;
  if (type === 'step_started') {
    const stepKey = typeof payload.step_key === 'string' ? payload.step_key.toLowerCase() : '';
    const agent = typeof payload.agent === 'string' ? payload.agent : '';
    if (stepKey.includes('evidence') || stepKey.startsWith('retrieve_more_') || agent === 'MultimodalEvidenceAgent') {
      return Search;
    }
    if (stepKey === 'decide_learning_action' || agent === 'LearningDecisionAgent') return Brain;
    if (stepKey.startsWith('verify_') || agent === 'CriticVerificationAgent') return ShieldCheck;
  }
  return Workflow;
};

export function AgentTracePanel({ runId, status, events = [] }: AgentTracePanelProps) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [persistedEvents, setPersistedEvents] = useState<AgentEventEnvelope[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const cursor = useRef(0);
  const receivedTerminal = useRef(false);

  useEffect(() => {
    cursor.current = 0;
    receivedTerminal.current = false;
    setPersistedEvents([]);
    setLoadFailed(false);
  }, [runId]);

  useEffect(() => {
    if (!open || !runId) return;
    let active = true;
    let fetching = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const load = async () => {
      if (!active || fetching || document.hidden) return;
      fetching = true;
      setLoading(true);
      setLoadFailed(false);
      let morePages = false;
      try {
        // Drain every page in order; cursor advances only after an accepted page.
        // A bounded pass avoids monopolizing the browser on a large old trace.
        for (let page = 0; page < 10; page++) {
          morePages = false;
          const { items, next_sequence } = await apiClient.getAgentRunEvents(runId, cursor.current);
          if (!active) return;
          setPersistedEvents(previous => [...previous, ...items]);
          const advanced = next_sequence > cursor.current;
          cursor.current = Math.max(cursor.current, next_sequence);
          if (items.some(event => event.event_type === 'completed' || event.event_type === 'failed')) receivedTerminal.current = true;
          morePages = items.length === 100 && advanced;
          if (!morePages) break;
        }
      } catch (error) {
        if (!active) return;
        setLoadFailed(true);
        if (isResourceUnavailable(error)) {
          setPersistedEvents([]);
          cursor.current = 0;
          receivedTerminal.current = true;
        }
      } finally {
        fetching = false;
        if (active) {
          setLoading(false);
          // A terminal run can still have unread pages after this bounded pass.
          if (!receivedTerminal.current && (morePages || !['completed', 'refused', 'failed', 'cancelled'].includes(status || ''))) timer = setTimeout(() => { void load(); }, 2000);
        }
      }
    };
    const visible = () => { if (!document.hidden) { clearTimeout(timer); void load(); } };
    void load();
    document.addEventListener('visibilitychange', visible);
    return () => {
      active = false;
      clearTimeout(timer);
      document.removeEventListener('visibilitychange', visible);
    };
  }, [loadAttempt, open, runId, status]);

  const ordered = useMemo(() => {
    const deduplicated = new Map<string, AgentEventEnvelope>();
    for (const event of [...persistedEvents, ...events]) {
      deduplicated.set(event.event_id || `${event.run_id}:${event.sequence}`, event);
    }
    return [...deduplicated.values()].sort((a, b) => a.sequence - b.sequence);
  }, [events, persistedEvents]);

  if (!runId && ordered.length === 0) return null;

  const latest = ordered.at(-1);
  const terminalPayloadStatus = latest
    && ['completed', 'failed'].includes(latest.event_type)
    && typeof latest.payload?.status === 'string'
    ? latest.payload.status
    : undefined;
  const visibleStatus = terminalPayloadStatus || status || latest?.event_type || 'running';
  const statusLabel = t.chat.agentTrace.status[visibleStatus as keyof typeof t.chat.agentTrace.status]
    || visibleStatus;

  return (
    <div data-agent-trace className="mt-2 border-t border-border/70 pt-2">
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
                  receivedTerminal.current = false;
                  setLoadAttempt((value) => value + 1);
                }}
              >
                <RefreshCw className="h-3.5 w-3.5" />
              </button>
            </div>
          )}
          {ordered.map((event) => {
            const payload = event.payload || {};
            const Icon = iconFor(event.event_type, payload);
            const terminalStatus = ['completed', 'failed'].includes(event.event_type)
              && typeof payload.status === 'string'
              ? payload.status
              : undefined;
            const label = terminalStatus === 'refused'
              ? t.chat.agentTrace.events.refused
              : terminalStatus === 'cancelled'
                ? t.chat.agentTrace.events.cancelled
                : event.event_type === 'step_started'
              ? labelForStep(payload, t.chat.agentTrace.steps)
              : t.chat.agentTrace.events[event.event_type as keyof typeof t.chat.agentTrace.events]
                || event.event_type;
            // Event payloads may contain generated Markdown, internal codes, or the
            // complete answer. Keep the product trace concise and expose only
            // structured, user-facing metadata here.
            const detail = event.event_type === 'evidence_found' && payload.count != null
              ? `${payload.count} ${t.chat.agentTrace.evidence}`
              : '';
            return (
              <div key={event.event_id || event.sequence} data-agent-trace-sequence={event.sequence} className="flex min-w-0 items-start gap-2 text-xs">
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
        </div>
      )}
    </div>
  );
}
