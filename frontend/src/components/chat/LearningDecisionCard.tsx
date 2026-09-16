import { useMemo, useState } from 'react';
import { Brain, Check, Clock3, ShieldAlert, X } from 'lucide-react';

import {
  apiClient,
  type AgentEventEnvelope,
  type LearningDecision,
} from '@/lib/api';
import { useI18n } from '@/lib/i18n';

interface LearningDecisionCardProps {
  runId?: string;
  decision?: LearningDecision;
  events?: AgentEventEnvelope[];
}

export function LearningDecisionCard({ runId, decision, events = [] }: LearningDecisionCardProps) {
  const { t } = useI18n();
  const [status, setStatus] = useState<'pending' | 'approved' | 'rejected'>(
    decision?.approval_required ? 'pending' : 'approved',
  );
  const [saving, setSaving] = useState(false);
  const approvalId = useMemo(() => {
    const event = events.find((item) => item.event_type === 'approval_required');
    return typeof event?.payload?.approval_id === 'string' ? event.payload.approval_id : undefined;
  }, [events]);

  if (!decision) return null;
  const primary = decision.primary_action;
  const resolve = async (action: 'approve' | 'reject') => {
    if (!runId || !approvalId || saving) return;
    setSaving(true);
    try {
      const approval = await apiClient.resolveAgentApproval(runId, approvalId, action);
      setStatus(approval.status);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="mt-3 border-t border-border/70 pt-3 text-sm">
      <div className="flex items-start gap-2">
        <Brain className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
        <div className="min-w-0 flex-1">
          <div className="font-medium text-foreground">{t.chat.learningDecision.title}</div>
          <div className="mt-1 text-foreground/90">{primary.title}</div>
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
            <span className="inline-flex items-center gap-1">
              <Clock3 className="h-3.5 w-3.5" />
              {primary.estimated_minutes} {t.chat.learningDecision.minutes}
            </span>
            <span>{t.chat.learningDecision.confidence}: {Math.round(decision.confidence * 100)}%</span>
          </div>
          <p className="mt-2 text-xs leading-5 text-muted-foreground">{decision.rationale_summary}</p>
          {decision.alternatives.length > 0 && (
            <p className="mt-1 text-xs text-muted-foreground">
              {t.chat.learningDecision.alternatives}: {decision.alternatives.map((item) => item.title).join(', ')}
            </p>
          )}
          {decision.approval_required && (
            <div className="mt-2 flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-amber-500" />
              {status === 'pending' ? (
                <>
                  <button
                    type="button"
                    disabled={!approvalId || saving}
                    onClick={() => void resolve('approve')}
                    className="inline-flex h-8 items-center gap-1 rounded border border-primary/50 px-2.5 text-xs font-medium text-primary hover:bg-primary/10 disabled:opacity-50"
                  >
                    <Check className="h-3.5 w-3.5" />
                    {t.common.confirm}
                  </button>
                  <button
                    type="button"
                    disabled={!approvalId || saving}
                    onClick={() => void resolve('reject')}
                    className="inline-flex h-8 items-center gap-1 rounded border border-border px-2.5 text-xs text-muted-foreground hover:text-foreground disabled:opacity-50"
                  >
                    <X className="h-3.5 w-3.5" />
                    {t.common.cancel}
                  </button>
                </>
              ) : (
                <span className="text-xs text-muted-foreground">
                  {status === 'approved'
                    ? t.chat.learningDecision.approved
                    : t.chat.learningDecision.rejected}
                </span>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
