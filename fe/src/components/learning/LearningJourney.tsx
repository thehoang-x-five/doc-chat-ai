import { useQuery } from '@tanstack/react-query';
import { ArrowUpRight, CheckCircle2, ChevronRight, Circle, Route } from 'lucide-react';
import { Link } from 'react-router-dom';
import { apiClient, type StudyQuizSet, type StudyFlashcardDeck } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { useI18n } from '@/lib/i18n';
import { sessionGeneration } from '@/lib/sessionScope';

type Objective = { id: string; title: string };
type Path = { modules: { id: string; title: string; objectives: Objective[] }[] };
type Session = { id: string; status: string; objective_id: string; resource_id: string;
  resource_kind: 'quiz' | 'flashcards' | 'artifact'; assistance: boolean; started_at?: string; completed_at?: string };
type Journey = { goal_id: string; path: Path | null; draft: Path | null; sessions: Session[];
  progress: Record<string, { assessed: boolean; score: number; satisfied: boolean }> };

export function LearningJourney({ goalId, title, quizzes, decks }: { goalId: string; title: string; quizzes: StudyQuizSet[]; decks: StudyFlashcardDeck[] }) {
  const { user } = useAuth();
  const { workspaceId } = useWorkspace();
  const { language } = useI18n();
  const vi = language === 'vi';
  const tr = (vn: string, en: string) => vi ? vn : en;
  const generation = sessionGeneration();
  const query = useQuery({ queryKey: ['learning-journey', user?.id, generation, workspaceId, goalId], retry: false,
    enabled: Boolean(user && workspaceId), queryFn: async ({ signal }) => {
      const value = await apiClient.request<Journey>(`/api/v1/learning/journeys/${goalId}?workspace_id=${workspaceId}`, { signal, cache: 'no-store' }, true);
      if (value.goal_id !== goalId) throw new Error('Journey scope changed');
      return value;
    } });
  const row = query.isError ? undefined : query.data;
  const objectives = row?.path?.modules.flatMap(module => module.objectives) || [];
  const passed = (objective: Objective) => row?.progress[objective.id]?.assessed === true && row.progress[objective.id].satisfied === true;
  const statuses: Record<string, string> = { active: tr('Đang học', 'In progress'), paused: tr('Tạm dừng', 'Paused'),
    waiting_question: tr('Có câu hỏi đang chờ', 'Question pending'), assessed: tr('Đã chấm độc lập', 'Independently graded'),
    assisted: tr('Đã luyện có trợ giúp', 'Assisted practice'), engagement_only: tr('Đã ghi nhận hoạt động', 'Activity recorded') };
  const status = (value: string) => statuses[value] || tr('Chưa xác định', 'Unknown');
  const activityName = (session: Session) => session.resource_kind === 'quiz' ? quizzes.find(item => item.id === session.resource_id)?.title || 'Quiz'
    : session.resource_kind === 'flashcards' ? decks.find(item => item.id === session.resource_id)?.title || 'Flashcard' : tr('Bài học', 'Learning activity');
  const activityUrl = (session: Session) => {
    const parameter = { quiz: 'quiz', flashcards: 'deck', artifact: 'artifact' }[session.resource_kind];
    return parameter && workspaceId ? `/learning?${new URLSearchParams({ workspace_id: workspaceId, view: 'profile', goal: goalId, [parameter]: session.resource_id })}` : undefined;
  };
  const date = (value?: string) => value && Number.isFinite(Date.parse(value)) ? new Date(value).toLocaleDateString(vi ? 'vi-VN' : 'en-US') : '';
  return <details open data-learning-journey className="learning-profile-section learning-journey">
    <summary><h3><ChevronRight size={14} className="learning-profile-chevron" /><Route size={15} />{tr('Hành trình học', 'Learning journey')}</h3></summary>
    <div className="learning-profile-section-body">
      {query.isPending && <p className="learning-profile-empty" role="status">{tr('Đang tải…', 'Loading…')}</p>}
      {query.isError && <div className="learning-profile-state" role="alert"><p>{tr('Không tải được hành trình học.', 'Could not load the learning journey.')}</p><button type="button" className="learning-secondary" onClick={() => void query.refetch()}>{tr('Thử lại', 'Retry')}</button></div>}
      {row && <>
        <p className="learning-journey-goal">{title}</p>
        {!row.path && <p data-journey-empty className="learning-profile-empty">{tr('Chưa có lộ trình được ghi nhận.', 'No learning path recorded.')}</p>}
        {row.path && <>
          <p data-journey-progress className="learning-profile-empty">{tr('Đạt ngưỡng đánh giá', 'Assessment threshold met')} · {objectives.filter(passed).length}/{objectives.length}</p>
          {row.path.modules.map(module => <div key={module.id} className="learning-journey-module"><h4>{module.title}</h4><ol className="learning-journey-list">
            {module.objectives.map(objective => {
              const result = row.progress[objective.id];
              const score = result?.assessed && typeof result.score === 'number' && Number.isFinite(result.score) && result.score >= 0 && result.score <= 1 ? Math.round(result.score * 100) : undefined;
              const recent = [...row.sessions].reverse().find(session => session.objective_id === objective.id);
              return <li key={objective.id} data-journey-objective={objective.id}>
                {passed(objective) ? <CheckCircle2 size={14} className="text-primary" /> : <Circle size={14} className="text-muted-foreground" />}
                <div><p>{objective.title}</p><span>{passed(objective) ? tr('Đạt ngưỡng đánh giá', 'Assessment threshold met') : result?.assessed ? tr('Đã đánh giá', 'Assessed') : recent ? status(recent.status) : tr('Chưa ghi nhận', 'Not recorded')}{score !== undefined ? ` · ${score}%` : ''}</span></div>
              </li>;
            })}
          </ol></div>)}
        </>}
        {row.draft && <details data-journey-draft className="learning-journey-history"><summary>{tr('Đề cương chưa duyệt', 'Unapproved outline')}</summary><ol className="learning-journey-draft">{row.draft.modules.flatMap(module => module.objectives).map(objective => <li key={objective.id}>{objective.title}</li>)}</ol></details>}
        {row.sessions.length > 0 && <details data-journey-sessions className="learning-journey-history"><summary>{tr('Các phiên đã ghi nhận', 'Recorded sessions')} · {row.sessions.length}</summary><ol className="learning-journey-list">
          {[...row.sessions].reverse().map(session => {
            const href = activityUrl(session);
            return <li key={session.id} data-journey-session={session.id}><div>
              <p>{objectives.find(objective => objective.id === session.objective_id)?.title || activityName(session)}</p>
              <span>{status(session.status)}{session.assistance && session.status !== 'assisted' ? ` · ${tr('Có trợ giúp', 'Assisted')}` : ''}</span>
              {date(session.completed_at || session.started_at) && <time dateTime={session.completed_at || session.started_at}>{date(session.completed_at || session.started_at)}</time>}
            </div>{href && <Link to={href} className="workspace-icon-button" aria-label={tr('Mở bài học', 'Open activity')} title={activityName(session)}><ArrowUpRight size={14} /></Link>}</li>;
          })}
        </ol></details>}
      </>}
    </div>
  </details>;
}
