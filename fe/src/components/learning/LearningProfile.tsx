// About-you composition adapted from DeepTutor LearnerProfileCard (Apache-2.0).
import { useState } from 'react';
import { ChevronRight, Clock3, Plus, RefreshCw, Settings2, Target, UserRound, X } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import type { PersonalLearnerProfile, StudyQuizSet, StudyFlashcardDeck } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { LearningGoalSettings } from './LearningGoalSettings';
import { conceptAssessment } from '@/lib/learnerProfileAnalysis';
import { LearnerAnalysis } from './LearnerAnalysis';
import { LearningJourney } from './LearningJourney';

export function LearningProfile({ profile, loading, error, goalId, onGoal, onRefresh, onClose, guardRef, quizzes = [], decks = [] }: {
  profile: PersonalLearnerProfile | null | undefined; loading: boolean; error: boolean;
  goalId: string | null; onGoal: (id: string) => void; onRefresh: () => void; onClose: () => void;
  guardRef: React.MutableRefObject<(() => boolean) | null>;
  quizzes?: StudyQuizSet[]; decks?: StudyFlashcardDeck[];
}) {
  const { user } = useAuth();
  const { language, t } = useI18n();
  const vi = language === 'vi';
  const tr = (vn: string, en: string) => vi ? vn : en;
  const p = t.learningProgress;
  const [settings, setSettings] = useState(false), [newGoal, setNewGoal] = useState(false);
  const settingsGuard = guardRef;
  const goal = goalId ? profile?.goals.find(item => item.id === goalId) : profile?.goals[0];
  const date = (value?: string) => value && Number.isFinite(Date.parse(value)) ? new Date(value).toLocaleDateString(vi ? 'vi-VN' : 'en-US') : tr('Chưa ghi nhận', 'Not recorded');
  return <aside className="learning-profile-panel" data-learning-profile aria-label={p.profile}>
    <header className="planner-header"><UserRound size={16} /><h2>{p.profile}</h2><button type="button" data-learning-profile-settings className="workspace-icon-button" disabled={loading || error || !profile} aria-pressed={settings} onClick={() => { if (!settingsGuard.current || settingsGuard.current()) { setSettings(!settings); setNewGoal(false); } }} title={tr('Cấu hình hồ sơ', 'Profile settings')} aria-label={tr('Cấu hình hồ sơ', 'Profile settings')}><Settings2 size={16} /></button><button type="button" className="workspace-icon-button" onClick={onClose} title={tr('Đóng', 'Close')} aria-label={tr('Đóng hồ sơ', 'Close profile')}><X size={16} /></button></header>
    <div className="learning-profile-body">
      {error ? <div className="learning-profile-state" role="alert"><p>{p.failed}</p><button type="button" className="learning-secondary" onClick={onRefresh}><RefreshCw size={14} />{t.common.retry}</button></div> : loading || !profile ? <p className="learning-profile-state" role="status">{t.analytics.loading}</p> : <>
        {settings ? <>
          {profile.goals.length > 0 && <div className="learning-profile-goal-picker"><label id="learning-goal-picker-label">{tr('Mục tiêu cần cấu hình', 'Goal to configure')}</label><Select value={newGoal ? 'new' : goal?.id || ''} onValueChange={id => { if (settingsGuard.current && !settingsGuard.current()) return; setNewGoal(id === 'new'); if (id !== 'new') onGoal(id); }}><SelectTrigger aria-labelledby="learning-goal-picker-label" data-learning-goal-picker><SelectValue placeholder={tr('Chọn mục tiêu', 'Choose a goal')} /></SelectTrigger><SelectContent>{newGoal && <SelectItem value="new">{tr('Mục tiêu mới', 'New goal')}</SelectItem>}{profile.goals.map(item => <SelectItem value={item.id} key={item.id}>{item.title}</SelectItem>)}</SelectContent></Select></div>}
          {profile.goals.length > 0 && !newGoal && <div className="learning-profile-settings-actions"><button type="button" className="learning-secondary" data-learning-add-goal onClick={() => { if (!settingsGuard.current || settingsGuard.current()) setNewGoal(true); }}><Plus size={14} />{tr('Thêm mục tiêu', 'Add goal')}</button></div>}
          <LearningGoalSettings key={newGoal ? 'new' : goal?.id || 'new'} workspaceId={profile.workspace_id} goalId={newGoal ? undefined : goal?.id} guardRef={settingsGuard} onCancel={() => setSettings(false)} onSaved={id => { setSettings(false); onGoal(id); onRefresh(); }} />
        </> : <details open className="learning-about-you learning-profile-section" aria-labelledby="learning-about-you" data-profile-section="about"><summary><h3 id="learning-about-you"><ChevronRight size={14} className="learning-profile-chevron" /><UserRound size={15} />{tr('Về bạn', 'About you')}</h3></summary><div className="learning-profile-section-body"><p className="learning-profile-name">{user?.name || user?.email}</p>
          {profile.goals.length > 0 ? <div className="learning-profile-goals"><p className="learning-profile-goals-label">{tr('Mục tiêu học tập', 'Learning goals')} <span>{profile.goals.length}</span></p>{profile.goals.map(item => <details key={item.id} open={item.id === goal?.id} className="learning-profile-goal" data-profile-goal={item.id}><summary><h4><ChevronRight size={13} className="learning-profile-chevron" /><Target size={13} /><span>{item.title}</span></h4></summary><dl><div><dt><Clock3 size={13} />{tr('Thời gian có thể học', 'Time available')}</dt><dd>{item.available_minutes_per_day ? `${item.available_minutes_per_day} ${tr('phút mỗi ngày', 'minutes per day')}` : tr('Chưa ghi nhận', 'Not recorded')}</dd></div><div><dt>{tr('Hạn mục tiêu', 'Target date')}</dt><dd>{date(item.target_date)}</dd></div></dl></details>)}</div> : <p className="learning-profile-empty">{p.noGoals}</p>}
          {goalId && !goal && <p className="learning-profile-empty">{tr('Không tìm thấy mục tiêu được liên kết.', 'The linked goal was not found.')}</p>}
        </div></details>}
        <LearnerAnalysis profile={profile} />
        {!settings && goal && <>
          {profile.goals.length > 1 && <div className="learning-profile-goal-picker"><Select value={goal.id} onValueChange={onGoal}><SelectTrigger className="h-8 text-xs" aria-label={tr('Mục tiêu hành trình', 'Journey goal')}><SelectValue /></SelectTrigger><SelectContent>{profile.goals.map(item => <SelectItem key={item.id} value={item.id}>{item.title}</SelectItem>)}</SelectContent></Select></div>}
          <LearningJourney key={`${user?.id}:${profile.workspace_id}:${goal.id}`} goalId={goal.id} title={goal.title} quizzes={quizzes} decks={decks} />
        </>}
        <details open className="learning-profile-evidence learning-profile-section" aria-labelledby="learning-evidence-title" data-profile-section="evidence"><summary><h3 id="learning-evidence-title"><ChevronRight size={14} className="learning-profile-chevron" />{tr('Kiến thức đã luyện', 'Practiced topics')}</h3></summary><div className="learning-profile-section-body">
          {profile.concepts.map(concept => <details open key={concept.concept_key} className="learning-profile-topic" data-learning-profile-topic><summary><h4><ChevronRight size={13} className="learning-profile-chevron" /><span>{concept.title}</span></h4></summary><div className="learning-profile-topic-body"><p className="learning-profile-assessment">{p[conceptAssessment(concept)]}</p><div className="learning-profile-topic-meta"><span title={tr('Lần luyện đã ghi nhận', 'Recorded attempts')}>{concept.attempts} {tr('lượt luyện', 'attempts')}</span><time title={tr('Lần ghi nhận gần nhất', 'Last observed')} dateTime={concept.last_observed_at}>{date(concept.last_observed_at)}</time></div>{concept.next_review_at && <p className="learning-profile-next"><Clock3 size={12} />{tr('Ôn tiếp', 'Review')}: {date(concept.next_review_at)}</p>}</div></details>)}
          {!profile.concepts.length && <p className="learning-profile-empty">{p.noProfileEvidence}</p>}
        </div></details>
      </>}
    </div>
  </aside>;
}
