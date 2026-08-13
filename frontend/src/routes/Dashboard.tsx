import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ResponsiveContainer, BarChart, Bar, Tooltip, LineChart, Line } from 'recharts';
import {
  Brain,
  CalendarDays,
  CheckCircle2,
  Clock3,
  FileText,
  Layers3,
  MessageSquareText,
  NotebookPen,
  RefreshCw,
  Sparkles,
  Target,
} from 'lucide-react';
import { apiClient, type Document, type StudyFlashcardDeck, type StudyQuizSet } from '@/lib/api';
import { useI18n } from '@/lib/i18n';

type MemoryStats = {
  totalFacts: number;
  totalTriples: number;
  avgImportance: number;
};

const readyStatuses = new Set(['READY', 'READY_BASIC', 'READY_ENRICHED', 'INDEXED']);

const getDocumentTitle = (doc: Document) => doc.title || doc.name || doc.originalName || 'Untitled';
const normalizeStatus = (status?: string) => String(status || '').toUpperCase();
const isReady = (doc: Document) => readyStatuses.has(normalizeStatus(doc.status));
const formatDate = (value?: string) => {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleString();
};

const Dashboard = () => {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [workspaceId, setWorkspaceId] = useState<string | null>(() => localStorage.getItem('currentWorkspaceId'));
  const [documents, setDocuments] = useState<Document[]>([]);
  const [quizzes, setQuizzes] = useState<StudyQuizSet[]>([]);
  const [decks, setDecks] = useState<StudyFlashcardDeck[]>([]);
  const [memoryStats, setMemoryStats] = useState<MemoryStats>({ totalFacts: 0, totalTriples: 0, avgImportance: 0 });
  const [loading, setLoading] = useState(false);

  const loadDashboard = async () => {
    setLoading(true);
    try {
      let ws = workspaceId || localStorage.getItem('currentWorkspaceId');
      if (!ws) {
        const workspaces = await apiClient.getWorkspaces();
        ws = workspaces[0]?.id || null;
        if (ws) {
          localStorage.setItem('currentWorkspaceId', ws);
          setWorkspaceId(ws);
        }
      }
      if (!ws) return;

      const [docs, quizItems, deckItems, memStats] = await Promise.all([
        apiClient.getDocuments(ws, { includeArchived: false }).catch(() => []),
        apiClient.listStudyQuizzes(ws).catch(() => []),
        apiClient.listStudyFlashcards(ws).catch(() => []),
        apiClient.getMemoryStats({ entityId: 'user', workspaceId: ws }).catch(() => ({ totalFacts: 0, totalTriples: 0, avgImportance: 0 })),
      ]);

      setDocuments(docs);
      setQuizzes(quizItems);
      setDecks(deckItems);
      setMemoryStats(memStats);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const readyDocs = useMemo(() => documents.filter(isReady), [documents]);
  const processingDocs = useMemo(() => documents.filter((doc) => !isReady(doc) && !['FAILED', 'ERROR'].includes(normalizeStatus(doc.status))), [documents]);
  const failedDocs = useMemo(() => documents.filter((doc) => ['FAILED', 'ERROR'].includes(normalizeStatus(doc.status))), [documents]);
  const cardsCount = decks.reduce((total, deck) => total + deck.cards.length, 0);
  const questionsCount = quizzes.reduce((total, quiz) => total + quiz.questions.length, 0);
  const latestMaterials = [...documents]
    .sort((a, b) => new Date(b.updatedAt || b.createdAt || 0).getTime() - new Date(a.updatedAt || a.createdAt || 0).getTime())
    .slice(0, 5);
  const latestPractice = [...quizzes, ...decks]
    .sort((a, b) => new Date((b as any).updatedAt || (b as any).createdAt || 0).getTime() - new Date((a as any).updatedAt || (a as any).createdAt || 0).getTime())
    .slice(0, 5);

  const weeklyData = useMemo(() => {
    const days = Array.from({ length: 7 }, (_, index) => {
      const date = new Date();
      date.setDate(date.getDate() - (6 - index));
      return {
        label: date.toLocaleDateString(undefined, { weekday: 'short' }),
        docs: 0,
        practice: 0,
        notes: 0,
      };
    });

    documents.forEach((doc) => {
      const day = new Date(doc.createdAt || doc.updatedAt || 0).toLocaleDateString(undefined, { weekday: 'short' });
      const item = days.find((entry) => entry.label === day);
      if (item) item.docs += 1;
    });
    [...quizzes, ...decks].forEach((item: any) => {
      const day = new Date(item.createdAt || item.updatedAt || 0).toLocaleDateString(undefined, { weekday: 'short' });
      const entry = days.find((d) => d.label === day);
      if (entry) entry.practice += 1;
    });
    days[days.length - 1].notes = memoryStats.totalFacts;
    return days;
  }, [decks, documents, memoryStats.totalFacts, quizzes]);

  const learningScore = Math.min(100, Math.round(
    readyDocs.length * 8
    + quizzes.length * 8
    + decks.length * 7
    + Math.min(memoryStats.totalFacts, 30)
  ));

  const statCards = [
    { label: 'Học liệu sẵn sàng', value: readyDocs.length, hint: `${processingDocs.length} đang xử lý`, icon: FileText, tone: 'text-blue-500', to: '/knowledge' },
    { label: 'Quiz', value: quizzes.length, hint: `${questionsCount} câu hỏi`, icon: CheckCircle2, tone: 'text-emerald-500', to: '/transformations?tab=quiz' },
    { label: 'Flashcard', value: decks.length, hint: `${cardsCount} thẻ`, icon: Layers3, tone: 'text-violet-500', to: '/transformations?tab=flashcards' },
    { label: 'Sổ tay', value: memoryStats.totalFacts, hint: `${memoryStats.totalTriples} quan hệ`, icon: NotebookPen, tone: 'text-cyan-500', to: '/memory' },
  ];

  const nextActions = [
    {
      title: 'Hỏi bài theo học liệu',
      desc: 'Chat với nguồn, citation và bộ nhớ học tập.',
      icon: MessageSquareText,
      to: '/chat',
    },
    {
      title: 'Tạo đề thi thử',
      desc: 'Sinh đề giống đề thật từ tài liệu đã chọn.',
      icon: Target,
      to: '/transformations?tab=mock_exam',
    },
    {
      title: 'Tạo kế hoạch học',
      desc: 'Lên lịch ôn 7 ngày theo nguồn hiện có.',
      icon: CalendarDays,
      to: '/transformations?tab=study_plan',
    },
    {
      title: 'Gia sư Socratic',
      desc: 'Ôn bài bằng câu hỏi gợi mở từng bước.',
      icon: Brain,
      to: '/transformations?tab=socratic_tutor',
    },
  ];

  return (
    <div className="flex h-[calc(100vh-5rem)] flex-col gap-2 overflow-hidden">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold leading-tight">{t.dashboard?.continueLearning || 'Tổng quan học tập'}</h1>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Theo dõi học liệu, quiz, flashcard, sổ tay và việc học tiếp theo trong một nơi.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadDashboard()}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-3 py-2 text-xs font-semibold transition hover:bg-muted disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Làm mới
        </button>
      </div>

      <div className="grid min-h-0 flex-1 grid-cols-12 gap-2 overflow-hidden">
        <section className="col-span-12 flex min-h-0 flex-col gap-2 lg:col-span-8">
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            {statCards.map((card) => {
              const Icon = card.icon;
              return (
                <button
                  key={card.label}
                  onClick={() => navigate(card.to)}
                  className="rounded-xl border border-border bg-card p-3 text-left transition hover:border-primary/40 hover:bg-primary/5"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-xs text-muted-foreground">{card.label}</p>
                      <p className="mt-1 text-2xl font-bold">{card.value}</p>
                      <p className="mt-1 text-xs text-muted-foreground">{card.hint}</p>
                    </div>
                    <Icon className={`h-5 w-5 ${card.tone}`} />
                  </div>
                </button>
              );
            })}
          </div>

          <div className="grid min-h-0 flex-1 grid-cols-1 gap-2 xl:grid-cols-5">
            <div className="flex min-h-0 flex-col rounded-xl border border-border bg-card p-3 xl:col-span-3">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h2 className="text-sm font-semibold">Tiếp tục học</h2>
                  <p className="text-xs text-muted-foreground">Gợi ý thao tác học tập có thể làm ngay.</p>
                </div>
                <span className="rounded-full bg-primary/10 px-2 py-1 text-xs font-bold text-primary">{learningScore}% sẵn sàng</span>
              </div>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                {nextActions.map((action) => {
                  const Icon = action.icon;
                  return (
                    <button
                      key={action.to}
                      onClick={() => navigate(action.to)}
                      className="rounded-xl border border-border bg-background p-3 text-left transition hover:border-primary/40 hover:bg-muted/60"
                    >
                      <Icon className="h-4 w-4 text-primary" />
                      <p className="mt-2 text-sm font-semibold">{action.title}</p>
                      <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">{action.desc}</p>
                    </button>
                  );
                })}
              </div>
              <div className="mt-3 min-h-0 flex-1 rounded-xl border border-border bg-background p-3">
                <div className="mb-2 flex items-center justify-between">
                  <h3 className="text-sm font-semibold">Nhịp học 7 ngày</h3>
                  <Clock3 className="h-4 w-4 text-muted-foreground" />
                </div>
                <div className="h-44">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={weeklyData}>
                      <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
                      <Line type="monotone" dataKey="docs" stroke="#3b82f6" strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="practice" stroke="#22c55e" strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="notes" stroke="#a855f7" strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            <div className="flex min-h-0 flex-col rounded-xl border border-border bg-card p-3 xl:col-span-2">
              <h2 className="text-sm font-semibold">Học liệu gần đây</h2>
              <div className="scrollbar-thin mt-3 min-h-0 flex-1 space-y-2 overflow-y-auto">
                {latestMaterials.map((doc) => (
                  <button
                    key={doc.id}
                    onClick={() => navigate(`/knowledge?docId=${doc.id}`)}
                    className="w-full rounded-xl border border-border bg-background p-3 text-left transition hover:bg-muted/60"
                  >
                    <div className="flex items-start gap-2">
                      <FileText className="mt-0.5 h-4 w-4 text-primary" />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold">{getDocumentTitle(doc)}</p>
                        <p className="mt-1 text-xs text-muted-foreground">{doc.chunkCount || 0} chunks • {formatDate(doc.updatedAt || doc.createdAt)}</p>
                      </div>
                    </div>
                  </button>
                ))}
                {!latestMaterials.length && (
                  <div className="rounded-xl border border-dashed border-border p-5 text-center text-sm text-muted-foreground">
                    Chưa có học liệu. Hãy tải file hoặc thêm nguồn web trong Kho học liệu.
                  </div>
                )}
              </div>
            </div>
          </div>
        </section>

        <aside className="col-span-12 flex min-h-0 flex-col gap-2 lg:col-span-4">
          <div className="rounded-xl border border-border bg-card p-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-primary" />
              <h2 className="text-sm font-semibold">Tổng quan tiến độ</h2>
            </div>
            <div className="mt-3 h-32 rounded-xl bg-muted/30 p-2">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={[
                  { name: 'Ready', value: readyDocs.length },
                  { name: 'Process', value: processingDocs.length },
                  { name: 'Failed', value: failedDocs.length },
                  { name: 'Quiz', value: quizzes.length },
                  { name: 'Cards', value: decks.length },
                ]}>
                  <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
                  <Bar dataKey="value" fill="#3b82f6" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="flex min-h-0 flex-1 flex-col rounded-xl border border-border bg-card p-3">
            <h2 className="text-sm font-semibold">Ôn tập gần đây</h2>
            <div className="scrollbar-thin mt-3 min-h-0 flex-1 space-y-2 overflow-y-auto">
              {latestPractice.map((item: any) => {
                const isQuiz = 'questions' in item;
                return (
                  <button
                    key={`${isQuiz ? 'quiz' : 'deck'}-${item.id}`}
                    onClick={() => navigate(`/transformations?tab=${isQuiz ? 'quiz' : 'flashcards'}`)}
                    className="w-full rounded-xl border border-border bg-background p-3 text-left transition hover:bg-muted/60"
                  >
                    <div className="flex items-start gap-2">
                      {isQuiz ? <CheckCircle2 className="mt-0.5 h-4 w-4 text-emerald-500" /> : <Layers3 className="mt-0.5 h-4 w-4 text-violet-500" />}
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold">{item.title}</p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          {isQuiz ? `${item.questions.length} câu hỏi` : `${item.cards.length} thẻ`} • {formatDate(item.updatedAt || item.createdAt)}
                        </p>
                      </div>
                    </div>
                  </button>
                );
              })}
              {!latestPractice.length && (
                <div className="rounded-xl border border-dashed border-border p-5 text-center text-sm text-muted-foreground">
                  Chưa có quiz hoặc flashcard.
                </div>
              )}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
};

export default Dashboard;

