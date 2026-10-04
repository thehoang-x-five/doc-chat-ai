import { useEffect, useMemo, useState } from 'react';
import { Brain, Check, Clock3, ExternalLink, ShieldAlert, X } from 'lucide-react';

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
  const { language, t } = useI18n();
  const [status, setStatus] = useState<'pending' | 'approved' | 'rejected'>(
    decision?.approval_required ? 'pending' : 'approved',
  );
  const [persistedApprovalId, setPersistedApprovalId] = useState<string>();
  const [executionJobId, setExecutionJobId] = useState<string>();
  const [saving, setSaving] = useState(false);
  const approvalId = useMemo(() => {
    const event = events.find((item) => item.event_type === 'approval_required');
    return typeof event?.payload?.approval_id === 'string' ? event.payload.approval_id : undefined;
  }, [events]);
  const effectiveApprovalId = approvalId || persistedApprovalId;

  useEffect(() => {
    setPersistedApprovalId(undefined);
    setExecutionJobId(undefined);
  }, [runId]);

  useEffect(() => {
    if (!decision?.approval_required) {
      setStatus('approved');
      setPersistedApprovalId(undefined);
      return;
    }

    const resolvedEvent = [...events].reverse().find((item) => {
      if (item.event_type !== 'approval_resolved') return false;
      return !approvalId || item.payload.approval_id === approvalId;
    });
    const resolvedStatus = resolvedEvent?.payload?.status;
    if (resolvedStatus === 'approved' || resolvedStatus === 'rejected') {
      setStatus(resolvedStatus);
      const jobId = resolvedEvent?.payload?.execution_job_id;
      setExecutionJobId(typeof jobId === 'string' ? jobId : undefined);
      return;
    }

    setStatus('pending');
    if (!runId) return;
    let active = true;
    void apiClient.getAgentRunApprovals(runId)
      .then((approvals) => {
        if (!active) return;
        const approval = approvalId
          ? approvals.find((item) => item.id === approvalId)
          : approvals.at(-1);
        if (approval) {
          setPersistedApprovalId(approval.id);
          setStatus(approval.status);
          setExecutionJobId(approval.execution_job_id);
        }
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [approvalId, decision?.approval_required, events, runId]);

  if (!decision) return null;
  const primary = decision.primary_action;
  const localizeLegacyText = (value: string) => {
    if (language !== 'vi') return value;

    const replacements: Array<[RegExp, string]> = [
      [/^Create a bounded study plan starting with (.+)$/i, 'Tạo kế hoạch học có giới hạn, bắt đầu từ $1'],
      [/^Review (.+)$/i, 'Ôn lại $1'],
      [/^Practice (.+)$/i, 'Luyện tập $1'],
      [/^Create flashcards for (.+)$/i, 'Tạo flashcard cho $1'],
      [/^Diagnose current understanding of (.+)$/i, 'Chẩn đoán mức độ hiểu hiện tại về $1'],
      [/^Complete a short diagnostic quiz$/i, 'Hoàn thành bài chẩn đoán ngắn'],
      [
        /^Mastery (\d+)%; estimate confidence (\d+)%; based on (\d+) observation\(s\)\.$/i,
        'Mức độ thành thạo ước tính $1%; độ tin cậy hồ sơ $2%; dựa trên $3 lần quan sát.',
      ],
    ];

    for (const [pattern, replacement] of replacements) {
      if (pattern.test(value)) return value.replace(pattern, replacement);
    }
    return value;
  };
  const resolve = async (action: 'approve' | 'reject') => {
    if (!runId || !effectiveApprovalId || saving) return;
    setSaving(true);
    try {
      const approval = await apiClient.resolveAgentApproval(runId, effectiveApprovalId, action);
      setStatus(approval.status);
      setExecutionJobId(approval.execution_job_id);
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
          <div className="mt-1 text-foreground/90">{localizeLegacyText(primary.title)}</div>
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
            <span className="inline-flex items-center gap-1">
              <Clock3 className="h-3.5 w-3.5" />
              {primary.estimated_minutes} {t.chat.learningDecision.minutes}
            </span>
            <span>{t.chat.learningDecision.decisionConfidence}: {Math.round(decision.confidence * 100)}%</span>
            <span>{t.chat.learningDecision.profileConfidence}: {Math.round(decision.profile_confidence * 100)}%</span>
          </div>
          <p className="mt-2 text-xs leading-5 text-muted-foreground">
            {localizeLegacyText(decision.rationale_summary)}
          </p>
          {decision.alternatives.length > 0 && (
            <p className="mt-1 text-xs text-muted-foreground">
              {t.chat.learningDecision.alternatives}:{' '}
              {decision.alternatives.map((item) => localizeLegacyText(item.title)).join(', ')}
            </p>
          )}
          {decision.approval_required && (
            <div className="mt-2 flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-amber-500" />
              {status === 'pending' ? (
                <>
                  <button
                    type="button"
                    disabled={!effectiveApprovalId || saving}
                    onClick={() => void resolve('approve')}
                    className="inline-flex h-8 items-center gap-1 rounded border border-primary/50 px-2.5 text-xs font-medium text-primary hover:bg-primary/10 disabled:opacity-50"
                  >
                    <Check className="h-3.5 w-3.5" />
                    {t.common.confirm}
                  </button>
                  <button
                    type="button"
                    disabled={!effectiveApprovalId || saving}
                    onClick={() => void resolve('reject')}
                    className="inline-flex h-8 items-center gap-1 rounded border border-border px-2.5 text-xs text-muted-foreground hover:text-foreground disabled:opacity-50"
                  >
                    <X className="h-3.5 w-3.5" />
                    {t.common.cancel}
                  </button>
                </>
              ) : (
                <>
                  <span className="text-xs text-muted-foreground">
                    {status === 'approved'
                      ? (executionJobId
                          ? t.chat.learningDecision.taskCreated
                          : t.chat.learningDecision.approved)
                      : t.chat.learningDecision.rejected}
                  </span>
                  {status === 'approved' && executionJobId && (
                    <a
                      href={`/transformations?run=${encodeURIComponent(executionJobId)}`}
                      className="inline-flex h-8 items-center gap-1 text-xs font-medium text-primary hover:underline"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                      {t.chat.learningDecision.openTask}
                    </a>
                  )}
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
