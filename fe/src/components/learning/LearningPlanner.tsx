// Calendar/board interactions adapted from DeepTutor (Apache-2.0); PostgreSQL API is TheDocAI.
import { useEffect, useMemo, useRef, useState, type MouseEvent, type MutableRefObject } from 'react';
import { useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Archive, ArrowUpRight, CalendarDays, Check, ChevronLeft, ChevronRight, Columns3, Download, Plus, RefreshCw, Save, Search, Trash2, X } from 'lucide-react';
import { Popover, PopoverAnchor, PopoverContent } from '@/components/ui/popover';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useI18n } from '@/lib/i18n';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { plannerApi, localDay, dayDate, shiftDay, workInput, workLink, type LearningWork, type WorkInput, type StudyEvent, type EventInput } from '@/lib/learningPlanner';
import './learningPlanner.css';

export type LearningLink = { kind: NonNullable<LearningWork['link_kind']>; id: string; title: string };
type EventDraft = Omit<EventInput, 'start' | 'end'> & { start: string; end: string };
type Editor = { kind: 'task'; original?: LearningWork; id: string; draft: WorkInput } | { kind: 'event'; original?: StudyEvent; id: string; draft: EventDraft; scope: 'series' | 'occurrence' };
const blankWork = (): WorkInput => ({ title: '', notes: '', status: 'todo', due_date: null, archived: false, link_kind: null, link_id: null });
const inputTime = (value: string) => { const date = new Date(value); return `${localDay(date)}T${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`; };

function OptionSelect({ value, onChange, label, options, disabled = false }: { value: string; onChange: (value: string) => void; label: string; options: Array<{ value: string; label: string }>; disabled?: boolean }) {
  return <Select value={value} onValueChange={onChange} disabled={disabled}><SelectTrigger aria-label={label}><SelectValue /></SelectTrigger><SelectContent>{options.map(item => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent></Select>;
}

export function LearningPlanner({ workspaceId, userId, mode, onClose, links, initialDate, guardRef }: {
  workspaceId: string; userId: string; mode: 'calendar' | 'tasks'; onClose: () => void;
  links: LearningLink[]; initialDate?: string;
  guardRef: MutableRefObject<(() => boolean) | null>;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const tr = (vn: string, en: string) => vi ? vn : en;
  const locale = vi ? 'vi-VN' : 'en-US';
  const navigate = useNavigate();
  const cache = useQueryClient();
  const scope = useMemo(() => ['learning-planner', userId, workspaceId], [userId, workspaceId]);
  const [day, setDay] = useState(initialDate && /^\d{4}-\d{2}-\d{2}$/.test(initialDate) && Number.isFinite(dayDate(initialDate).getTime()) ? initialDate : localDay());
  const [view, setView] = useState('month');
  const [archived, setArchived] = useState(false);
  const [filter, setFilter] = useState('all');
  const [status, setStatus] = useState('todo');
  const [search, setSearch] = useState('');
  const [dragged, setDragged] = useState<string | null>(null);
  const [editor, setEditor] = useState<Editor | null>(null);
  const [dirty, setDirty] = useState(false);
  const [confirm, setConfirm] = useState<'delete' | 'discard' | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const alive = useRef(false);
  const anchor = useRef<HTMLElement | null>(null);
  const tzid = Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Bangkok';
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  useEffect(() => {
    guardRef.current = () => { if (busyRef.current) return false; if (dirty) { setConfirm('discard'); return false; } setEditor(null); setConfirm(null); setError(''); return true; };
    return () => { guardRef.current = null; };
  }, [dirty, guardRef]);
  const work = useInfiniteQuery({ queryKey: [...scope, 'tasks', archived], initialPageParam: 0,
    queryFn: ({ pageParam }) => plannerApi.tasks(workspaceId, archived, pageParam),
    getNextPageParam: (last, pages) => { const count = pages.reduce((sum, page) => sum + page.items.length, 0); return last.items.length && count < last.total ? count : undefined; },
    refetchInterval: 60000,
  });
  const allTasks = [...new Map((work.data?.pages.flatMap(page => page.items) || []).map(item => [item.id, item])).values()];
  const monthStart = dayDate(day); monthStart.setDate(1);
  const gridStart = shiftDay(localDay(monthStart), -((monthStart.getDay() + 6) % 7));
  const rangeStart = view === 'month' ? gridStart : view === 'week' ? shiftDay(day, -((dayDate(day).getDay() + 6) % 7)) : day;
  const rangeEnd = shiftDay(rangeStart, view === 'month' ? 42 : view === 'week' ? 7 : view === 'agenda' ? 30 : 1);
  const start = dayDate(rangeStart).toISOString(), end = dayDate(rangeEnd).toISOString();
  const calendar = useQuery({ queryKey: [...scope, 'calendar', start, end, tzid], queryFn: () => plannerApi.calendar(workspaceId, start, end, tzid), enabled: mode === 'calendar', refetchInterval: 60000 });
  const refresh = () => { void cache.invalidateQueries({ queryKey: scope }); };
  const perform = async (action: () => Promise<unknown>, after?: () => void) => {
    if (busyRef.current) return;
    const generation = sessionGeneration();
    busyRef.current = true; setBusy(true); setError('');
    try { await action(); if (alive.current && isCurrentSession(generation)) { refresh(); after?.(); } }
    catch (cause) { if (alive.current && isCurrentSession(generation)) { setError(cause instanceof Error ? cause.message : tr('Không thể lưu thay đổi.', 'Could not save changes.')); refresh(); } }
    finally { busyRef.current = false; if (alive.current && isCurrentSession(generation)) setBusy(false); }
  };
  const closeEditor = () => { if (busyRef.current) return; if (dirty) { setConfirm('discard'); return; } setEditor(null); setConfirm(null); setError(''); };
  const clearEditor = () => { setEditor(null); setDirty(false); setConfirm(null); setError(''); };
  const openTask = (event: MouseEvent<HTMLElement>, original?: LearningWork) => {
    if (editor && dirty) { setConfirm('discard'); return; }
    anchor.current = event.currentTarget; setError(''); setConfirm(null); setDirty(false);
    setEditor({ kind: 'task', id: original?.id || crypto.randomUUID(), original, draft: original ? workInput(original) : blankWork() });
  };
  const openEvent = (event: MouseEvent<HTMLElement>, original?: StudyEvent, task?: LearningWork, date = day) => {
    if (editor && dirty) { setConfirm('discard'); return; }
    anchor.current = event.currentTarget; setError(''); setConfirm(null); setDirty(false);
    setEditor({ kind: 'event', id: original?.event_id || crypto.randomUUID(), original, scope: original?.rrule ? 'occurrence' : 'series', draft: original
      ? { title: original.title, notes: original.notes, start: original.all_day ? original.start : inputTime(original.start), end: original.all_day ? original.end : inputTime(original.end), tzid: original.tzid, all_day: original.all_day, rrule: original.rrule, task_id: original.task_id, reminders: original.reminders }
      : { title: task?.title || '', notes: '', start: `${date}T09:00`, end: `${date}T10:00`, tzid, all_day: false, rrule: null, task_id: task?.id || null, reminders: [] } });
  };
  const changeTask = (change: Partial<WorkInput>) => { setDirty(true); setEditor(old => old?.kind === 'task' ? { ...old, draft: { ...old.draft, ...change } } : old); };
  const changeEvent = (change: Partial<EventDraft>) => { setDirty(true); setEditor(old => old?.kind === 'event' ? { ...old, draft: { ...old.draft, ...change } } : old); };
  const save = () => {
    if (!editor || !editor.draft.title.trim()) return;
    if (editor.kind === 'task') {
      const input = { ...editor.draft, title: editor.draft.title.trim() };
      void perform(() => editor.original ? plannerApi.updateTask(workspaceId, { ...input, id: editor.id, version: editor.original.version }) : plannerApi.createTask(workspaceId, { ...input, id: editor.id }), clearEditor);
    } else {
      const draft = editor.draft;
      try {
        const body: EventInput = { ...draft, title: draft.title.trim(), start: draft.all_day ? draft.start : new Date(draft.start).toISOString(), end: draft.all_day ? draft.end : new Date(draft.end).toISOString() };
        if (!draft.all_day && (inputTime(body.start) !== draft.start || inputTime(body.end) !== draft.end)) throw new Error(tr('Giờ không tồn tại do đổi múi giờ mùa hè.', 'This local time does not exist due to daylight saving.'));
        if (body.end <= body.start) throw new Error(tr('Thời gian kết thúc phải sau bắt đầu.', 'End must be after start.'));
        void perform(() => editor.original ? plannerApi.updateEvent(workspaceId, editor.original, body, editor.scope) : plannerApi.createEvent(workspaceId, { ...body, id: editor.id }), clearEditor);
      } catch (cause) { setError(cause instanceof Error ? cause.message : 'Invalid date'); }
    }
  };
  const remove = () => editor?.original && void perform(() => editor.kind === 'task' ? plannerApi.deleteTask(workspaceId, editor.original!) : plannerApi.deleteEvent(workspaceId, editor.original!, editor.scope), clearEditor);
  const statuses: Array<{ value: LearningWork['status']; label: string }> = [{ value: 'todo', label: tr('Cần làm', 'To do') }, { value: 'doing', label: tr('Đang học', 'In progress') }, { value: 'done', label: tr('Hoàn thành', 'Done') }];
  const tasks = allTasks.filter(task => task.title.toLocaleLowerCase(locale).includes(search.toLocaleLowerCase(locale)) && (filter === 'all' || filter === 'today' && task.due_date === localDay() || filter === 'overdue' && task.status !== 'done' && Boolean(task.due_date && task.due_date < localDay())));
  const taskRow = (task: LearningWork) => <article key={task.id} className="planner-task" data-learning-task={task.id} draggable={!busy && !archived} onDragStart={event => { setDragged(task.id); event.dataTransfer.setData('text/plain', task.id); }} onDragEnd={() => setDragged(null)}>
    <button type="button" className="planner-task-title" onClick={event => openTask(event, task)}>{task.title}</button>
    {task.notes && <p>{task.notes}</p>}
    <div className="planner-task-meta">{task.due_date && <time dateTime={task.due_date} className={task.status !== 'done' && task.due_date < localDay() ? 'is-overdue' : ''}>{dayDate(task.due_date).toLocaleDateString(locale)}</time>}
      {workLink(task) && <button type="button" title={tr('Mở bài liên quan', 'Open linked work')} aria-label={tr('Mở bài liên quan', 'Open linked work')} onClick={() => navigate(workLink(task)!)}><ArrowUpRight size={14} /></button>}
      {!task.archived && <button type="button" title={tr('Lên lịch học', 'Schedule study')} aria-label={tr('Lên lịch học', 'Schedule study')} onClick={event => openEvent(event, undefined, task)}><CalendarDays size={14} /></button>}
    </div>
  </article>;
  const events = calendar.data?.events || [];
  const eventsOn = (date: string) => events.filter(item => {
    const first = item.all_day ? item.start : localDay(new Date(item.start));
    const last = item.all_day ? shiftDay(item.end, -1) : localDay(new Date(new Date(item.end).getTime() - 1));
    return first <= date && date <= last;
  });
  const overlaysOn = (date: string) => ({ tasks: (calendar.data?.tasks || []).filter(item => item.due_date === date), goals: (calendar.data?.goals || []).filter(item => item.date === date), reviews: (calendar.data?.reviews || []).filter(item => item.date === date) });
  const agendaDates = view === 'week' || view === 'agenda' ? Array.from({ length: view === 'week' ? 7 : 30 }, (_, index) => shiftDay(rangeStart, index)) : [day];
  const exportCalendar = () => void perform(async () => {
    const result = await plannerApi.export(workspaceId, start, end, tzid);
    const url = URL.createObjectURL(new Blob([result.content], { type: 'text/calendar;charset=utf-8' }));
    const link = document.createElement('a'); link.href = url; link.download = result.filename; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  const pendingClose = (next: () => void) => { if (busyRef.current) return; if (dirty) { setConfirm('discard'); return; } clearEditor(); next(); };
  return <aside className="learning-planner" data-learning-planner={mode} aria-label={mode === 'calendar' ? tr('Lịch học', 'Study calendar') : tr('Việc học', 'Study work')}>
    <header className="planner-header">{mode === 'calendar' ? <CalendarDays size={16} /> : <Columns3 size={16} />}<h2>{mode === 'calendar' ? tr('Lịch học', 'Study calendar') : tr('Việc học', 'Study work')}</h2>
      <button type="button" className="workspace-icon-button" onClick={() => pendingClose(onClose)} title={tr('Đóng', 'Close')} aria-label={tr('Đóng', 'Close')}><X size={16} /></button>
    </header>
    <div className="planner-scroll">
      <div className="planner-toolbar"><label className="planner-search"><Search size={14} /><input aria-label={tr('Tìm việc hoặc buổi học', 'Find work or sessions')} placeholder={tr('Tìm kiếm...', 'Search...')} value={search} onChange={event => setSearch(event.target.value)} /></label>
        <button type="button" className="workspace-icon-button" onClick={refresh} aria-label={tr('Làm mới', 'Refresh')} title={tr('Làm mới', 'Refresh')}><RefreshCw size={15} /></button>
        {mode === 'calendar' && <button type="button" className="workspace-icon-button" disabled={busy || calendar.isPending || calendar.isError} onClick={exportCalendar} aria-label={tr('Xuất buổi học (.ics)', 'Export sessions (.ics)')} title={tr('Xuất buổi học (.ics)', 'Export sessions (.ics)')}><Download size={15} /></button>}
        <button type="button" className="workspace-icon-button" data-planner-create onClick={event => mode === 'calendar' ? openEvent(event) : openTask(event)} aria-label={mode === 'calendar' ? tr('Thêm buổi học', 'New study session') : tr('Thêm việc học', 'New study work')} title={mode === 'calendar' ? tr('Thêm buổi học', 'New study session') : tr('Thêm việc học', 'New study work')}><Plus size={16} /></button>
      </div>
      {error && !editor && <p className="planner-error" role="alert">{error}</p>}
      {mode === 'tasks' ? <>
        <div className="planner-filters"><OptionSelect value={filter} onChange={setFilter} label={tr('Lọc hạn', 'Due filter')} options={[{ value: 'all', label: tr('Tất cả', 'All') }, { value: 'today', label: tr('Hôm nay', 'Today') }, { value: 'overdue', label: tr('Quá hạn', 'Overdue') }]} /><button type="button" className={`workspace-icon-button ${archived ? 'is-active' : ''}`} aria-pressed={archived} title={tr('Lưu trữ', 'Archived')} aria-label={tr('Lưu trữ', 'Archived')} onClick={() => setArchived(!archived)}><Archive size={15} /></button></div>
        {work.isPending ? <p className="planner-empty">{tr('Đang tải...', 'Loading...')}</p> : work.isError ? <p className="planner-error" role="alert">{tr('Chưa tải được việc học.', 'Could not load study work.')}<button onClick={refresh}>{tr('Thử lại', 'Retry')}</button></p> : <>
          <div className="planner-status-tabs" role="group" aria-label={tr('Trạng thái việc học', 'Work status')}>{statuses.map(item => <button type="button" key={item.value} aria-pressed={status === item.value} onClick={() => setStatus(item.value)}>{item.label}<span>{tasks.filter(task => task.status === item.value).length}</span></button>)}</div>
          <div className="planner-board">{statuses.map(item => <section key={item.value} className={status === item.value ? 'is-selected' : ''} data-task-column={item.value} onDragOver={event => event.preventDefault()} onDrop={event => { event.preventDefault(); const task = tasks.find(task => task.id === dragged && task.id === event.dataTransfer.getData('text/plain')); if (task && !archived && task.status !== item.value) void perform(() => plannerApi.updateTask(workspaceId, { ...workInput(task), id: task.id, version: task.version, status: item.value })); setDragged(null); }}><h3>{item.label}<span>{tasks.filter(task => task.status === item.value).length}</span></h3>{tasks.filter(task => task.status === item.value).map(taskRow)}{!tasks.some(task => task.status === item.value) && <p className="planner-empty">{tr('Chưa có việc.', 'No work here.')}</p>}</section>)}</div>
          <div className="planner-loaded">{allTasks.length}/{work.data?.pages[0]?.total ?? '—'}{work.hasNextPage && <button type="button" disabled={work.isFetchingNextPage} onClick={() => void work.fetchNextPage()}>{tr('Tải thêm', 'Load more')}</button>}</div>
        </>}
      </> : <>
        <div className="planner-calendar-controls"><button type="button" className="workspace-icon-button" title={tr('Trước', 'Previous')} aria-label={tr('Trước', 'Previous')} onClick={() => { if (view === 'month') { const date = dayDate(day); date.setDate(1); date.setMonth(date.getMonth() - 1); setDay(localDay(date)); } else setDay(shiftDay(day, view === 'week' ? -7 : -1)); }}><ChevronLeft size={16} /></button><button type="button" className="planner-month" onClick={() => setDay(localDay())}>{dayDate(day).toLocaleDateString(locale, { month: 'long', year: 'numeric' })}</button><button type="button" className="workspace-icon-button" title={tr('Sau', 'Next')} aria-label={tr('Sau', 'Next')} onClick={() => { if (view === 'month') { const date = dayDate(day); date.setDate(1); date.setMonth(date.getMonth() + 1); setDay(localDay(date)); } else setDay(shiftDay(day, view === 'week' ? 7 : 1)); }}><ChevronRight size={16} /></button><OptionSelect value={view} onChange={setView} label={tr('Chế độ lịch', 'Calendar view')} options={[{ value: 'month', label: tr('Tháng', 'Month') }, { value: 'week', label: tr('Tuần', 'Week') }, { value: 'day', label: tr('Ngày', 'Day') }, { value: 'agenda', label: tr('Lịch trình', 'Agenda') }]} /></div>
        {view === 'month' && <div className="planner-month-grid" aria-label={tr('Lịch tháng', 'Month calendar')}>{Array.from({ length: 7 }, (_, index) => <span className="planner-weekday" key={`w${index}`}>{dayDate(shiftDay('2026-11-02', index)).toLocaleDateString(locale, { weekday: 'short' })}</span>)}{Array.from({ length: 42 }, (_, index) => { const date = shiftDay(gridStart, index); const overlays = overlaysOn(date); const count = eventsOn(date).length + overlays.tasks.length + overlays.goals.length + overlays.reviews.length; return <button type="button" key={date} data-calendar-day={date} aria-label={dayDate(date).toLocaleDateString(locale)} aria-pressed={day === date} className={`${date.slice(5, 7) !== day.slice(5, 7) ? 'is-outside' : ''} ${date === localDay() ? 'is-today' : ''}`} onClick={() => setDay(date)} onDoubleClick={event => openEvent(event, undefined, undefined, date)}><span>{dayDate(date).getDate()}</span>{count > 0 && <small>{count}</small>}</button>; })}</div>}
        {calendar.isPending ? <p className="planner-empty">{tr('Đang tải lịch...', 'Loading calendar...')}</p> : calendar.isError ? <p className="planner-error" role="alert">{tr('Chưa tải được lịch học.', 'Could not load calendar.')}<button onClick={refresh}>{tr('Thử lại', 'Retry')}</button></p> : <div className="planner-agenda">{agendaDates.map(date => { const overlays = overlaysOn(date); const list = eventsOn(date).filter(item => item.title.toLocaleLowerCase(locale).includes(search.toLocaleLowerCase(locale))); const dueTasks = overlays.tasks.filter(item => item.title.toLocaleLowerCase(locale).includes(search.toLocaleLowerCase(locale))); if (agendaDates.length > 1 && !list.length && !dueTasks.length && !overlays.goals.length && !overlays.reviews.length) return null; return <section key={date}><h3>{dayDate(date).toLocaleDateString(locale, { weekday: 'short', day: '2-digit', month: '2-digit' })}<button type="button" title={tr('Thêm buổi học', 'New study session')} aria-label={tr('Thêm buổi học', 'New study session')} onClick={event => openEvent(event, undefined, undefined, date)}><Plus size={14} /></button></h3>{list.map(item => <button type="button" key={`${item.event_id}:${item.occurrence_key}`} className="planner-event" data-study-event={item.event_id} onClick={event => openEvent(event, item)}><CalendarDays size={15} /><span>{item.title}<small>{item.all_day ? tr('Cả ngày', 'All day') : `${new Date(item.start).toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' })} – ${new Date(item.end).toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' })}`}{item.rrule ? ` · ${tr('Lặp lại', 'Repeating')}` : ''}</small></span></button>)}{dueTasks.map(task => <button type="button" key={task.id} className="planner-event is-work" onClick={event => openTask(event, task)}><Columns3 size={15} /><span>{task.title}<small>{statuses.find(item => item.value === task.status)?.label}</small></span></button>)}{overlays.goals.map(goal => <button type="button" key={goal.id} className="planner-event is-goal" onClick={() => navigate(`/learning?view=profile&goal=${goal.id}`)}><Check size={15} /><span>{goal.title}<small>{tr('Hạn mục tiêu', 'Goal deadline')}</small></span></button>)}{overlays.reviews.map(review => <button type="button" key={review.id} className="planner-event is-review" onClick={() => navigate('/learning?view=profile')}><RefreshCw size={15} /><span>{review.title}<small>{tr('Đến lịch ôn', 'Review due')}</small></span></button>)}{!list.length && !dueTasks.length && !overlays.goals.length && !overlays.reviews.length && <p className="planner-empty">{tr('Chưa có lịch học.', 'No study scheduled.')}</p>}</section>; })}</div>}
      </>}
    </div>
    <Popover open={Boolean(editor)} onOpenChange={open => { if (!open) closeEditor(); }}><PopoverAnchor virtualRef={{ current: { getBoundingClientRect: () => anchor.current?.isConnected ? anchor.current.getBoundingClientRect() : new DOMRect(window.innerWidth - 50, 60, 1, 1) } }} /><PopoverContent side="left" align="start" collisionPadding={12} className="planner-editor" onEscapeKeyDown={event => { event.preventDefault(); closeEditor(); }} onInteractOutside={event => { if (dirty || busy) { event.preventDefault(); if (dirty) setConfirm('discard'); } }}>
      {editor && <form onSubmit={event => { event.preventDefault(); save(); }}><header><h3>{editor.kind === 'task' ? tr('Việc học', 'Study work') : tr('Buổi học', 'Study session')}</h3><button type="button" className="workspace-icon-button" disabled={busy} onClick={closeEditor} aria-label={tr('Đóng biểu mẫu', 'Close form')}><X size={15} /></button></header>
        {error && <p role="alert" className="planner-error">{error}</p>}
        <label>{tr('Tiêu đề', 'Title')}<input autoFocus required maxLength={300} data-planner-title value={editor.draft.title} disabled={busy} onChange={event => editor.kind === 'task' ? changeTask({ title: event.target.value }) : changeEvent({ title: event.target.value })} /></label>
        <label>{tr('Ghi chú', 'Notes')}<textarea maxLength={8000} rows={3} value={editor.draft.notes} disabled={busy} onChange={event => editor.kind === 'task' ? changeTask({ notes: event.target.value }) : changeEvent({ notes: event.target.value })} /></label>
        {editor.kind === 'task' ? <>
          <OptionSelect value={editor.draft.status} disabled={busy} onChange={value => changeTask({ status: value as WorkInput['status'] })} label={tr('Trạng thái', 'Status')} options={statuses} />
          <label>{tr('Hạn hoàn thành', 'Due date')}<input type="date" value={editor.draft.due_date || ''} disabled={busy} onChange={event => changeTask({ due_date: event.target.value || null })} /></label>
          <OptionSelect value={editor.draft.link_id ? `${editor.draft.link_kind}:${editor.draft.link_id}` : 'none'} disabled={busy} onChange={value => { const link = links.find(item => `${item.kind}:${item.id}` === value); changeTask({ link_kind: link?.kind || null, link_id: link?.id || null }); }} label={tr('Bài liên quan', 'Linked activity')} options={[{ value: 'none', label: tr('Không liên kết', 'No link') }, ...links.map(item => ({ value: `${item.kind}:${item.id}`, label: item.title })), ...(editor.draft.link_id && !links.some(item => item.id === editor.draft.link_id && item.kind === editor.draft.link_kind) ? [{ value: `${editor.draft.link_kind}:${editor.draft.link_id}`, label: tr('Liên kết đã lưu', 'Saved link') }] : [])]} />
          {editor.original && <button type="button" className="learning-secondary" disabled={busy} onClick={() => { changeTask({ archived: !editor.draft.archived }); }}>{editor.draft.archived ? tr('Khôi phục khi lưu', 'Restore on save') : tr('Lưu trữ khi lưu', 'Archive on save')}<Archive size={14} /></button>}
        </> : <>
          <label className="planner-check"><input type="checkbox" checked={editor.draft.all_day} disabled={busy} onChange={event => { const date = editor.draft.start.slice(0, 10); changeEvent({ all_day: event.target.checked, start: event.target.checked ? date : `${date}T09:00`, end: event.target.checked ? shiftDay(date, 1) : `${date}T10:00` }); }} />{tr('Cả ngày', 'All day')}</label>
          <label>{tr('Bắt đầu', 'Start')}<input required type={editor.draft.all_day ? 'date' : 'datetime-local'} value={editor.draft.start} disabled={busy} onChange={event => changeEvent({ start: event.target.value })} /></label>
          <label>{editor.draft.all_day ? tr('Kết thúc (không gồm ngày này)', 'End (exclusive date)') : tr('Kết thúc', 'End')}<input required type={editor.draft.all_day ? 'date' : 'datetime-local'} value={editor.draft.end} disabled={busy} onChange={event => changeEvent({ end: event.target.value })} /></label>
          <small className="planner-zone">{tzid}{editor.draft.tzid !== tzid ? ` · ${tr('Lặp theo', 'Repeats in')} ${editor.draft.tzid}` : ''}</small>
          <OptionSelect value={editor.draft.rrule || 'none'} disabled={busy || Boolean(editor.original?.rrule && editor.scope === 'occurrence')} onChange={value => changeEvent({ rrule: value === 'none' ? null : value })} label={tr('Lặp lại', 'Repeat')} options={[{ value: 'none', label: tr('Không lặp', 'Does not repeat') }, { value: 'FREQ=DAILY', label: tr('Mỗi ngày', 'Daily') }, { value: 'FREQ=WEEKLY', label: tr('Mỗi tuần', 'Weekly') }, { value: 'FREQ=MONTHLY', label: tr('Mỗi tháng', 'Monthly') }, ...(editor.draft.rrule && !['FREQ=DAILY', 'FREQ=WEEKLY', 'FREQ=MONTHLY'].includes(editor.draft.rrule) ? [{ value: editor.draft.rrule, label: tr('Lịch lặp đã lưu', 'Saved recurrence') }] : [])]} />
          <OptionSelect value={editor.draft.reminders.length ? String(editor.draft.reminders[0]) : 'none'} disabled={busy} onChange={value => changeEvent({ reminders: value === 'none' ? [] : [Number(value)] })} label={tr('Nhắc trong ứng dụng', 'In-app reminder')} options={[{ value: 'none', label: tr('Không nhắc', 'No reminder') }, { value: '0', label: tr('Đúng giờ', 'At start') }, { value: '10', label: tr('Trước 10 phút', '10 minutes before') }, { value: '30', label: tr('Trước 30 phút', '30 minutes before') }, { value: '1440', label: tr('Trước một ngày', '1 day before') }]} />
          <OptionSelect value={editor.draft.task_id || 'none'} disabled={busy} onChange={value => changeEvent({ task_id: value === 'none' ? null : value })} label={tr('Việc học liên quan', 'Linked work')} options={[{ value: 'none', label: tr('Không liên kết', 'No link') }, ...[...new Map([...allTasks, ...(calendar.data?.tasks || [])].map(item => [item.id, item])).values()].filter(item => !item.archived).map(item => ({ value: item.id, label: item.title })), ...(editor.draft.task_id && ![...allTasks, ...(calendar.data?.tasks || [])].some(item => item.id === editor.draft.task_id) ? [{ value: editor.draft.task_id, label: tr('Việc đã liên kết', 'Linked work') }] : [])]} />
          {editor.original?.rrule && <OptionSelect value={editor.scope} disabled={busy} onChange={value => { setDirty(true); setEditor(old => { if (old?.kind !== 'event' || !old.original) return old; const start = value === 'series' ? old.original.series_start : old.original.start; const end = value === 'series' ? old.original.series_end : old.original.end; return { ...old, scope: value as 'series' | 'occurrence', draft: { ...old.draft, start: old.draft.all_day ? start : inputTime(start), end: old.draft.all_day ? end : inputTime(end) } }; }); }} label={tr('Phạm vi thay đổi', 'Change scope')} options={[{ value: 'occurrence', label: tr('Chỉ buổi này', 'This occurrence') }, { value: 'series', label: tr('Cả chuỗi (đặt lại các ngoại lệ)', 'Entire series (reset exceptions)') }]} />}
        </>}
        {confirm ? <div className="planner-confirm" role="alert"><p>{confirm === 'delete' ? tr('Xóa mục này?', 'Delete this item?') : tr('Bỏ thay đổi chưa lưu?', 'Discard unsaved changes?')}</p><button type="button" disabled={busy} onClick={() => confirm === 'delete' ? remove() : clearEditor()}>{tr('Đồng ý', 'Confirm')}</button><button type="button" onClick={() => setConfirm(null)}>{tr('Giữ lại', 'Keep editing')}</button></div> : <footer>{editor.original && <button type="button" className="workspace-icon-button" disabled={busy} title={tr('Xóa', 'Delete')} aria-label={tr('Xóa', 'Delete')} onClick={() => setConfirm('delete')}><Trash2 size={15} /></button>}<button type="submit" disabled={busy || !editor.draft.title.trim()} data-planner-save><Save size={14} />{busy ? tr('Đang lưu...', 'Saving...') : tr('Lưu', 'Save')}</button></footer>}
      </form>}
    </PopoverContent></Popover>
  </aside>;
}

