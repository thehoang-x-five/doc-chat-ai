/**
 * Memory Management Page - approved memory, study notes, and review queue.
 */
import { useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useOutletContext } from 'react-router-dom';
import {
  AlertCircle,
  BookOpen,
  Brain,
  Check,
  Loader2,
  MessageSquareMore,
  RefreshCw,
  Star,
  Trash2,
} from 'lucide-react';
import type { AppOutletContext } from '@/App';
import { FactManagementPanel } from '@/components/memori/FactManagementPanel';
import { KnowledgeGraphView } from '@/components/memori/KnowledgeGraphView';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { apiClient } from '@/lib/api';
import { useAuthStore } from '@/lib/authStore';
import { useI18n } from '@/lib/i18n';
import type { MemoryType, PendingMemoryFact } from '@/types/memori';

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';
const REVIEW_QUERY_KEY = 'pending-memory-facts';

export default function MemoryManagement() {
  const { t } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const { user } = useAuthStore();
  const queryClient = useQueryClient();
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [memoryVersion, setMemoryVersion] = useState(0);
  const [reviewOpen, setReviewOpen] = useState(false);
  const [reviewBusyKey, setReviewBusyKey] = useState<string | null>(null);
  const [importanceDrafts, setImportanceDrafts] = useState<Record<number, number>>({});
  const [memoryFilter, setMemoryFilter] = useState<MemoryType>(() => (
    sessionStorage.getItem('memory-management-filter') === 'study' ? 'study' : 'memory'
  ));

  useEffect(() => {
    sessionStorage.setItem('memory-management-filter', memoryFilter);
  }, [memoryFilter]);

  useEffect(() => {
    apiClient.getWorkspaces().then((workspaces) => {
      if (workspaces.length === 0) return;
      const savedId = localStorage.getItem('currentWorkspaceId');
      const selectedWorkspace = workspaces.find((workspace) => workspace.id === savedId) || workspaces[0];
      setWorkspaceId(selectedWorkspace.id);
      localStorage.setItem('currentWorkspaceId', selectedWorkspace.id);
    }).catch(console.error);
  }, []);

  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const nextWorkspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId');
      if (!nextWorkspaceId || nextWorkspaceId === workspaceId) return;
      setWorkspaceId(nextWorkspaceId);
      setMemoryVersion((version) => version + 1);
      setImportanceDrafts({});
      setReviewOpen(false);
    };

    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, [workspaceId]);

  const entityId = user?.id || '';
  const pendingQuery = useQuery({
    queryKey: [REVIEW_QUERY_KEY, workspaceId, entityId],
    queryFn: () => apiClient.listPendingMemoryFacts({
      workspaceId: workspaceId || '',
      entityId,
      limit: 100,
    }),
    enabled: Boolean(workspaceId && entityId),
    refetchInterval: 10_000,
  });
  const pendingFacts = pendingQuery.data || [];

  const reviewCandidate = async (candidate: PendingMemoryFact, approve: boolean) => {
    if (!workspaceId || !entityId) return;
    setReviewBusyKey(`${approve ? 'approve' : 'reject'}-${candidate.id}`);
    try {
      if (approve) {
        await apiClient.approvePendingMemoryFact({
          workspaceId,
          entityId,
          candidateId: candidate.id,
          importanceScore: importanceDrafts[candidate.id] ?? candidate.importanceScore,
        });
      } else {
        await apiClient.rejectPendingMemoryFact({ workspaceId, entityId, candidateId: candidate.id });
      }
      queryClient.setQueryData<PendingMemoryFact[]>(
        [REVIEW_QUERY_KEY, workspaceId, entityId],
        (current = []) => current.filter((item) => item.id !== candidate.id),
      );
      setImportanceDrafts((current) => {
        const next = { ...current };
        delete next[candidate.id];
        return next;
      });
      if (approve) setMemoryVersion((version) => version + 1);
      pushToast({ type: 'success', message: approve ? t.memory.pendingApproved : t.memory.pendingRejected });
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : t.memory.pendingActionFailed,
      });
    } finally {
      setReviewBusyKey(null);
    }
  };

  const tabs: Array<{ value: MemoryType; label: string; icon: typeof Brain }> = [
    { value: 'memory', label: t.memory.longTermMemory, icon: Brain },
    { value: 'study', label: t.memory.studyNote, icon: BookOpen },
  ];

  return (
    <div className="flex h-[calc(100vh-88px)] min-h-0 flex-col gap-2 overflow-y-auto lg:overflow-hidden">
      <header className="flex shrink-0 flex-col gap-2 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-xl font-bold">{t.memory.management}</h1>
          <p className="text-xs text-muted-foreground">{t.memory.subtitle}</p>
        </div>

        <div className="flex w-full items-center gap-2 lg:w-auto">
          <PendingMemoryPopover
            open={reviewOpen}
            loading={pendingQuery.isLoading || pendingQuery.isFetching}
            error={pendingQuery.isError}
            pendingFacts={pendingFacts}
            importanceDrafts={importanceDrafts}
            busyKey={reviewBusyKey}
            onOpenChange={(open) => {
              setReviewOpen(open);
              if (open) void pendingQuery.refetch();
            }}
            onImportanceChange={(id, score) => setImportanceDrafts((current) => ({ ...current, [id]: score }))}
            onApprove={(candidate) => void reviewCandidate(candidate, true)}
            onReject={(candidate) => void reviewCandidate(candidate, false)}
            onRetry={() => void pendingQuery.refetch()}
          />

          <div className="inline-flex min-w-0 flex-1 items-center gap-1 rounded-lg border border-border bg-card p-1 lg:flex-none">
            {tabs.map((option) => {
              const Icon = option.icon;
              const selected = memoryFilter === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => setMemoryFilter(option.value)}
                  aria-pressed={selected}
                  className={`inline-flex h-8 min-w-0 flex-1 items-center justify-center gap-1.5 rounded-md px-2.5 text-sm transition-colors lg:flex-none ${
                    selected
                      ? 'bg-primary/10 font-medium text-primary'
                      : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span>{option.label}</span>
                </button>
              );
            })}
          </div>
        </div>
      </header>

      <main className="grid min-h-[960px] flex-1 grid-cols-1 gap-2 lg:min-h-0 lg:grid-cols-[minmax(340px,0.78fr)_minmax(0,1.42fr)]">
        <section className="flex min-h-0 flex-col overflow-hidden rounded-lg border border-border bg-card">
          <FactManagementPanel
            key={`facts-${workspaceId}-${memoryVersion}-${memoryFilter}`}
            workspaceId={workspaceId || ''}
            entityId={entityId}
            memoryTypeFilter={memoryFilter}
            onMemoryChanged={() => setMemoryVersion((version) => version + 1)}
            onStatsChanged={() => setMemoryVersion((version) => version + 1)}
          />
        </section>

        <section className="min-h-0 overflow-hidden rounded-lg border border-border bg-card">
          <KnowledgeGraphView
            key={`graph-${workspaceId}-${memoryVersion}-${memoryFilter}`}
            workspaceId={workspaceId || ''}
            entityId={entityId}
            graphType={memoryFilter}
            limit={1000}
          />
        </section>
      </main>
    </div>
  );
}

function PendingMemoryPopover({
  open,
  loading,
  error,
  pendingFacts,
  importanceDrafts,
  busyKey,
  onOpenChange,
  onImportanceChange,
  onApprove,
  onReject,
  onRetry,
}: {
  open: boolean;
  loading: boolean;
  error: boolean;
  pendingFacts: PendingMemoryFact[];
  importanceDrafts: Record<number, number>;
  busyKey: string | null;
  onOpenChange: (open: boolean) => void;
  onImportanceChange: (id: number, score: number) => void;
  onApprove: (candidate: PendingMemoryFact) => void;
  onReject: (candidate: PendingMemoryFact) => void;
  onRetry: () => void;
}) {
  const { t, language } = useI18n();
  const [rejectConfirmId, setRejectConfirmId] = useState<number | null>(null);

  return (
    <Popover open={open} onOpenChange={onOpenChange}>
      <PopoverTrigger asChild>
        <button
          type="button"
          className="relative inline-flex h-10 w-10 items-center justify-center rounded-lg border border-border bg-card text-muted-foreground transition hover:bg-muted hover:text-foreground"
          title={t.memory.pendingReview}
          aria-label={t.memory.pendingReview}
        >
          <MessageSquareMore className="h-4 w-4" />
          {pendingFacts.length > 0 && (
            <span className="absolute right-0.5 top-0.5 z-10 min-w-4 rounded-full bg-primary px-1 text-center text-[10px] font-semibold leading-4 text-primary-foreground shadow-sm ring-2 ring-card">
              {pendingFacts.length > 99 ? '99+' : pendingFacts.length}
            </span>
          )}
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-[min(430px,calc(100vw-24px))] p-0" align="end">
        <div className="border-b border-border px-3 py-2.5">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold">{t.memory.pendingReview}</h2>
              <p className="text-xs text-muted-foreground">{t.memory.pendingReviewHint}</p>
            </div>
            <span className="rounded-md bg-primary/10 px-2 py-1 text-xs font-semibold tabular-nums text-primary">{pendingFacts.length}</span>
          </div>
        </div>

        <div className="max-h-[min(520px,70vh)] overflow-y-auto p-2">
          {loading && pendingFacts.length === 0 ? (
            <div className="flex h-28 items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-primary" /></div>
          ) : error && pendingFacts.length === 0 ? (
            <div className="flex h-32 flex-col items-center justify-center gap-2 text-center text-sm text-muted-foreground">
              <AlertCircle className="h-7 w-7 text-destructive" />
              <span>{t.memory.pendingLoadFailed}</span>
              <button
                type="button"
                onClick={onRetry}
                className="inline-flex h-8 items-center gap-1.5 rounded-md border border-border px-2.5 text-xs font-medium text-foreground hover:bg-muted"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                {t.common.retry}
              </button>
            </div>
          ) : pendingFacts.length === 0 ? (
            <div className="flex h-28 flex-col items-center justify-center gap-2 text-center text-sm text-muted-foreground">
              <MessageSquareMore className="h-7 w-7 opacity-50" />
              <span>{t.memory.noPendingFacts}</span>
            </div>
          ) : (
            <div className="space-y-2">
              {pendingFacts.map((candidate) => {
                const importance = importanceDrafts[candidate.id] ?? candidate.importanceScore;
                const approving = busyKey === `approve-${candidate.id}`;
                const rejecting = busyKey === `reject-${candidate.id}`;
                const disabled = busyKey !== null;
                return (
                  <article key={candidate.id} className="rounded-lg border border-border bg-background p-3">
                    <p className="text-sm leading-5 text-foreground">
                      {(language === 'vi' ? candidate.contentVi : candidate.contentEn) || candidate.content}
                    </p>
                    <div className="mt-3 flex items-end gap-3">
                      <label className="min-w-0 flex-1">
                        <span className="mb-1 flex items-center justify-between gap-2 text-xs text-muted-foreground">
                          <span className="inline-flex items-center gap-1"><Star className="h-3.5 w-3.5" />{t.memory.importance}</span>
                          <strong className="font-medium tabular-nums text-foreground">{importance.toFixed(1)}/10</strong>
                        </span>
                        <input
                          type="range"
                          min="0"
                          max="10"
                          step="0.5"
                          value={importance}
                          disabled={disabled}
                          onChange={(event) => onImportanceChange(candidate.id, Number(event.target.value))}
                          className="w-full accent-primary disabled:opacity-50"
                        />
                      </label>
                      <Popover
                        open={rejectConfirmId === candidate.id}
                        onOpenChange={(nextOpen) => setRejectConfirmId(nextOpen ? candidate.id : null)}
                      >
                        <PopoverTrigger asChild>
                          <button
                            type="button"
                            disabled={disabled}
                            className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-border text-destructive transition hover:bg-destructive/10 disabled:opacity-50"
                            title={t.memory.rejectPending}
                            aria-label={t.memory.rejectPending}
                          >
                            {rejecting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
                          </button>
                        </PopoverTrigger>
                        <PopoverContent className="w-72 p-3" side="bottom" align="end">
                          <p className="text-sm font-medium">{t.memory.rejectPendingConfirm}</p>
                          <div className="mt-3 flex justify-end gap-2">
                            <button
                              type="button"
                              onClick={() => setRejectConfirmId(null)}
                              className="h-8 rounded-md border border-border px-2.5 text-xs font-medium hover:bg-muted"
                            >
                              {t.common.cancel}
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setRejectConfirmId(null);
                                onReject(candidate);
                              }}
                              className="h-8 rounded-md bg-destructive px-2.5 text-xs font-medium text-destructive-foreground hover:bg-destructive/90"
                            >
                              {t.memory.rejectPending}
                            </button>
                          </div>
                        </PopoverContent>
                      </Popover>
                      <button
                        type="button"
                        onClick={() => onApprove(candidate)}
                        disabled={disabled}
                        className="inline-flex h-8 w-8 items-center justify-center rounded-md bg-primary text-primary-foreground transition hover:bg-primary/90 disabled:opacity-50"
                        title={t.memory.approvePending}
                        aria-label={t.memory.approvePending}
                      >
                        {approving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
