import { useEffect, useMemo, useState, type ComponentType } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertCircle,
  ArrowRight,
  BookOpenCheck,
  CheckCircle2,
  Clock3,
  FileText,
  Layers3,
  MessageSquareText,
  NotebookPen,
  RefreshCw,
  Sparkles,
  Target,
  WandSparkles,
} from 'lucide-react';
import {
  apiClient,
  type Conversation,
  type Document,
  type StudyArtifactSummary,
  type StudyFlashcardDeck,
  type StudyQuizSet,
  type StudyTransformationRun,
  type WorkspaceOverview,
} from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { QUERY_KEYS, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';
const READY_STATUSES = new Set(['READY', 'READY_BASIC', 'READY_ENRICHED', 'INDEXED']);
const FAILED_STATUSES = new Set(['FAILED', 'ERROR', 'CANCELED']);
const ACTIVE_RUN_STATUSES = new Set(['QUEUED', 'RUNNING', 'RETRYING']);

type MemoryStats = {
  totalFacts: number;
  totalTriples: number;
  avgImportance: number;
};

type DashboardData = {
  overview: WorkspaceOverview;
  documents: Document[];
  conversations: Conversation[];
  conversationTotal: number;
  quizzes: StudyQuizSet[];
  decks: StudyFlashcardDeck[];
  artifacts: StudyArtifactSummary[];
  artifactTotal: number;
  runs: StudyTransformationRun[];
  memory: MemoryStats;
  failedSections: string[];
};

type ActivityItem = {
  id: string;
  title: string;
  detail: string;
  timestamp: string;
  to: string;
  icon: ComponentType<{ className?: string }>;
  tone: string;
};

const emptyOverview: WorkspaceOverview = {
  documentCount: 0,
  readyDocumentCount: 0,
  processingDocumentCount: 0,
  conversationCount: 0,
  memoryCount: 0,
  artifactCount: 0,
  memberCount: 0,
};
const EMPTY_DOCUMENTS: Document[] = [];
const EMPTY_CONVERSATIONS: Conversation[] = [];
const EMPTY_QUIZZES: StudyQuizSet[] = [];
const EMPTY_DECKS: StudyFlashcardDeck[] = [];
const EMPTY_ARTIFACTS: StudyArtifactSummary[] = [];
const EMPTY_RUNS: StudyTransformationRun[] = [];

const normalizeStatus = (status?: string) => String(status || '').toUpperCase();
const isReady = (document: Document) => READY_STATUSES.has(normalizeStatus(document.status));
const isFailed = (document: Document) => FAILED_STATUSES.has(normalizeStatus(document.status));
const documentTitle = (document: Document) => document.title || document.name || document.originalName || 'Untitled';
const timestampOf = (item: { createdAt?: string; updatedAt?: string }) => item.updatedAt || item.createdAt || '';
const clampPercent = (value: number) => Math.min(100, Math.max(0, Math.round(value)));

const localDateKey = (value: Date | string) => {
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
};

async function loadDashboardData(workspaceId: string, userId: string): Promise<DashboardData> {
  const failedSections: string[] = [];
  const capture = async <T,>(section: string, request: Promise<T>, fallback: T): Promise<T> => {
    try {
      return await request;
    } catch {
      failedSections.push(section);
      return fallback;
    }
  };

  const [overview, documents, conversationPage, quizzes, decks, artifacts, runs, memory] = await Promise.all([
    capture('overview', apiClient.getWorkspaceOverview(workspaceId), emptyOverview),
    capture('documents', apiClient.getDocuments(workspaceId, { includeArchived: false }), [] as Document[]),
    capture('conversations', apiClient.getConversationsPage(workspaceId, false, 50, 0), {
      items: [] as Conversation[],
      total: 0,
      limit: 50,
      offset: 0,
    }),
    capture('quizzes', apiClient.listStudyQuizzes(workspaceId), [] as StudyQuizSet[]),
    capture('flashcards', apiClient.listStudyFlashcards(workspaceId), [] as StudyFlashcardDeck[]),
    capture('artifacts', apiClient.listStudyArtifactSummaries(workspaceId, 100), {
      items: [] as StudyArtifactSummary[],
      total: 0,
    }),
    capture('runs', apiClient.listStudyTransformationRuns(workspaceId, { limit: 40 }), [] as StudyTransformationRun[]),
    capture<MemoryStats>('memory', apiClient.getMemoryStats({ entityId: userId, workspaceId }), {
      totalFacts: 0,
      totalTriples: 0,
      avgImportance: 0,
    }),
  ]);

  return {
    overview,
    documents,
    conversations: conversationPage.items,
    conversationTotal: conversationPage.total,
    quizzes,
    decks,
    artifacts: artifacts.items,
    artifactTotal: artifacts.total,
    runs,
    memory,
    failedSections,
  };
}

const Dashboard = () => {
  const { t, language } = useI18n();
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const d = t.dashboard;
  const locale = language === 'vi' ? 'vi-VN' : 'en-US';
  const [workspaceId, setWorkspaceId] = useState<string | null>(() => localStorage.getItem('currentWorkspaceId'));

  const workspacesQuery = useQuery({
    queryKey: QUERY_KEYS.workspaces(),
    queryFn: () => apiClient.getWorkspaces(),
  });

  useEffect(() => {
    if (!workspacesQuery.data?.length) return;
    if (workspaceId && workspacesQuery.data.some((workspace) => workspace.id === workspaceId)) return;
    const nextWorkspaceId = workspacesQuery.data[0].id;
    localStorage.setItem('currentWorkspaceId', nextWorkspaceId);
    setWorkspaceId(nextWorkspaceId);
  }, [workspaceId, workspacesQuery.data]);

  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const nextWorkspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId');
      setWorkspaceId(nextWorkspaceId || null);
    };
    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, []);

  const dashboardQuery = useQuery({
    queryKey: QUERY_KEYS.dashboard(workspaceId || 'none'),
    queryFn: () => loadDashboardData(workspaceId!, user!.id),
    enabled: Boolean(workspaceId && user?.id),
    refetchInterval: (query) => {
      const data = query.state.data as DashboardData | undefined;
      const hasActiveWork = data?.runs.some((run) => ACTIVE_RUN_STATUSES.has(run.status))
        || data?.documents.some((document) => !isReady(document) && !isFailed(document));
      return hasActiveWork ? 10_000 : false;
    },
  });

  useEffect(() => {
    const handleDataChanged = (event: Event) => {
      const changedWorkspaceId = (event as CustomEvent<{ workspaceId?: string }>).detail?.workspaceId;
      if (!workspaceId || (changedWorkspaceId && changedWorkspaceId !== workspaceId)) return;
      void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.dashboard(workspaceId), exact: true });
    };
    window.addEventListener(WORKSPACE_DATA_CHANGED_EVENT, handleDataChanged as EventListener);
    return () => window.removeEventListener(WORKSPACE_DATA_CHANGED_EVENT, handleDataChanged as EventListener);
  }, [queryClient, workspaceId]);

  const data = dashboardQuery.data;
  const currentWorkspace = workspacesQuery.data?.find((workspace) => workspace.id === workspaceId);
  const documents = data?.documents || EMPTY_DOCUMENTS;
  const quizzes = data?.quizzes || EMPTY_QUIZZES;
  const decks = data?.decks || EMPTY_DECKS;
  const artifacts = data?.artifacts || EMPTY_ARTIFACTS;
  const conversations = data?.conversations || EMPTY_CONVERSATIONS;
  const runs = data?.runs || EMPTY_RUNS;
  const readyDocuments = documents.filter(isReady);
  const failedDocuments = documents.filter(isFailed);
  const processingDocuments = documents.filter((document) => !isReady(document) && !isFailed(document));
  const documentTotal = data?.failedSections.includes('overview')
    ? documents.length
    : data?.overview.documentCount || documents.length;
  const conversationTotal = data?.failedSections.includes('overview')
    ? data?.conversationTotal || conversations.length
    : data?.overview.conversationCount || data?.conversationTotal || conversations.length;
  const cardCount = decks.reduce((sum, deck) => sum + deck.cards.length, 0);
  const knownCardCount = decks.reduce(
    (sum, deck) => sum + deck.cards.filter((card) => card.status === 'known').length,
    0,
  );
  const dueCardCount = decks.reduce(
    (sum, deck) => sum + deck.cards.filter((card) => {
      if (card.status === 'review' && !card.nextReviewAt) return true;
      if (!card.nextReviewAt) return false;
      const dueAt = new Date(card.nextReviewAt).getTime();
      return Number.isFinite(dueAt) && dueAt <= Date.now();
    }).length,
    0,
  );
  const attemptedQuizzes = quizzes.filter((quiz) => Number(quiz.lastTotal) > 0);
  const quizAverage = attemptedQuizzes.length
    ? clampPercent(attemptedQuizzes.reduce((sum, quiz) => {
      const total = Number(quiz.lastTotal) || quiz.questions.length || 1;
      const score = Number(quiz.bestScore ?? quiz.lastScore ?? 0);
      return sum + (score / total) * 100;
    }, 0) / attemptedQuizzes.length)
    : 0;
  const materialReadiness = documentTotal ? clampPercent((readyDocuments.length / documentTotal) * 100) : 0;
  const flashcardMastery = cardCount ? clampPercent((knownCardCount / cardCount) * 100) : 0;
  const activeRuns = runs
    .filter((run) => ACTIVE_RUN_STATUSES.has(run.status))
    .sort((a, b) => new Date(timestampOf(b)).getTime() - new Date(timestampOf(a)).getTime());

  const formatDateTime = (value?: string) => {
    if (!value) return d.unknownTime;
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return d.unknownTime;
    return new Intl.DateTimeFormat(locale, {
      day: '2-digit',
      month: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    }).format(date);
  };

  const weeklyData = useMemo(() => {
    const now = new Date();
    const days = Array.from({ length: 7 }, (_, index) => {
      const date = new Date(now.getFullYear(), now.getMonth(), now.getDate() - (6 - index));
      return {
        key: localDateKey(date),
        label: new Intl.DateTimeFormat(locale, { weekday: 'short' }).format(date),
        documents: 0,
        conversations: 0,
        study: 0,
      };
    });
    const byDate = new Map(days.map((day) => [day.key, day]));
    documents.forEach((document) => {
      const day = byDate.get(localDateKey(document.createdAt || document.updatedAt));
      if (day) day.documents += 1;
    });
    conversations.forEach((conversation) => {
      const day = byDate.get(localDateKey(conversation.updatedAt || conversation.createdAt));
      if (day) day.conversations += 1;
    });
    [...quizzes, ...decks, ...artifacts].forEach((item) => {
      const day = byDate.get(localDateKey(timestampOf(item)));
      if (day) day.study += 1;
    });
    return days;
  }, [artifacts, conversations, decks, documents, locale, quizzes]);

  const recentActivity = useMemo<ActivityItem[]>(() => {
    const items: ActivityItem[] = [
      ...documents.map((document) => ({
        id: `document-${document.id}`,
        title: documentTitle(document),
        detail: isReady(document) ? d.materialReady : isFailed(document) ? d.materialFailed : d.materialProcessing,
        timestamp: timestampOf(document),
        to: `/knowledge?docId=${encodeURIComponent(document.id)}`,
        icon: FileText,
        tone: isFailed(document) ? 'text-destructive' : 'text-blue-500',
      })),
      ...conversations.map((conversation) => ({
        id: `conversation-${conversation.id}`,
        title: conversation.title || d.untitledConversation,
        detail: `${conversation.messageCount || 0} ${d.messages}`,
        timestamp: timestampOf(conversation),
        to: '/chat',
        icon: MessageSquareText,
        tone: 'text-cyan-500',
      })),
      ...quizzes.map((quiz) => ({
        id: `quiz-${quiz.id}`,
        title: quiz.title,
        detail: `${quiz.questions.length} ${d.questions}`,
        timestamp: timestampOf(quiz),
        to: '/transformations?tab=quiz',
        icon: CheckCircle2,
        tone: 'text-emerald-500',
      })),
      ...decks.map((deck) => ({
        id: `deck-${deck.id}`,
        title: deck.title,
        detail: `${deck.cards.length} ${d.cards}`,
        timestamp: timestampOf(deck),
        to: '/transformations?tab=flashcards',
        icon: Layers3,
        tone: 'text-violet-500',
      })),
      ...artifacts.map((artifact) => ({
        id: `artifact-${artifact.id}`,
        title: artifact.title,
        detail: d.studyResult,
        timestamp: timestampOf(artifact),
        to: `/transformations?tab=${encodeURIComponent(artifact.artifactType)}`,
        icon: WandSparkles,
        tone: 'text-amber-500',
      })),
    ];
    return items
      .filter((item) => item.timestamp)
      .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
      .slice(0, 7);
  }, [artifacts, conversations, d, decks, documents, quizzes]);

  const recentDocuments = [...documents]
    .sort((a, b) => new Date(timestampOf(b)).getTime() - new Date(timestampOf(a)).getTime())
    .slice(0, 5);
  const memoryFacts = data?.failedSections.includes('memory')
    ? data.overview.memoryCount
    : data?.memory.totalFacts || data?.overview.memoryCount || 0;
  const studyOutputCount = quizzes.length + decks.length + (data?.artifactTotal || 0);

  const statCards = [
    {
      label: d.materials,
      unavailable: data?.failedSections.includes('documents'),
      value: `${readyDocuments.length}/${documentTotal}`,
      hint: `${processingDocuments.length} ${d.processing} · ${failedDocuments.length} ${d.failed}`,
      icon: BookOpenCheck,
      tone: 'text-blue-500',
      to: '/knowledge',
    },
    {
      label: d.conversations,
      unavailable: data?.failedSections.includes('overview') && data?.failedSections.includes('conversations'),
      value: conversationTotal,
      hint: d.conversationHint,
      icon: MessageSquareText,
      tone: 'text-cyan-500',
      to: '/chat',
    },
    {
      label: d.studyOutputs,
      unavailable: data?.failedSections.some(section => ['quizzes', 'flashcards', 'artifacts'].includes(section)),
      value: studyOutputCount,
      hint: `${quizzes.length} ${d.quizSets} · ${decks.length} ${d.decks}`,
      icon: Sparkles,
      tone: 'text-violet-500',
      to: '/transformations',
    },
    {
      label: d.longTermMemory,
      unavailable: data?.failedSections.includes('memory') && data?.failedSections.includes('overview'),
      value: memoryFacts,
      hint: `${data?.memory.totalTriples || 0} ${d.relations}`,
      icon: NotebookPen,
      tone: 'text-emerald-500',
      to: '/memory',
    },
  ];

  const primaryAction = activeRuns.length
    ? { title: d.followActiveTasks, detail: `${activeRuns.length} ${d.tasksRunning}`, to: '/transformations' }
    : dueCardCount > 0
      ? { title: d.reviewDueCards, detail: `${dueCardCount} ${d.cardsDue}`, to: '/analytics?focus=review&type=flashcards' }
      : documentTotal === 0
        ? { title: d.addFirstMaterial, detail: d.addFirstMaterialDesc, to: '/knowledge' }
        : { title: d.askFromMaterials, detail: d.askFromMaterialsDesc, to: '/chat' };

  if (workspacesQuery.isLoading || (workspaceId && dashboardQuery.isLoading && !data)) {
    return (
      <div className="flex h-[calc(100vh-5rem)] items-center justify-center text-sm text-muted-foreground">
        <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
        {d.loadingOverview}
      </div>
    );
  }

  if (!workspaceId || !workspacesQuery.data?.length) {
    return (
      <div className="flex h-[calc(100vh-5rem)] items-center justify-center">
        <div className="max-w-md text-center">
          <BookOpenCheck className="mx-auto h-9 w-9 text-muted-foreground" />
          <h1 className="mt-3 text-lg font-semibold">{d.noWorkspace}</h1>
          <p className="mt-1 text-sm text-muted-foreground">{d.noWorkspaceDesc}</p>
          <button
            type="button"
            onClick={() => navigate(user?.role === 'admin' ? '/users' : '/settings')}
            className="mt-4 inline-flex items-center gap-2 rounded-md bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground"
          >
            {d.manageWorkspace}
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100vh-5rem)] min-h-0 min-w-0 flex-col gap-2 overflow-hidden">
      <header className="flex shrink-0 flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-xl font-bold leading-tight">{d.title}</h1>
          <p className="mt-0.5 truncate text-xs text-muted-foreground">
            {d.subtitle} · {currentWorkspace?.name || d.currentWorkspace}
          </p>
        </div>
        <button
          type="button"
          onClick={() => void dashboardQuery.refetch()}
          disabled={dashboardQuery.isFetching}
          className="inline-flex h-9 items-center gap-2 rounded-md border border-border bg-background px-3 text-sm font-semibold transition hover:bg-muted disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${dashboardQuery.isFetching ? 'animate-spin' : ''}`} />
          {d.refresh}
        </button>
      </header>

      {(dashboardQuery.isError || Boolean(data?.failedSections.length)) && (
        <div role="alert" className="flex shrink-0 items-center justify-between gap-3 rounded-md border border-destructive/40 bg-destructive/5 px-3 py-2 text-sm">
          <span className="flex items-center gap-2"><AlertCircle className="h-4 w-4 text-destructive" />{dashboardQuery.isError ? d.loadFailed : d.partialData}</span>
          <button type="button" onClick={() => void dashboardQuery.refetch()} className="font-semibold text-primary">{d.retry}</button>
        </div>
      )}
      {!dashboardQuery.isError && !data?.failedSections.length && <>
      <div className="grid min-w-0 shrink-0 gap-2 lg:grid-cols-12">
        <section className="grid min-w-0 gap-2 sm:grid-cols-2 lg:col-span-9 lg:grid-cols-4" aria-label={d.keyMetrics}>
          {statCards.map((card) => {
            const Icon = card.icon;
            return (
              <button
                key={card.label}
                type="button"
                onClick={() => navigate(card.to)}
                className="min-w-0 overflow-hidden rounded-md border border-border bg-card p-2.5 text-left transition hover:border-primary/40 hover:bg-muted/40"
              >
                <div className="flex min-w-0 items-start justify-between gap-2">
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-muted-foreground">{card.label}</p>
                    <p className="mt-0.5 truncate text-xl font-bold tabular-nums">{card.unavailable ? '--' : card.value}</p>
                    <p className="mt-0.5 truncate text-xs text-muted-foreground">{card.hint}</p>
                  </div>
                  <Icon className={`h-4 w-4 shrink-0 ${card.tone}`} />
                </div>
              </button>
            );
          })}
        </section>

        <section className="min-w-0 overflow-hidden rounded-md border border-border bg-card px-3 py-2.5 lg:col-span-3">
          <div className="flex min-w-0 items-center gap-2">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-primary/10 text-primary">
              <Target className="h-4 w-4" />
            </span>
            <div className="min-w-0">
              <h2 className="truncate text-sm font-semibold">{d.workspaceSnapshot}</h2>
              <p className="truncate text-[11px] text-muted-foreground">{currentWorkspace?.name || d.currentWorkspace}</p>
            </div>
          </div>
          <dl className="mt-2 grid min-w-0 grid-cols-2 border-t border-border pt-2 text-xs">
            <div className="flex min-w-0 items-center justify-between gap-2 pr-3">
              <dt className="truncate text-muted-foreground">{d.members}</dt>
              <dd className="shrink-0 font-semibold tabular-nums">{data?.overview.memberCount || currentWorkspace?.memberCount || 0}</dd>
            </div>
            <div className="flex min-w-0 items-center justify-between gap-2 border-l border-border pl-3">
              <dt className="truncate text-muted-foreground">{d.questions}</dt>
              <dd className="shrink-0 font-semibold tabular-nums">{quizzes.reduce((sum, quiz) => sum + quiz.questions.length, 0)}</dd>
            </div>
            <div className="mt-1.5 flex min-w-0 items-center justify-between gap-2 pr-3">
              <dt className="truncate text-muted-foreground">{d.cards}</dt>
              <dd className="shrink-0 font-semibold tabular-nums">{cardCount}</dd>
            </div>
            <div className="mt-1.5 flex min-w-0 items-center justify-between gap-2 border-l border-border pl-3">
              <dt className="truncate text-muted-foreground">{d.cardsDueLabel}</dt>
              <dd className="shrink-0 font-semibold tabular-nums">{dueCardCount}</dd>
            </div>
          </dl>
        </section>
      </div>

      <div className="grid min-h-0 min-w-0 flex-1 gap-2 overflow-hidden lg:grid-cols-12">
        <main className="flex min-h-0 min-w-0 flex-col gap-2 overflow-hidden lg:col-span-8">
          <section className="min-w-0 shrink-0 overflow-hidden rounded-md border border-border bg-card p-3">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold">{d.learningProgress}</h2>
                <p className="mt-0.5 text-xs text-muted-foreground">{d.learningProgressDesc}</p>
              </div>
              <button
                type="button"
                onClick={() => navigate(primaryAction.to)}
                className="inline-flex max-w-[45%] min-w-0 items-center gap-1.5 text-sm font-semibold text-primary hover:underline"
              >
                <span className="truncate">{primaryAction.title}</span><ArrowRight className="h-3.5 w-3.5 shrink-0" />
              </button>
            </div>
            <div className="mt-2 grid gap-4 md:grid-cols-3">
              {[
                {
                  label: d.materialReadiness,
                  value: materialReadiness,
                  detail: documentTotal ? `${readyDocuments.length}/${documentTotal} ${d.ready}` : d.noMaterialsShort,
                  tone: 'bg-blue-500',
                },
                {
                  label: d.quizPerformance,
                  value: quizAverage,
                  detail: attemptedQuizzes.length ? `${attemptedQuizzes.length}/${quizzes.length} ${d.quizzesAttempted}` : d.noQuizAttempts,
                  tone: 'bg-emerald-500',
                },
                {
                  label: d.flashcardMastery,
                  value: flashcardMastery,
                  detail: cardCount ? `${knownCardCount}/${cardCount} ${d.cardsKnown}` : d.noFlashcards,
                  tone: 'bg-violet-500',
                },
              ].map((metric) => (
                <div key={metric.label} className="min-w-0">
                  <div className="flex items-end justify-between gap-2">
                    <span className="min-w-0 truncate text-sm font-medium">{metric.label}</span>
                    <span className="text-lg font-bold tabular-nums">{metric.value}%</span>
                  </div>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-muted">
                    <div className={`h-full ${metric.tone}`} style={{ width: `${metric.value}%` }} />
                  </div>
                  <p className="mt-1 truncate text-xs text-muted-foreground">{metric.detail}</p>
                </div>
              ))}
            </div>
          </section>

          <div className="grid min-h-0 min-w-0 flex-1 gap-2 overflow-hidden md:grid-cols-5">
            <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-md border border-border bg-card p-3 md:col-span-3">
              <div className="shrink-0">
                <h2 className="text-sm font-semibold">{d.weeklyActivity}</h2>
                <p className="mt-0.5 truncate text-xs text-muted-foreground">{d.weeklyActivityDesc}</p>
              </div>
              <div className="mt-2 min-h-0 flex-1">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={weeklyData} margin={{ top: 8, right: 4, left: -24, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="hsl(var(--border))" />
                    <XAxis dataKey="label" tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }} axisLine={false} tickLine={false} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }} axisLine={false} tickLine={false} />
                    <Tooltip
                      cursor={{ fill: 'hsl(var(--muted) / 0.35)' }}
                      contentStyle={{
                        borderRadius: 6,
                        borderColor: 'hsl(var(--border))',
                        background: 'hsl(var(--popover))',
                        color: 'hsl(var(--popover-foreground))',
                        fontSize: 12,
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: 11, paddingTop: 4 }} />
                    <Bar name={d.materialsSeries} dataKey="documents" fill="#3b82f6" radius={[3, 3, 0, 0]} />
                    <Bar name={d.conversationsSeries} dataKey="conversations" fill="#06b6d4" radius={[3, 3, 0, 0]} />
                    <Bar name={d.studySeries} dataKey="study" fill="#8b5cf6" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-md border border-border bg-card md:col-span-2">
              <div className="flex shrink-0 items-center justify-between gap-3 px-3 py-2.5">
                <div className="min-w-0">
                  <h2 className="text-sm font-semibold">{d.recentActivity}</h2>
                  <p className="truncate text-xs text-muted-foreground">{d.recentActivityDesc}</p>
                </div>
                <Clock3 className="h-4 w-4 shrink-0 text-muted-foreground" />
              </div>
              <div className="scrollbar-thin min-h-0 flex-1 overflow-y-auto border-t border-border">
                {recentActivity.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => navigate(item.to)}
                      className="flex w-full items-center gap-2.5 border-b border-border px-3 py-2.5 text-left last:border-b-0 hover:bg-muted/40"
                    >
                      <Icon className={`h-4 w-4 shrink-0 ${item.tone}`} />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium">{item.title}</p>
                        <p className="truncate text-xs text-muted-foreground">{item.detail}</p>
                      </div>
                      <time className="shrink-0 text-[11px] text-muted-foreground">{formatDateTime(item.timestamp)}</time>
                    </button>
                  );
                })}
                {!recentActivity.length && <p className="px-3 py-8 text-center text-sm text-muted-foreground">{d.noRecentActivity}</p>}
              </div>
            </section>
          </div>
        </main>

        <aside className="grid min-h-0 min-w-0 gap-2 overflow-hidden lg:col-span-4 lg:grid-rows-2">
          <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-md border border-border bg-card">
            <div className="flex shrink-0 items-center justify-between gap-3 px-3 py-2.5">
              <div>
                <h2 className="text-sm font-semibold">{d.activeTasks}</h2>
                <p className="mt-0.5 text-xs text-muted-foreground">{d.activeTasksDesc}</p>
              </div>
              {activeRuns.length > 0 && (
                <span className="rounded-full bg-primary/10 px-2 py-0.5 text-xs font-semibold text-primary">{activeRuns.length}</span>
              )}
            </div>
            <div className="scrollbar-thin min-h-0 flex-1 overflow-y-auto border-t border-border">
              {activeRuns.map((run) => (
                <button
                  key={run.id}
                  type="button"
                  onClick={() => navigate(`/transformations?tab=${encodeURIComponent(run.artifactType)}&run=${encodeURIComponent(run.id)}`)}
                  className="block w-full border-b border-border px-3 py-2.5 text-left last:border-b-0 hover:bg-muted/40"
                >
                  <div className="flex items-center justify-between gap-3">
                    <p className="truncate text-sm font-medium">{run.title}</p>
                    <span className="shrink-0 text-xs font-semibold text-primary">{clampPercent(run.progress)}%</span>
                  </div>
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-muted">
                    <div className="h-full bg-primary" style={{ width: `${clampPercent(run.progress)}%` }} />
                  </div>
                  <p className="mt-1.5 truncate text-xs text-muted-foreground">{run.stage || d.waiting}</p>
                </button>
              ))}
              {!activeRuns.length && (
                <div className="px-3 py-5 text-center">
                  <CheckCircle2 className="mx-auto h-5 w-5 text-emerald-500" />
                  <p className="mt-2 text-sm text-muted-foreground">{d.noActiveTasks}</p>
                </div>
              )}
            </div>
          </section>

          <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-md border border-border bg-card">
            <div className="flex shrink-0 items-center justify-between gap-3 px-3 py-2.5">
              <div>
                <h2 className="text-sm font-semibold">{d.recentMaterials}</h2>
                <p className="mt-0.5 text-xs text-muted-foreground">{d.recentMaterialsDesc}</p>
              </div>
              <button type="button" onClick={() => navigate('/knowledge')} className="shrink-0 text-sm font-semibold text-primary hover:underline">{d.viewAll}</button>
            </div>
            <div className="scrollbar-thin min-h-0 flex-1 overflow-y-auto border-t border-border">
              {recentDocuments.map((document) => (
                <button
                  key={document.id}
                  type="button"
                  onClick={() => navigate(`/knowledge?docId=${encodeURIComponent(document.id)}`)}
                  className="flex w-full items-start gap-3 border-b border-border px-3 py-2.5 text-left last:border-b-0 hover:bg-muted/40"
                >
                  <FileText className={`mt-0.5 h-4 w-4 shrink-0 ${isFailed(document) ? 'text-destructive' : 'text-blue-500'}`} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{documentTitle(document)}</p>
                    <p className="mt-0.5 truncate text-xs text-muted-foreground">
                      {document.chunkCount || 0} {d.chunks} · {formatDateTime(timestampOf(document))}
                    </p>
                  </div>
                </button>
              ))}
              {!recentDocuments.length && (
                <button type="button" onClick={() => navigate('/knowledge')} className="w-full px-3 py-5 text-center text-sm text-primary hover:bg-muted/40">
                  {d.addMaterial}
                </button>
              )}
            </div>
          </section>

        </aside>
      </div>
      </>}
    </div>
  );
};

export default Dashboard;
