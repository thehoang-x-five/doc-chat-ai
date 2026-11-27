import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, BookOpen, CalendarDays, Columns3, FileText, Layers3, NotebookPen, Plus, RefreshCw, Search, Target, UserRound, X } from 'lucide-react';
import { LearningCard } from '@/components/deeptutor/LearningCard';
import { LearningReviewPanel } from '@/components/study/LearningReviewPanel';
import { LearningArtifactPractice } from '@/components/study/LearningArtifactPractice';
import { LearningProfile } from '@/components/learning/LearningProfile';
import { LearningItemActions } from '@/components/learning/LearningItemActions';
import { NotebookSidebar, type NotebookDraftRequest } from '@/components/notebook/NotebookSidebar';
import { StudyDock } from '@/components/workspace/StudyDock';
import { StudyResultTabs } from '@/components/study/StudyResultTabs';
import type { StudyActivity } from '@/lib/workspaceStudy';
import { closeLearningTab, learningTab, learningTabParams, requestedLearningTab } from '@/lib/learningTabs';
import { useIsMobile } from '@/hooks/use-mobile';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { apiClient, type PersonalLearnerProfile, type StudyFlashcardDeck, type StudyQuizSet } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { useAuth } from '@/lib/auth';
import { QUERY_KEYS, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';
import { artifactLearningState, cardNeedsReview, learningArtifactTypes, learningAttempts } from '@/lib/learningProgress';
import { LearningPlanner, type LearningLink } from '@/components/learning/LearningPlanner';
import './learning.css';

type LearningData = { quizzes: StudyQuizSet[]; decks: StudyFlashcardDeck[]; profile: PersonalLearnerProfile | null; failed: string[] };
type RecordItem = { id: string; title: string; kind: string; timestamp?: string; observedAt?: string; score?: number; due: number; detail: string; completed: boolean; selfReported?: boolean };

async function loadLearningData(workspaceId: string, userId: string): Promise<LearningData> {
  const failed: string[] = [];
  const capture = async <T,>(name: string, promise: Promise<T>, fallback: T) => {
    try { return await promise; } catch { failed.push(name); return fallback; }
  };
  const [quizzes, decks, profile] = await Promise.all([
    capture('quiz', apiClient.listStudyQuizzes(workspaceId), [] as StudyQuizSet[]),
    capture('flashcards', apiClient.listStudyFlashcards(workspaceId), [] as StudyFlashcardDeck[]),
    capture('profile', apiClient.getPersonalLearnerProfile(workspaceId).then(result => {
      if (result.user_id !== userId || result.workspace_id !== workspaceId) throw new Error('Profile scope mismatch');
      return result;
    }), null),
  ]);
  return { quizzes, decks, profile, failed };
}

export default function Learning({ active = true }: { active?: boolean }) {
  const { user } = useAuth();
  const { workspaceId } = useWorkspace();
  return <LearningLibrary key={`${user?.id}:${workspaceId}`} active={active} workspaceId={workspaceId} userId={user?.id || ''} />;
}

function LearningLibrary({ workspaceId, userId, active }: { workspaceId: string | null; userId: string; active: boolean }) {
  const { t, language } = useI18n();
  const p = t.learningProgress;
  const vi = language === 'vi';
  const tr = (vn: string, en: string) => vi ? vn : en;
  const client = useQueryClient();
  const [routeParams, setParams] = useSearchParams();
  const cachedParams = useRef(routeParams);
  if (active) cachedParams.current = routeParams;
  const params = cachedParams.current;
  const activeRef = useRef(active); activeRef.current = active;
  const routerNavigate = useNavigate();
  const mobileStudio = useIsMobile(1100);
  const requestedTab = useMemo(() => requestedLearningTab(params), [params]);
  const [openTabs, setOpenTabs] = useState(() => requestedTab ? [requestedTab] : []);
  const lastActiveTab = useRef(requestedTab);
  useEffect(() => {
    if (requestedTab) {
      lastActiveTab.current = requestedTab;
      setOpenTabs(tabs => tabs.some(tab => tab.key === requestedTab.key) ? tabs : [...tabs, requestedTab]);
    } else if (active && lastActiveTab.current) {
      setParams(current => learningTabParams(current, lastActiveTab.current), { replace: true });
    }
  }, [requestedTab, active, setParams]);
  const tabs = requestedTab && !openTabs.some(tab => tab.key === requestedTab.key) ? [...openTabs, requestedTab] : openTabs;
  const [showExerciseList, setShowExerciseList] = useState(() => !['quiz', 'deck', 'artifact'].some(key => params.has(key)));
  const panel = params.get('panel') === 'calendar' ? 'calendar' : params.get('panel') === 'tasks' ? 'tasks' : null;
  const studioOpen = params.get('study') === '1';
  const notebookOpen = params.get('panel') === 'notebook';
  useEffect(() => {
    if (!active || params.get('panel') !== 'research') return;
    setParams(current => {
      const value = new URLSearchParams(current);
      if (value.get('panel') === 'research') value.delete('panel');
      return value;
    }, { replace: true });
  }, [active, params, setParams]);
  const [notebookRequest, setNotebookRequest] = useState<NotebookDraftRequest>();
  const guardRef = useRef<(() => boolean) | null>(null);
  const navigate = (to: string) => { if (!guardRef.current || guardRef.current()) routerNavigate(to); };
  const changePanel = (next: 'calendar' | 'tasks' | 'profile' | 'studio' | 'notebook' | null) => {
    if (guardRef.current && !guardRef.current()) return false;
    setParams(current => {
      const value = new URLSearchParams(current);
      value.delete('panel'); value.delete('study');
      if (['profile', 'statistics'].includes(value.get('view') || '')) value.delete('view');
      if (value.get('section') === 'overview') value.delete('section');
      if (next === 'studio') value.set('study', '1');
      else if (next === 'profile') value.set('view', 'profile');
      else if (next) value.set('panel', next);
      return value;
    }, { replace: true });
    return true;
  };
  const requestNotebook = () => {
    if (changePanel('notebook')) setNotebookRequest({ id: crypto.randomUUID(), markdown: '' });
  };
  const [kind, setKind] = useState('all');
  const [search, setSearch] = useState('');
  const [limit, setLimit] = useState(12);
  const locale = vi ? 'vi-VN' : 'en-US';
  const scope = useMemo(() => [...QUERY_KEYS.learningAnalytics(workspaceId || 'none'), userId], [workspaceId, userId]);
  const dataKey = [...scope, 'practice'];
  const data = useQuery({ queryKey: dataKey, queryFn: () => loadLearningData(workspaceId!, userId), enabled: Boolean(workspaceId && userId) });
  useEffect(() => {
    if (!active) return;
    void client.invalidateQueries({ queryKey: scope });
    void client.invalidateQueries({ queryKey: ['learning-artifact', workspaceId, userId] });
  }, [active, client, scope, workspaceId, userId]);
  const artifacts = useInfiniteQuery({ queryKey: [...scope, 'artifacts'], initialPageParam: 0,
    queryFn: ({ pageParam }) => apiClient.listStudyArtifactSummaries(workspaceId!, 100, pageParam),
    getNextPageParam: (last, pages) => { const loaded = pages.reduce((sum, page) => sum + page.items.length, 0); return last.items.length && loaded < last.total ? loaded : undefined; },
    enabled: Boolean(workspaceId && userId),
  });
  const refresh = () => {
    void client.invalidateQueries({ queryKey: scope });
    void client.invalidateQueries({ queryKey: ['learning-artifact', workspaceId, userId] });
    void client.invalidateQueries({ queryKey: QUERY_KEYS.transformations(workspaceId || '') });
  };
  useEffect(() => {
    const changed = (event: Event) => {
      const id = (event as CustomEvent<{ workspaceId?: string }>).detail?.workspaceId;
      if (!id || id === workspaceId) void client.invalidateQueries({ queryKey: scope });
    };
    window.addEventListener(WORKSPACE_DATA_CHANGED_EVENT, changed);
    return () => window.removeEventListener(WORKSPACE_DATA_CHANGED_EVENT, changed);
  }, [scope, client, workspaceId]);
  const practicing = Boolean(requestedTab);
  const view = practicing ? 'practice' : 'home';
  const profileOpen = params.get('view') === 'profile' || params.get('view') === 'statistics' || params.get('section') === 'overview';
  const setProfileOpen = (open: boolean) => changePanel(open ? 'profile' : null);
  const openRecord = (record: StudyActivity) => {
    if (guardRef.current && !guardRef.current()) return;
    setShowExerciseList(false);
    const tab = learningTab(record);
    setOpenTabs(current => current.some(item => item.key === tab.key) ? current : [...current, tab]);
    routerNavigate(`/learning?${learningTabParams(params, tab)}`);
  };
  const openStudioActivity = useCallback((activity: StudyActivity) => {
    if (!activeRef.current) return;
    if (guardRef.current && !guardRef.current()) return;
    const tab = learningTab(activity);
    setOpenTabs(current => current.some(item => item.key === tab.key) ? current : [...current, tab]);
    setShowExerciseList(false);
    setParams(current => {
      const next = learningTabParams(current, tab);
      if (mobileStudio) next.delete('study');
      return next;
    });
    void client.invalidateQueries({ queryKey: scope });
  }, [setParams, mobileStudio, client, scope]);
  const updateTabTitle = useCallback((id: string, title: string) => {
    setOpenTabs(current => current.map(tab => tab.id === id && tab.title !== title ? { ...tab, title } : tab));
  }, []);
  const closeTab = (key: string) => {
    if (key === requestedTab?.key && guardRef.current && !guardRef.current()) return;
    const next = closeLearningTab(tabs, key, requestedTab?.key || null);
    setOpenTabs(next.tabs);
    if (key === requestedTab?.key) {
      lastActiveTab.current = next.active;
      if (!next.active) setShowExerciseList(true);
      routerNavigate(`/learning?${learningTabParams(params, next.active)}`, { replace: true });
    }
  };
  const closeAllTabs = () => {
    if (guardRef.current && !guardRef.current()) return;
    lastActiveTab.current = null;
    setOpenTabs([]); setShowExerciseList(true);
    setParams(current => learningTabParams(current, null), { replace: true });
  };
  const label = (value: string) => value === 'all' ? p.all : value === 'profile' ? p.profile : value === 'artifact' ? p.sourceArtifacts
    : t.transformations.tasks[value as keyof typeof t.transformations.tasks]?.shortTitle || value;
  const date = (timestamp?: string) => timestamp && Number.isFinite(Date.parse(timestamp)) ? new Date(timestamp).toLocaleDateString(locale, { day: '2-digit', month: 'short' }) : '';
  const quizzes = data.data?.quizzes || [];
  const decks = data.data?.decks || [];
  const summaries = [...new Map((artifacts.data?.pages.flatMap(page => page.items) || []).filter(item => item.workspaceId === workspaceId).map(item => [item.id, item])).values()];
  const records: RecordItem[] = [
    ...quizzes.map(quiz => {
      const attempts = learningAttempts(quiz.meta).filter(attempt => Date.parse(attempt.completedAt) <= Date.now()).sort((a, b) => Date.parse(b.completedAt) - Date.parse(a.completedAt));
      return { id: quiz.id, title: quiz.title, kind: 'quiz', due: 0, timestamp: quiz.createdAt, observedAt: attempts[0]?.completedAt, score: attempts[0]?.percentage, completed: attempts.length > 0,
        detail: `${quiz.questions.length} ${p.questions} · ${attempts.length ? `${attempts.length} ${p.attempts}` : p.noAttempt}` };
    }),
    ...decks.map(deck => {
      const known = deck.cards.filter(card => card.status === 'known').length;
      const observedAt = deck.cards.map(card => card.lastReviewedAt).filter((value): value is string => Boolean(value) && Number.isFinite(Date.parse(value!)) && Date.parse(value!) <= Date.now()).sort((a, b) => Date.parse(b) - Date.parse(a))[0];
      return { id: deck.id, title: deck.title, kind: 'flashcards', timestamp: deck.createdAt, observedAt, due: deck.cards.filter(card => cardNeedsReview(card)).length, completed: deck.cards.length > 0 && known === deck.cards.length,
        detail: `${known}/${deck.cards.length} ${p.remembered}` };
    }),
    ...summaries.map(item => {
      const state = artifactLearningState(item);
      const details = [label(item.artifactType), state.answered ? `${state.answered} ${p.responsesSaved}` : '', state.checked ? `${state.checked} ${p.itemsChecked}` : '', state.selfReported ? p.selfReported : state.submitted ? p.submitted : ''].filter(Boolean);
      return { id: item.id, title: item.title, kind: item.artifactType, timestamp: item.createdAt, observedAt: state.observedAt, due: 0, completed: state.state === 'completed', selfReported: state.selfReported, detail: details.join(' · ') };
    }),
  ].sort((a, b) => (Date.parse(b.observedAt || b.timestamp || '') || 0) - (Date.parse(a.observedAt || a.timestamp || '') || 0));
  const [practiceFilter, setPracticeFilter] = useState('all');
  const activeKind = kind;
  const filtered = records.filter(record => (activeKind === 'all' || record.kind === activeKind)
    && (practiceFilter === 'all' || (practiceFilter === 'due' ? record.due > 0 : record.completed))
    && record.title.toLocaleLowerCase(locale).includes(search.trim().toLocaleLowerCase(locale)));
  const failed = [...(data.data?.failed || []), ...(artifacts.isError ? ['artifact'] : [])];
  const profile = data.data?.profile;
  const loading = Boolean(workspaceId) && (data.isPending || artifacts.isPending);
  const recordRow = (record: RecordItem) => {
    const Icon = record.kind === 'quiz' ? Target : record.kind === 'flashcards' ? Layers3 : FileText;
    return <LearningCard key={`${record.kind}-${record.id}`} kind={record.kind} title={record.title} icon={<Icon size={18} />} onClick={() => openRecord(record)} active={record.id === (params.get('artifact') || params.get('quiz') || params.get('deck'))}
      subtitle={<>{label(record.kind)} · {record.detail}</>}
      trailing={<><time dateTime={record.observedAt || record.timestamp}>{date(record.observedAt || record.timestamp)}</time><span>{record.score !== undefined ? `${Math.round(record.score)}%` : record.due ? `${record.due} ${p.dueCards}` : record.completed ? p.studied : record.observedAt ? p.inProgress : p.noAttempt}</span></>}
      actions={workspaceId && <LearningItemActions activity={record} workspaceId={workspaceId} studied={Boolean(record.selfReported)} onChanged={refresh} onDeleted={() => { closeTab(learningTab(record).key); refresh(); }} />} />;
  };
  const recordList = <section className="learning-section" aria-labelledby="learning-continue-title"><div className="learning-section-heading"><h2 id="learning-continue-title">{tr('Bài học và luyện tập', 'Learning activities')}</h2><span>{filtered.length}</span></div>
    <div className="learning-record-grid">{filtered.slice(0, limit).map(recordRow)}</div>
    {!filtered.length && <p className="learning-empty-inline">{records.length ? p.noResults : p.emptyBody}</p>}
    <footer className="learning-list-footer">
      <span className="learning-data-note">{p.resultsLoaded}: {summaries.length}/{artifacts.data?.pages[0]?.total ?? '—'}</span>
      {filtered.length > limit ? <button type="button" className="learning-secondary" data-learning-show-more onClick={() => setLimit(value => value + 12)}>{p.showMore}</button>
        : artifacts.hasNextPage && <button type="button" className="learning-secondary" data-learning-load-older disabled={artifacts.isFetchingNextPage} onClick={() => void artifacts.fetchNextPage()}>{p.loadOlder}</button>}
    </footer>
  </section>;
  const updateQuiz = (updated: StudyQuizSet) => { client.setQueryData<LearningData>(dataKey, old => old ? { ...old, quizzes: old.quizzes.map(quiz => quiz.id === updated.id ? updated : quiz) } : old); refresh(); };
  const updateDeck = (updated: StudyFlashcardDeck) => { client.setQueryData<LearningData>(dataKey, old => old ? { ...old, decks: old.decks.map(deck => deck.id === updated.id ? updated : deck) } : old); refresh(); };
  const activeRecord = records.find(record => record.id === requestedTab?.id);
  const resultTabs = tabs.map(tab => ({ id: tab.key, title: records.find(record => record.id === tab.id)?.title || tab.title || tr('Đang tải bài học…', 'Loading activity…') }));

  const links: LearningLink[] = [
    ...records.map(record => ({ id: record.id, title: record.title, kind: record.kind === 'quiz' ? 'quiz' as const : record.kind === 'flashcards' ? 'flashcards' as const : 'artifact' as const })),
    ...(profile?.goals || []).map(goal => ({ id: goal.id, title: goal.title, kind: 'goal' as const })),
  ];

  const libraryToolbar = <div className="learning-record-toolbar"><label className="learning-search"><Search size={15} /><input value={search} aria-label={p.search} placeholder={p.search} onChange={event => { setSearch(event.target.value); setLimit(12); }} /></label>
    <Select value={activeKind} onValueChange={value => { setKind(value); setLimit(12); }}><SelectTrigger className="learning-type-select" aria-label={tr('Lọc loại kết quả', 'Filter result type')}><SelectValue /></SelectTrigger><SelectContent>{['all', 'quiz', 'flashcards', ...learningArtifactTypes].map(value => <SelectItem value={value} key={value}>{label(value)}</SelectItem>)}</SelectContent></Select>
  </div>;

  return <div className="learning-workspace"><div className="learning-hub" data-learning-view={view}>
    <div className="learning-content" id="learning-study-panel">
    <header className="learning-header">
      <div className="learning-heading"><BookOpen size={16} /><button type="button" onClick={() => navigate('/learning')}>{p.title}</button>{practicing && <><span>/</span><h1 title={activeRecord?.title || p.practice}>{practicing ? activeRecord?.title || p.practice : p.practice}</h1></>}{!practicing && <h1 className="sr-only">{p.title}</h1>}</div>
      <div className="learning-header-actions">
        <button type="button" data-learning-calendar className="learning-icon-button" aria-pressed={panel === 'calendar'} title={tr('Lịch học', 'Study calendar')} aria-label={tr('Lịch học', 'Study calendar')} onClick={() => changePanel(panel === 'calendar' ? null : 'calendar')}><CalendarDays size={16} /></button>
        <button type="button" data-learning-tasks className="learning-icon-button" aria-pressed={panel === 'tasks'} title={tr('Việc học', 'Study work')} aria-label={tr('Việc học', 'Study work')} onClick={() => changePanel(panel === 'tasks' ? null : 'tasks')}><Columns3 size={16} /></button>
        <button type="button" className="learning-icon-button" aria-pressed={profileOpen} onClick={() => setProfileOpen(!profileOpen)} title={p.profile} aria-label={p.profile}><UserRound size={16} /></button>
        <button type="button" className="learning-icon-button" data-learning-notebook aria-pressed={notebookOpen} title={tr('Trang Sổ tay mới', 'New notebook page')} aria-label={tr('Trang Sổ tay mới', 'New notebook page')} onClick={() => notebookOpen ? changePanel(null) : requestNotebook()}><NotebookPen size={16} /></button>
        <button className="learning-icon-button" type="button" title={t.analytics.refresh} aria-label={t.analytics.refresh} onClick={refresh} disabled={data.isFetching || artifacts.isFetching}><RefreshCw size={16} /></button>
        {workspaceId && <button type="button" className="learning-icon-button" data-learning-create aria-pressed={studioOpen} onClick={() => changePanel(studioOpen ? null : 'studio')} title={p.createMore} aria-label={p.createMore}><Plus size={16} /></button>}
      </div>
    </header>
    <div className="learning-body learning-split-body">
      {(failed.length > 0 || data.isError) && <div className="learning-data-alert" role="alert"><span>{p.failed}: {failed.map(label).join(', ') || p.continueLearning}</span><button type="button" onClick={refresh}>{t.common.retry}</button></div>}
      {!workspaceId ? <p className="learning-empty-inline">{t.analytics.noWorkspace}</p> : loading ? <div className="learning-loading" role="status"><RefreshCw size={16} className="animate-spin" />{t.analytics.loading}</div> : <div className="learning-exercise-layout" data-detail-open={practicing && !showExerciseList}>
        <aside className="learning-exercise-list" aria-label={tr('Danh sách bài học', 'Learning activities')} data-learning-exercise-list>
          {libraryToolbar}
          <div className="learning-practice-filters" role="group" aria-label={tr('Trạng thái luyện tập', 'Practice status')}>{['all', 'due', 'done'].map(value => <button key={value} type="button" aria-pressed={practiceFilter === value} onClick={() => { setPracticeFilter(value); setLimit(12); }}>{value === 'all' ? p.all : value === 'due' ? p.needsAttention : p.studied}</button>)}</div>
          {recordList}
        </aside>
        <section className="learning-exercise-detail" data-learning-exercise-detail aria-label={tr('Bài đang học', 'Current activity')}>
          <header className="learning-detail-header" data-learning-detail-header>
            {practicing && <button type="button" className="workspace-icon-button learning-detail-back" data-learning-back onClick={() => setShowExerciseList(true)} aria-label={tr('Quay lại danh sách', 'Back to activities')} title={tr('Quay lại danh sách', 'Back to activities')}><ArrowLeft size={16} /></button>}
            {tabs.length ? <StudyResultTabs items={resultTabs} activeId={requestedTab?.key || null} onSelect={key => { const tab = tabs.find(item => item.key === key); if (tab) openRecord(tab); }} onClose={closeTab} onChat={() => {}} showHome={false} showStudio={false} idPrefix="learning-" label={tr('Các bài đang mở', 'Open activities')} />
              : <h2>{tr('Bài đang học', 'Current activity')}</h2>}
            {tabs.length > 0 && <button type="button" className="workspace-icon-button learning-close-all" data-learning-close-all onClick={closeAllTabs} title={tr('Đóng tất cả tab', 'Close all tabs')} aria-label={tr('Đóng tất cả tab', 'Close all tabs')}><X size={16} /></button>}
          </header>
          {!practicing && <div className="learning-work-empty"><BookOpen size={32} strokeWidth={1.4} /><h2>{tr('Chọn bài học', 'Choose an activity')}</h2></div>}
          {tabs.map(tab => <div key={tab.key} className="learning-detail-scroll" role="tabpanel" id={`learning-panel-${tab.key}`} aria-labelledby={`learning-tab-${tab.key}`} data-learning-tab-panel={tab.key} hidden={requestedTab?.key !== tab.key} tabIndex={0}>
            {tab.parameter === 'artifact' ? <div className="learning-artifact-host"><LearningArtifactPractice artifactId={tab.id} workspaceId={workspaceId} userId={userId} onSaved={refresh} onTitle={updateTabTitle} actionsHost={null} /></div>
              : <div className="learning-practice"><LearningReviewPanel panelId={`learning-review-${tab.key}`} quizzes={quizzes.filter(quiz => quiz.id === tab.id)} decks={decks.filter(deck => deck.id === tab.id)} initialMode={tab.parameter === 'deck' ? 'flashcards' : 'quiz'} initialDeckId={tab.parameter === 'deck' ? tab.id : null} initialQuizId={tab.parameter === 'quiz' ? tab.id : null} onQuizUpdated={updateQuiz} onDeckUpdated={updateDeck} /></div>}
          </div>)}
        </section>
      </div>}
    </div>
    </div>
    </div>
    {notebookOpen && !studioOpen && workspaceId && userId && <aside className="learning-notebook-panel" data-learning-notebook-panel><NotebookSidebar workspaceId={workspaceId} entityId={userId} conversationRecall={false} onClose={() => changePanel(null)} draftRequest={notebookRequest} onDraftRequestHandled={() => setNotebookRequest(undefined)} /></aside>}
    {profileOpen && !panel && !studioOpen && !notebookOpen && <LearningProfile profile={profile} quizzes={data.data?.quizzes} decks={data.data?.decks} loading={data.isPending} error={failed.includes('profile') || data.isError} goalId={params.get('goal')} onGoal={id => setParams(current => { const value = new URLSearchParams(current); value.set('goal', id); return value; }, { replace: true })} onRefresh={refresh} onClose={() => setProfileOpen(false)} guardRef={guardRef} />}
    {panel && !studioOpen && workspaceId && userId && <LearningPlanner key={`${userId}:${workspaceId}`} userId={userId} workspaceId={workspaceId} mode={panel} onClose={() => changePanel(null)} links={links} initialDate={params.get('date') || undefined} guardRef={guardRef} />}
    {studioOpen && workspaceId && <StudyDock key={`${userId}:${workspaceId}`} inline viewerHost={null} onViewChange={() => {}} onOpenActivity={openStudioActivity} onClose={() => changePanel(null)} />}
  </div>;
}
