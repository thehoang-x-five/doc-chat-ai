import { useEffect, useRef, useState } from 'react';
import { Loader2, Save } from 'lucide-react';
import { plannerApi, localDay, type PersonalGoal } from '@/lib/learningPlanner';
import { useI18n } from '@/lib/i18n';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';

export function LearningGoalSettings({ workspaceId, goalId, onSaved, onCancel, guardRef }: {
  workspaceId: string; goalId?: string; onSaved: (id: string) => void; onCancel: () => void;
  guardRef: React.MutableRefObject<(() => boolean) | null>;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const tr = (vn: string, en: string) => vi ? vn : en;
  const [record, setRecord] = useState<PersonalGoal | null>(null);
  const [title, setTitle] = useState(''), [minutes, setMinutes] = useState(''), [target, setTarget] = useState('');
  const [loading, setLoading] = useState(Boolean(goalId)), [busy, setBusy] = useState(false), [error, setError] = useState('');
  const [reload, setReload] = useState(0);
  const id = useRef(goalId || crypto.randomUUID());
  const alive = useRef(false), submitting = useRef(false), dirty = useRef(false);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  useEffect(() => {
    const guard = () => !submitting.current && (!dirty.current || window.confirm(tr('Bỏ thay đổi mục tiêu chưa lưu?', 'Discard unsaved goal changes?')));
    guardRef.current = guard;
    return () => { if (guardRef.current === guard) guardRef.current = null; };
  }, [guardRef, language]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!goalId) return;
    let canceled = false;
    const generation = sessionGeneration();
    const valid = () => !canceled && isCurrentSession(generation) && localStorage.getItem('currentWorkspaceId') === workspaceId;
    setLoading(true); setError('');
    void plannerApi.goal(workspaceId, goalId).then(item => {
      if (!valid()) return;
      if (item.workspace_id !== workspaceId || item.id !== goalId) throw new Error('Scope mismatch');
      setRecord(item); setTitle(item.title); setMinutes(item.available_minutes_per_day?.toString() || '');
      setTarget(item.target_at ? localDay(new Date(item.target_at)) : ''); dirty.current = false;
    }).catch(() => { if (valid()) setError(tr('Không tải được mục tiêu. Thử tải lại.', 'Could not load the goal. Retry loading.')); })
      .finally(() => { if (valid()) setLoading(false); });
    return () => { canceled = true; };
  }, [goalId, workspaceId, reload, language]); // eslint-disable-line react-hooks/exhaustive-deps
  const valid = title.trim().length > 0 && title.trim().length <= 500 && (!minutes || Number.isInteger(Number(minutes)) && Number(minutes) >= 1 && Number(minutes) <= 1440) && (!target || /^\d{4}-\d{2}-\d{2}$/.test(target) && Number(target.slice(0, 4)) >= 2000 && Number(target.slice(0, 4)) <= 2100);
  const save = async () => {
    if (!valid || submitting.current || loading || goalId && !record) return;
    submitting.current = true; setBusy(true); setError('');
    const generation = sessionGeneration();
    try {
      const body = { title: title.trim(), available_minutes_per_day: minutes ? Number(minutes) : null, target_at: target ? new Date(`${target}T23:59:59`).toISOString() : null };
      const result = record ? await plannerApi.updateGoal(workspaceId, record.id, { ...body, revision: record.updated_at || record.created_at }) : await plannerApi.createGoal(workspaceId, { ...body, id: id.current });
      if (!alive.current || !isCurrentSession(generation) || localStorage.getItem('currentWorkspaceId') !== workspaceId) return;
      if (result.workspace_id !== workspaceId || result.id !== id.current) throw new Error('Scope mismatch');
      dirty.current = false; onSaved(result.id);
    } catch {
      if (alive.current && isCurrentSession(generation) && localStorage.getItem('currentWorkspaceId') === workspaceId) setError(tr('Chưa lưu được. Nếu mục tiêu đã thay đổi ở nơi khác, tải lại trước khi sửa tiếp.', 'Could not save. If the goal changed elsewhere, reload before editing again.'));
    } finally { submitting.current = false; if (alive.current) setBusy(false); }
  };
  return <form className="learning-goal-settings" data-learning-goal-settings onSubmit={event => { event.preventDefault(); void save(); }}>
    <h3>{tr(goalId ? 'Cấu hình mục tiêu' : 'Mục tiêu mới', goalId ? 'Goal settings' : 'New goal')}</h3>
    {loading ? <p role="status"><Loader2 size={14} className="animate-spin" />{tr('Đang tải…', 'Loading…')}</p> : <>
      <label>{tr('Mục tiêu học tập', 'Learning goal')}<input data-goal-title value={title} maxLength={500} required disabled={busy || Boolean(goalId && !record)} onChange={event => { dirty.current = true; setTitle(event.target.value); }} /></label>
      <label>{tr('Phút học mỗi ngày', 'Minutes per day')}<input data-goal-minutes type="number" min={1} max={1440} value={minutes} disabled={busy || Boolean(goalId && !record)} onChange={event => { dirty.current = true; setMinutes(event.target.value); }} /></label>
      <label>{tr('Hạn mục tiêu', 'Target date')}<input data-goal-target type="date" min="2000-01-01" max="2100-12-31" value={target} disabled={busy || Boolean(goalId && !record)} onChange={event => { dirty.current = true; setTarget(event.target.value); }} /></label>
    </>}
    {error && <div role="alert"><p>{error}</p>{goalId && <button type="button" disabled={busy} onClick={() => { if (!guardRef.current || guardRef.current()) setReload(value => value + 1); }}>{tr('Tải lại mục tiêu', 'Reload goal')}</button>}</div>}
    <footer><button type="button" disabled={busy} onClick={() => { if (!guardRef.current || guardRef.current()) onCancel(); }}>{tr('Hủy', 'Cancel')}</button><button type="submit" data-goal-save disabled={!valid || busy || loading || Boolean(goalId && !record)}>{busy ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}{tr('Lưu', 'Save')}</button></footer>
  </form>;
}
