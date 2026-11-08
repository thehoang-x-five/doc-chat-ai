import { useEffect, useMemo, useState } from 'react';
import { Check, Clock3, ExternalLink, X } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';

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
  const navigate = useNavigate();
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
      [/^Complete a short diagnostic quiz(?: for the requested topic)?$/i, 'Làm bài chẩn đoán ngắn'],
      [
        /^The estimate for (.+) is not reliable enough \((\d+)% from (\d+) observations\)\.$/i,
        'Ước tính về $1 chưa đủ tin cậy ($2% từ $3 lần quan sát).',
      ],
      [
        /^No reliable learner observations directly match the requested topic; diagnose before personalizing\.$/i,
        'Chưa có quan sát đáng tin cậy phù hợp trực tiếp với chủ đề; cần chẩn đoán trước khi cá nhân hóa.',
      ],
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
      if (action === 'approve' && primary.action_type === 'diagnostic_quiz' && approval.execution_job_id) {
        navigate(`/transformations?run=${encodeURIComponent(approval.execution_job_id)}`);
      }
    } catch {
      toast.error(t.chat.learningDecision.actionFailed);
    } finally {
      setSaving(false);
    }
  };

  const isDiagnostic = primary.action_type === 'diagnostic_quiz';

  return (
    <section className="mt-3 w-full min-w-0 break-words border-l-2 border-primary/40 pl-3 text-sm">
      <span className="text-xs font-medium text-muted-foreground">{t.chat.learningDecision.title}</span>
      <div className="mt-1 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <div className="min-w-0">
          <span className="font-medium text-foreground">
            {isDiagnostic ? t.chat.learningDecision.diagnosticAction : localizeLegacyText(primary.title)}
          </span>
          <span className="ml-2 inline-flex items-center gap-1 whitespace-nowrap text-xs text-muted-foreground">
            <Clock3 className="h-3.5 w-3.5" />
            {primary.estimated_minutes} {t.chat.learningDecision.minutes}
          </span>
        </div>
        {decision.approval_required && status === 'pending' && (
          <div className="flex shrink-0 items-center gap-2">
            <button
              type="button"
              disabled={!effectiveApprovalId || saving}
              onClick={() => void resolve('approve')}
              className="inline-flex h-8 items-center gap-1 rounded border border-primary/50 px-2.5 text-xs font-medium text-primary hover:bg-primary/10 disabled:opacity-50"
            >
              <Check className="h-3.5 w-3.5" />
              {isDiagnostic ? t.chat.learningDecision.startDiagnostic : t.common.confirm}
            </button>
            {!isDiagnostic && (
              <button
                type="button"
                disabled={!effectiveApprovalId || saving}
                onClick={() => void resolve('reject')}
                className="inline-flex h-8 items-center gap-1 rounded border border-border px-2.5 text-xs text-muted-foreground hover:text-foreground disabled:opacity-50"
              >
                <X className="h-3.5 w-3.5" />
                {t.common.cancel}
              </button>
            )}
          </div>
        )}
        {decision.approval_required && status !== 'pending' && (
          <div className="flex shrink-0 items-center gap-2 text-xs text-muted-foreground">
            <span>{status === 'approved'
              ? (executionJobId ? t.chat.learningDecision.taskCreated : t.chat.learningDecision.approved)
              : t.chat.learningDecision.rejected}</span>
            {status === 'approved' && executionJobId && (
              <a
                href={`/transformations?run=${encodeURIComponent(executionJobId)}`}
                className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                {t.chat.learningDecision.openTask}
              </a>
            )}
          </div>
        )}
      </div>
      {isDiagnostic && decision.profile_confidence === 0 && (
        <p className="mt-1 text-xs text-muted-foreground">{t.chat.learningDecision.insufficientProfile}</p>
      )}
      <details className="mt-1 text-xs text-muted-foreground">
        <summary className="w-fit cursor-pointer hover:text-foreground">{t.chat.learningDecision.reason}</summary>
        <p className="mt-1 leading-5">{localizeLegacyText(decision.rationale_summary)}</p>
        <p className="mt-1">
          {t.chat.learningDecision.decisionConfidence}: {Math.round(decision.confidence * 100)}/100
          {' · '}
          {t.chat.learningDecision.profileConfidence}: {Math.round(decision.profile_confidence * 100)}/100
        </p>
        {decision.alternatives.length > 0 && (
          <p className="mt-1">
            {t.chat.learningDecision.alternatives}:{' '}
            {decision.alternatives.map((item) => localizeLegacyText(item.title)).join(', ')}
          </p>
        )}
      </details>
    </section>
  );
}
