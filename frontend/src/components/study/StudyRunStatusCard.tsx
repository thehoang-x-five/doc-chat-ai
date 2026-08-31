import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BookOpenCheck, ExternalLink, Loader2, TriangleAlert } from 'lucide-react';
import { apiClient, type StudyToolCall, type StudyTransformationRun } from '@/lib/api';
import { useI18n } from '@/lib/i18n';

const ACTIVE_STATUSES = new Set<StudyTransformationRun['status']>(['QUEUED', 'RUNNING', 'RETRYING']);

function StudyRunItem({ call, compact }: { call: StudyToolCall; compact: boolean }) {
  const navigate = useNavigate();
  const { t } = useI18n();
  const initial = call.result || {};
  const runId = initial.run_id || '';
  const [run, setRun] = useState<StudyTransformationRun | null>(null);

  useEffect(() => {
    if (!runId) return;
    let disposed = false;
    let timer: number | undefined;

    const poll = async () => {
      try {
        const current = await apiClient.getStudyTransformationRun(runId);
        if (disposed) return;
        setRun(current);
        if (ACTIVE_STATUSES.has(current.status)) {
          timer = window.setTimeout(poll, 2000);
        }
      } catch {
        if (!disposed) timer = window.setTimeout(poll, 5000);
      }
    };

    void poll();
    return () => {
      disposed = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [runId]);

  const status = run?.status || initial.status || 'QUEUED';
  const stage = run?.stage || initial.stage || 'queued';
  const progress = run?.progress ?? initial.progress ?? 0;
  const title = run?.title || initial.title || t.transformations.learningResults;
  const artifactType = run?.artifactType || initial.artifact_type || 'summary';
  const target = initial.url || `/transformations?tab=${encodeURIComponent(artifactType)}&run=${encodeURIComponent(runId)}`;
  const active = ACTIVE_STATUSES.has(status);
  const failed = status === 'ERROR' || status === 'CANCELED';
  const stageLabel = failed
    ? (status === 'CANCELED' ? t.transformations.stages.canceled : t.transformations.stages.failed)
    : status === 'DONE'
      ? t.transformations.stages.completed
      : t.transformations.stages[stage as keyof typeof t.transformations.stages]
        || t.transformations.stages.processing;

  return (
    <div className={`mt-2 rounded-lg border p-2.5 ${failed ? 'border-destructive/30 bg-destructive/[0.04]' : 'border-primary/25 bg-primary/[0.04]'}`}>
      <div className="flex items-start gap-2.5">
        <div className={`mt-0.5 rounded-lg p-1.5 ${failed ? 'bg-destructive/10 text-destructive' : 'bg-primary/10 text-primary'}`}>
          {active
            ? <Loader2 className="h-4 w-4 animate-spin" />
            : failed
              ? <TriangleAlert className="h-4 w-4" />
              : <BookOpenCheck className="h-4 w-4" />}
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold">{title}</p>
          <p className="mt-0.5 text-xs text-muted-foreground">{stageLabel}</p>
          {active && (
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-primary/10">
              <div
                className="h-full rounded-full bg-primary transition-[width] duration-500"
                style={{ width: `${Math.max(4, Math.min(100, progress))}%` }}
              />
            </div>
          )}
        </div>
        <button
          type="button"
          onClick={() => navigate(target)}
          className={`inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border border-border bg-background font-semibold text-foreground transition hover:border-primary/30 hover:bg-muted ${compact ? 'h-8 w-8' : 'h-8 px-2.5 text-xs'}`}
          title={status === 'DONE' ? t.transformations.learnNow : t.transformations.studyRunCard.viewProgress}
          aria-label={status === 'DONE' ? t.transformations.learnNow : t.transformations.studyRunCard.viewProgress}
        >
          {status === 'DONE' ? <BookOpenCheck className="h-3.5 w-3.5" /> : <ExternalLink className="h-3.5 w-3.5" />}
          {!compact && (status === 'DONE' ? t.transformations.learnNow : t.transformations.studyRunCard.viewProgress)}
        </button>
      </div>
    </div>
  );
}

export function StudyRunStatusCard({ toolCalls, compact = false }: { toolCalls?: StudyToolCall[]; compact?: boolean }) {
  const calls = useMemo(
    () => (toolCalls || []).filter((call) => call?.tool === 'create_study_artifact' && call.result?.run_id),
    [toolCalls],
  );
  if (calls.length === 0) return null;
  return <div>{calls.map((call) => <StudyRunItem key={call.result!.run_id} call={call} compact={compact} />)}</div>;
}
