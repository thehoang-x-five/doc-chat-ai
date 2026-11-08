import { useEffect, useMemo, useState, type ComponentType } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  BookOpenCheck,
  Brain,
  CheckCircle2,
  FileText,
  Flame,
  Layers3,
  MessageSquareText,
  RefreshCw,
  Sparkles,
  Target,
  Trophy,
} from 'lucide-react';
import { LearningReviewPanel } from '@/components/study/LearningReviewPanel';
import {
  apiClient,
  type Conversation,
  type Document,
  type StudyArtifactSummary,
  type StudyFlashcardDeck,
  type StudyQuizSet,
  type WorkspaceOverview,
} from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { useAuth } from '@/lib/auth';
import { QUERY_KEYS, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';
const READY_STATUSES = new Set(['READY', 'READY_BASIC', 'READY_ENRICHED', 'INDEXED']);
const EMPTY_DOCUMENTS: Document[] = [];
const EMPTY_QUIZZES: StudyQuizSet[] = [];
const EMPTY_DECKS: StudyFlashcardDeck[] = [];

type DateRange = '7d' | '30d' | '90d';
type ReviewMode = 'flashcards' | 'quiz';

type MemoryStats = {
  totalFacts: number;
  totalTriples: number;
  avgImportance: number;
};

type LearningAnalyticsData = {
  overview: WorkspaceOverview;
  documents: Document[];
  conversations: Conversation[];
  quizzes: StudyQuizSet[];
  decks: StudyFlashcardDeck[];
  artifacts: StudyArtifactSummary[];
  artifactTotal: number;
  memory: MemoryStats;
  failedSections: string[];
};

type QuizAttempt = {
  score: number;
  total: number;
  percentage: number;
  durationSeconds?: number;
  completedAt: string;
};

type LearningEvent = {
  id: string;
  type: 'quiz' | 'flashcard' | 'conversation' | 'artifact';
  title: string;
  detail: string;
  timestamp: string;
  icon: ComponentType<{ className?: string }>;
  tone: string;
  quizId?: string;
  deckId?: string;
  artifactType?: string;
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

const isReady = (document: Document) => READY_STATUSES.has(String(document.status || '').toUpperCase());
const localDateKey = (value: string | Date) => {
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
};
const clampPercent = (value: number) => Math.min(100, Math.max(0, Math.round(value)));
const isCardDue = (card: StudyFlashcardDeck['cards'][number]) => {
  if (card.status === 'review' && !card.nextReviewAt) return true;
  if (!card.nextReviewAt) return false;
  const dueAt = new Date(card.nextReviewAt).getTime();
  return Number.isFinite(dueAt) && dueAt <= Date.now();
};

const quizAttempts = (quiz: StudyQuizSet): QuizAttempt[] => {
  const attempts = Array.isArray(quiz.meta?.attempts) ? quiz.meta.attempts : [];
  return attempts.flatMap((attempt: Record<string, unknown>) => {
    const completedAt = String(attempt.completed_at || attempt.completedAt || '');
    const score = Number(attempt.score || 0);
    const total = Number(attempt.total || 0);
    if (!completedAt || !total) return [];
    return [{
      score,
      total,
      percentage: Number(attempt.percentage ?? (score / total) * 100),
      durationSeconds: Number(attempt.duration_seconds || attempt.durationSeconds || 0) || undefined,
      completedAt,
    }];
  });
};

async function loadLearningAnalytics(workspaceId: string, userId: string): Promise<LearningAnalyticsData> {
  const failedSections: string[] = [];
  const capture = async <T,>(section: string, request: Promise<T>, fallback: T): Promise<T> => {
    try {
      return await request;
    } catch {
      failedSections.push(section);
      return fallback;
    }
  };
  const [overview, documents, conversationPage, quizzes, decks, artifacts, memory] = await Promise.all([
    capture('overview', apiClient.getWorkspaceOverview(workspaceId), emptyOverview),
    capture('documents', apiClient.getDocuments(workspaceId, { includeArchived: false }), [] as Document[]),
    capture('conversations', apiClient.getConversationsPage(workspaceId, false, 50, 0), {
      items: [] as Conversation[], total: 0, limit: 50, offset: 0,
    }),
    capture('quizzes', apiClient.listStudyQuizzes(workspaceId), [] as StudyQuizSet[]),
    capture('flashcards', apiClient.listStudyFlashcards(workspaceId), [] as StudyFlashcardDeck[]),
    capture('artifacts', apiClient.listStudyArtifactSummaries(workspaceId, 100), {
      items: [] as StudyArtifactSummary[], total: 0,
    }),
    capture<MemoryStats>('memory', apiClient.getMemoryStats({ entityId: userId, workspaceId }), {
      totalFacts: 0, totalTriples: 0, avgImportance: 0,
    }),
  ]);
  return {
    overview,
    documents,
    conversations: conversationPage.items,
    quizzes,
    decks,
    artifacts: artifacts.items,
    artifactTotal: artifacts.total,
    memory,
    failedSections,
  };
}

const Analytics = () => {
  const { t, language } = useI18n();
  const { user } = useAuth();
  const a = t.analytics;
  const locale = language === 'vi' ? 'vi-VN' : 'en-US';
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const [workspaceId, setWorkspaceId] = useState<string | null>(() => localStorage.getItem('currentWorkspaceId'));
  const [dateRange, setDateRange] = useState<DateRange>('30d');
  const [reviewMode, setReviewMode] = useState<ReviewMode>(searchParams.get('type') === 'quiz' ? 'quiz' : 'flashcards');
  const [requestedDeckId, setRequestedDeckId] = useState<string | null>(searchParams.get('deck'));
  const [requestedQuizId, setRequestedQuizId] = useState<string | null>(searchParams.get('quiz'));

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

  const analyticsQuery = useQuery({
    queryKey: QUERY_KEYS.learningAnalytics(workspaceId || 'none'),
    queryFn: () => loadLearningAnalytics(workspaceId!, user!.id),
    enabled: Boolean(workspaceId && user?.id),
  });

  useEffect(() => {
    const handleDataChanged = (event: Event) => {
      const changedWorkspaceId = (event as CustomEvent<{ workspaceId?: string }>).detail?.workspaceId;
      if (!workspaceId || (changedWorkspaceId && changedWorkspaceId !== workspaceId)) return;
      void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.learningAnalytics(workspaceId), exact: true });
    };
    window.addEventListener(WORKSPACE_DATA_CHANGED_EVENT, handleDataChanged as EventListener);
    return () => window.removeEventListener(WORKSPACE_DATA_CHANGED_EVENT, handleDataChanged as EventListener);
  }, [queryClient, workspaceId]);

  const data = analyticsQuery.data;
  const quizzes = data?.quizzes || EMPTY_QUIZZES;
  const decks = data?.decks || EMPTY_DECKS;
  const documents = data?.documents || EMPTY_DOCUMENTS;
  const currentWorkspace = workspacesQuery.data?.find((workspace) => workspace.id === workspaceId);
  const rangeDays = dateRange === '7d' ? 7 : dateRange === '30d' ? 30 : 90;
  const rangeStart = useMemo(() => {
    const date = new Date();
    date.setHours(0, 0, 0, 0);
    date.setDate(date.getDate() - (rangeDays - 1));
    return date;
  }, [rangeDays]);

  const allEvents = useMemo<LearningEvent[]>(() => {
    const events: LearningEvent[] = [];
    quizzes.forEach((quiz) => {
      quizAttempts(quiz).forEach((attempt, index) => events.push({
        id: `quiz-${quiz.id}-${attempt.completedAt}-${index}`,
        type: 'quiz',
        title: quiz.title,
        detail: `${attempt.score}/${attempt.total} · ${clampPercent(attempt.percentage)}%`,
        timestamp: attempt.completedAt,
        icon: Target,
        tone: 'text-emerald-500',
        quizId: quiz.id,
      }));
    });
    decks.forEach((deck) => {
      deck.cards.forEach((card, index) => {
        if (!card.lastReviewedAt) return;
        events.push({
          id: `card-${deck.id}-${card.id || index}`,
          type: 'flashcard',
          title: deck.title,
          detail: card.status === 'known' ? a.cardRemembered : a.cardNeedsReview,
          timestamp: card.lastReviewedAt,
          icon: Layers3,
          tone: 'text-violet-500',
          deckId: deck.id,
        });
      });
    });
    (data?.conversations || []).forEach((conversation) => events.push({
      id: `conversation-${conversation.id}`,
      type: 'conversation',
      title: conversation.title || a.untitledConversation,
      detail: `${conversation.messageCount || 0} ${a.messages}`,
      timestamp: conversation.updatedAt || conversation.createdAt,
      icon: MessageSquareText,
      tone: 'text-cyan-500',
    }));
    (data?.artifacts || []).forEach((artifact) => events.push({
      id: `artifact-${artifact.id}`,
      type: 'artifact',
      title: artifact.title,
      detail: a.studyOutputCreated,
      timestamp: artifact.updatedAt || artifact.createdAt,
      icon: Sparkles,
      tone: 'text-amber-500',
      artifactType: artifact.artifactType,
    }));
    return events
      .filter((event) => event.timestamp && !Number.isNaN(new Date(event.timestamp).getTime()))
      .sort((left, right) => new Date(right.timestamp).getTime() - new Date(left.timestamp).getTime());
  }, [a, data?.artifacts, data?.conversations, decks, quizzes]);

  const eventsInRange = useMemo(
    () => allEvents.filter((event) => new Date(event.timestamp) >= rangeStart),
    [allEvents, rangeStart],
  );
  const attemptsInRange = useMemo(
    () => quizzes.flatMap((quiz) => quizAttempts(quiz).map((attempt) => ({ ...attempt, quiz })))
      .filter((attempt) => new Date(attempt.completedAt) >= rangeStart),
    [quizzes, rangeStart],
  );
  const quizAverage = attemptsInRange.length
    ? clampPercent(attemptsInRange.reduce((sum, attempt) => sum + attempt.percentage, 0) / attemptsInRange.length)
    : 0;
  const totalCards = decks.reduce((sum, deck) => sum + deck.cards.length, 0);
  const knownCards = decks.reduce((sum, deck) => sum + deck.cards.filter((card) => card.status === 'known').length, 0);
  const dueCards = decks.reduce((sum, deck) => sum + deck.cards.filter(isCardDue).length, 0);
  const mastery = totalCards ? clampPercent((knownCards / totalCards) * 100) : 0;
  const readyDocuments = documents.filter(isReady).length;
  const readiness = documents.length ? clampPercent((readyDocuments / documents.length) * 100) : 0;

  const studyScoreParts = [
    ...(attemptsInRange.length ? [{ value: quizAverage, weight: 0.5 }] : []),
    ...(totalCards ? [{ value: mastery, weight: 0.3 }] : []),
    ...(documents.length ? [{ value: readiness, weight: 0.2 }] : []),
  ];
  const studyScore = studyScoreParts.length
    ? clampPercent(studyScoreParts.reduce((sum, part) => sum + part.value * part.weight, 0) / studyScoreParts.reduce((sum, part) => sum + part.weight, 0))
    : 0;
  const assessment = studyScore >= 85 ? a.excellent : studyScore >= 70 ? a.good : studyScore >= 50 ? a.developing : a.needsReview;

  const streak = useMemo(() => {
    const activityDates = new Set(allEvents.map((event) => localDateKey(event.timestamp)));
    const cursor = new Date();
    cursor.setHours(0, 0, 0, 0);
    if (!activityDates.has(localDateKey(cursor))) cursor.setDate(cursor.getDate() - 1);
    let count = 0;
    while (activityDates.has(localDateKey(cursor))) {
      count += 1;
      cursor.setDate(cursor.getDate() - 1);
    }
    return count;
  }, [allEvents]);

  const trendData = useMemo(() => {
    const days = Array.from({ length: rangeDays }, (_, index) => {
      const date = new Date(rangeStart);
      date.setDate(date.getDate() + index);
      return {
        key: localDateKey(date),
        label: new Intl.DateTimeFormat(locale, rangeDays > 30 ? { day: '2-digit', month: '2-digit' } : { weekday: 'short', day: '2-digit' }).format(date),
        activity: 0,
        scoreTotal: 0,
        scoreCount: 0,
        quizScore: null as number | null,
      };
    });
    const byDate = new Map(days.map((day) => [day.key, day]));
    eventsInRange.forEach((event) => {
      const day = byDate.get(localDateKey(event.timestamp));
      if (day) day.activity += 1;
    });
    attemptsInRange.forEach((attempt) => {
      const day = byDate.get(localDateKey(attempt.completedAt));
      if (!day) return;
      day.scoreTotal += attempt.percentage;
      day.scoreCount += 1;
    });
    days.forEach((day) => {
      day.quizScore = day.scoreCount ? Math.round(day.scoreTotal / day.scoreCount) : null;
    });
    return rangeDays > 30 ? days.filter((_, index) => index % 5 === 0 || index === days.length - 1) : days;
  }, [attemptsInRange, eventsInRange, locale, rangeDays, rangeStart]);

  const periodTrend = useMemo(() => {
    if (attemptsInRange.length < 2) return null;
    const midpoint = rangeStart.getTime() + (Date.now() - rangeStart.getTime()) / 2;
    const first = attemptsInRange.filter((attempt) => new Date(attempt.completedAt).getTime() < midpoint);
    const second = attemptsInRange.filter((attempt) => new Date(attempt.completedAt).getTime() >= midpoint);
    if (!first.length || !second.length) return null;
    const average = (items: typeof attemptsInRange) => items.reduce((sum, item) => sum + item.percentage, 0) / items.length;
    return Math.round(average(second) - average(first));
  }, [attemptsInRange, rangeStart]);

  const quizPerformance = useMemo(() => quizzes.flatMap((quiz) => {
    const attempts = quizAttempts(quiz);
    if (!attempts.length) return [];
    return [{ quiz, average: attempts.reduce((sum, attempt) => sum + attempt.percentage, 0) / attempts.length }];
  }).sort((left, right) => right.average - left.average), [quizzes]);
  const strongestQuiz = quizPerformance[0];
  const weakestQuiz = quizPerformance.length > 1 ? quizPerformance[quizPerformance.length - 1] : undefined;

  const updateQuiz = (updated: StudyQuizSet) => {
    if (!workspaceId) return;
    queryClient.setQueryData<LearningAnalyticsData>(QUERY_KEYS.learningAnalytics(workspaceId), (current) => (
      current ? { ...current, quizzes: current.quizzes.map((quiz) => quiz.id === updated.id ? updated : quiz) } : current
    ));
    void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.transformations(workspaceId), exact: true });
    void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.dashboard(workspaceId), exact: true });
  };

  const updateDeck = (updated: StudyFlashcardDeck) => {
    if (!workspaceId) return;
    queryClient.setQueryData<LearningAnalyticsData>(QUERY_KEYS.learningAnalytics(workspaceId), (current) => (
      current ? { ...current, decks: current.decks.map((deck) => deck.id === updated.id ? updated : deck) } : current
    ));
    void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.transformations(workspaceId), exact: true });
    void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.dashboard(workspaceId), exact: true });
  };

  const openEvent = (event: LearningEvent) => {
    if (event.quizId) {
      setReviewMode('quiz');
      setRequestedQuizId(event.quizId);
      return;
    }
    if (event.deckId) {
      setReviewMode('flashcards');
      setRequestedDeckId(event.deckId);
      return;
    }
    if (event.type === 'conversation') navigate('/chat');
    if (event.type === 'artifact') navigate(`/transformations?tab=${encodeURIComponent(event.artifactType || 'summary')}`);
  };

  const formatDateTime = (value: string) => new Intl.DateTimeFormat(locale, {
    day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit',
  }).format(new Date(value));

  if (workspacesQuery.isLoading || (workspaceId && analyticsQuery.isLoading && !data)) {
    return <div className="flex h-[calc(100vh-5rem)] items-center justify-center text-sm text-muted-foreground"><RefreshCw className="mr-2 h-4 w-4 animate-spin" />{a.loading}</div>;
  }

  if (!workspaceId || !workspacesQuery.data?.length) {
    return <div className="flex h-[calc(100vh-5rem)] items-center justify-center text-sm text-muted-foreground">{a.noWorkspace}</div>;
  }

  const kpis = [
    { label: a.learningActivities, value: eventsInRange.length, detail: a.inSelectedPeriod, icon: Activity, tone: 'text-blue-500' },
    { label: a.averageQuizScore, value: `${quizAverage}%`, detail: `${attemptsInRange.length} ${a.attempts}`, icon: Trophy, tone: 'text-emerald-500' },
    { label: a.flashcardMastery, value: `${mastery}%`, detail: `${dueCards} ${a.cardsDue}`, icon: Layers3, tone: 'text-violet-500' },
    { label: a.studyStreak, value: streak, detail: a.consecutiveDays, icon: Flame, tone: 'text-amber-500' },
  ];

  return (
    <div className="flex h-[calc(100vh-5rem)] min-h-0 min-w-0 flex-col gap-2 overflow-hidden">
      <header className="flex shrink-0 flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-xl font-bold leading-tight">{a.title}</h1>
          <p className="mt-0.5 truncate text-xs text-muted-foreground">{a.subtitle} · {currentWorkspace?.name}</p>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex rounded-md border border-border bg-card p-0.5">
            {(['7d', '30d', '90d'] as const).map((range) => (
              <button
                key={range}
                type="button"
                onClick={() => setDateRange(range)}
                className={`h-8 rounded px-2.5 text-sm font-medium ${dateRange === range ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground'}`}
              >
                {range}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => void analyticsQuery.refetch()}
            disabled={analyticsQuery.isFetching}
            className="inline-flex h-9 items-center gap-2 rounded-md border border-border bg-background px-3 text-sm font-semibold hover:bg-muted disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${analyticsQuery.isFetching ? 'animate-spin' : ''}`} />{a.refresh}
          </button>
        </div>
      </header>

      {(analyticsQuery.isError || Boolean(data?.failedSections.length)) && (
        <div role="alert" className="flex shrink-0 items-center justify-between gap-3 rounded-md border border-destructive/40 bg-destructive/5 px-3 py-2 text-sm">
          <span>{a.partialData}</span>
          <button type="button" onClick={() => void analyticsQuery.refetch()} disabled={analyticsQuery.isFetching} className="text-primary disabled:opacity-60">{t.common.retry}</button>
        </div>
      )}
      {!analyticsQuery.isError && !data?.failedSections.length && <>
      <section className="grid min-w-0 shrink-0 gap-2 sm:grid-cols-2 lg:grid-cols-4" aria-label={a.keyMetrics}>
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div key={kpi.label} className="min-w-0 overflow-hidden rounded-md border border-border bg-card p-2.5">
              <div className="flex min-w-0 items-start justify-between gap-2">
                <div className="min-w-0"><p className="truncate text-sm text-muted-foreground">{kpi.label}</p><p className="mt-0.5 truncate text-xl font-bold tabular-nums">{data?.failedSections.length ? '--' : kpi.value}</p><p className="truncate text-xs text-muted-foreground">{data?.failedSections.length ? '--' : kpi.detail}</p></div>
                <Icon className={`h-4 w-4 shrink-0 ${kpi.tone}`} />
              </div>
            </div>
          );
        })}
      </section>

      <div className="grid min-h-0 min-w-0 flex-1 gap-2 overflow-hidden lg:grid-cols-12">
        <main className="grid min-h-0 min-w-0 gap-2 overflow-hidden lg:col-span-7 lg:grid-rows-[minmax(0,1.05fr)_minmax(0,0.95fr)]">
          <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-md border border-border bg-card p-3">
            <div className="flex shrink-0 items-start justify-between gap-3">
              <div className="min-w-0"><h2 className="truncate text-sm font-semibold">{a.learningTrend}</h2><p className="truncate text-xs text-muted-foreground">{a.learningTrendDesc}</p></div>
              {periodTrend !== null && (
                <span className={`flex shrink-0 items-center gap-1 text-sm font-semibold ${periodTrend >= 0 ? 'text-emerald-500' : 'text-destructive'}`}>
                  {periodTrend >= 0 ? <ArrowUpRight className="h-4 w-4" /> : <ArrowDownRight className="h-4 w-4" />}{periodTrend > 0 ? '+' : ''}{periodTrend}%
                </span>
              )}
            </div>
            <div className="mt-2 min-h-0 flex-1">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={data?.failedSections.length ? [] : trendData} margin={{ top: 6, right: 0, left: -24, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="hsl(var(--border))" />
                  <XAxis dataKey="label" tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }} axisLine={false} tickLine={false} />
                  <YAxis yAxisId="count" allowDecimals={false} tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }} axisLine={false} tickLine={false} />
                  <YAxis yAxisId="score" orientation="right" domain={[0, 100]} hide />
                  <Tooltip contentStyle={{ borderRadius: 6, borderColor: 'hsl(var(--border))', background: 'hsl(var(--popover))', fontSize: 12 }} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar yAxisId="count" name={a.activities} dataKey="activity" fill="#3b82f6" radius={[3, 3, 0, 0]} />
                  <Line yAxisId="score" name={a.quizScore} dataKey="quizScore" connectNulls stroke="#10b981" strokeWidth={2} dot={{ r: 2 }} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </section>

          <div className="grid min-h-0 min-w-0 gap-2 overflow-hidden md:grid-cols-2">
            <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-md border border-border bg-card p-3">
              <div className="flex shrink-0 items-center justify-between gap-3"><h2 className="text-sm font-semibold">{a.assessment}</h2><span className="rounded-full bg-primary/10 px-2 py-0.5 text-sm font-semibold text-primary">{data?.failedSections.length ? '--' : `${studyScore}/100`}</span></div>
              <div className="mt-2 flex items-center gap-3 border-b border-border pb-2">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-primary/10"><BookOpenCheck className="h-4 w-4 text-primary" /></span>
                <div className="min-w-0"><p className="truncate text-sm font-semibold">{data?.failedSections.length ? '--' : assessment}</p><p className="truncate text-xs text-muted-foreground">{a.scoreFormula}</p></div>
              </div>
              <div className="scrollbar-thin min-h-0 flex-1 overflow-y-auto pt-2 text-sm">
                {strongestQuiz && <button type="button" onClick={() => { setReviewMode('quiz'); setRequestedQuizId(strongestQuiz.quiz.id); }} className="flex w-full min-w-0 items-center gap-2 py-1.5 text-left hover:text-primary"><CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" /><span className="min-w-0 flex-1 truncate">{a.strongest}: {strongestQuiz.quiz.title}</span><b>{Math.round(strongestQuiz.average)}%</b></button>}
                {weakestQuiz && <button type="button" onClick={() => { setReviewMode('quiz'); setRequestedQuizId(weakestQuiz.quiz.id); }} className="flex w-full min-w-0 items-center gap-2 py-1.5 text-left hover:text-primary"><Target className="h-4 w-4 shrink-0 text-amber-500" /><span className="min-w-0 flex-1 truncate">{a.focusNext}: {weakestQuiz.quiz.title}</span><b>{Math.round(weakestQuiz.average)}%</b></button>}
                <button type="button" onClick={() => setReviewMode('flashcards')} className="flex w-full min-w-0 items-center gap-2 py-1.5 text-left hover:text-primary"><Layers3 className="h-4 w-4 shrink-0 text-violet-500" /><span className="min-w-0 flex-1 truncate">{a.cardsDue}</span><b>{dueCards}</b></button>
                <button type="button" onClick={() => navigate('/knowledge')} className="flex w-full min-w-0 items-center gap-2 py-1.5 text-left hover:text-primary"><FileText className="h-4 w-4 shrink-0 text-blue-500" /><span className="min-w-0 flex-1 truncate">{a.readyMaterials}</span><b>{readyDocuments}/{documents.length}</b></button>
                <button type="button" onClick={() => navigate('/memory')} className="flex w-full min-w-0 items-center gap-2 py-1.5 text-left hover:text-primary"><Brain className="h-4 w-4 shrink-0 text-cyan-500" /><span className="min-w-0 flex-1 truncate">{a.memoryFacts}</span><b>{data?.memory.totalFacts || 0}</b></button>
              </div>
            </section>

            <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-md border border-border bg-card">
              <div className="shrink-0 border-b border-border px-3 py-2.5"><h2 className="text-sm font-semibold">{a.learningHistory}</h2><p className="truncate text-xs text-muted-foreground">{a.learningHistoryDesc}</p></div>
              <div className="scrollbar-thin min-h-0 flex-1 overflow-y-auto">
                {eventsInRange.map((event) => {
                  const Icon = event.icon;
                  return (
                    <button key={event.id} type="button" onClick={() => openEvent(event)} className="flex w-full min-w-0 items-center gap-2.5 border-b border-border px-3 py-2 text-left last:border-b-0 hover:bg-muted/40">
                      <Icon className={`h-4 w-4 shrink-0 ${event.tone}`} />
                      <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{event.title}</p><p className="truncate text-xs text-muted-foreground">{event.detail}</p></div>
                      <time className="shrink-0 text-[11px] text-muted-foreground">{formatDateTime(event.timestamp)}</time>
                    </button>
                  );
                })}
                {!eventsInRange.length && <p className="px-3 py-8 text-center text-sm text-muted-foreground">{a.noLearningHistory}</p>}
              </div>
            </section>
          </div>
        </main>

        <aside className="min-h-0 min-w-0 overflow-hidden lg:col-span-5">
          <LearningReviewPanel
            quizzes={quizzes}
            decks={decks}
            initialMode={reviewMode}
            initialDeckId={requestedDeckId}
            initialQuizId={requestedQuizId}
            onQuizUpdated={updateQuiz}
            onDeckUpdated={updateDeck}
          />
        </aside>
      </div>
      </>}
    </div>
  );
};

export default Analytics;
