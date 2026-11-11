import { useCallback, useEffect, useRef, useState } from 'react';
import { Bell, CheckCheck, ChevronDown, CirclePlay, Clock3, ListTodo, Loader2, RefreshCw, Settings2, Target } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { apiClient, type AppNotification } from '@/lib/api';
import { usePersonalPreferences } from '@/lib/personalPreferences';
import { sessionGeneration, isCurrentSession } from '@/lib/sessionScope';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

export default function NotificationBell() {
  const { user } = useAuth();
  const { language, t } = useI18n();
  const preferences = usePersonalPreferences();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [rows, setRows] = useState<AppNotification[]>([]);
  const [unread, setUnread] = useState(0);
  const [total, setTotal] = useState(0);
  const [category, setCategory] = useState('all');
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [syncError, setSyncError] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);
  const requestId = useRef(0);
  const loading = useRef(false);
  const syncBusy = useRef(false);
  const marking = useRef(false);
  const text = useCallback((vi: string, en: string) => language === 'vi' ? vi : en, [language]);
  const load = useCallback(async (append = false, offset = 0) => {
    const id = ++requestId.current, generation = sessionGeneration();
    const current = () => id === requestId.current && isCurrentSession(generation);
    loading.current = true; setBusy(true); setError('');
    try {
      const result = await apiClient.getNotifications({ category, unreadOnly, limit: 20, offset: append ? offset : 0 });
      if (!current()) return;
      setRows(previous => append ? [...new Map([...previous, ...result.items].map(row => [row.id, row])).values()] : result.items);
      setUnread(result.unreadCount); setTotal(result.total);
    } catch (error) { if (current()) setError(error instanceof Error ? error.message : text('Không tải được thông báo.', 'Could not load notifications.')); }
    finally { if (current()) { loading.current = false; setBusy(false); } }
  }, [category, unreadOnly, text]);
  useEffect(() => { setRows([]); setExpanded(null); void load(); return () => { requestId.current += 1; loading.current = false; }; }, [load, user?.id]);
  useEffect(() => {
    const sync = async () => {
      if (document.visibilityState !== 'visible' || syncBusy.current) return;
      syncBusy.current = true;
      const generation = sessionGeneration();
      try {
        if (preferences.data?.reminders.enabled) await apiClient.request('/api/v1/notifications/sync', { method: 'POST' }, true);
        if (!isCurrentSession(generation)) return;
        setSyncError(false);
        if (!loading.current) await load();
      } catch { if (isCurrentSession(generation)) setSyncError(true); }
      finally { syncBusy.current = false; }
    };
    void sync();
    const timer = window.setInterval(() => void sync(), 60000);
    document.addEventListener('visibilitychange', sync);
    return () => { window.clearInterval(timer); document.removeEventListener('visibilitychange', sync); };
  }, [preferences.data?.revision, preferences.data?.reminders.enabled, load]);
  const mark = async (all = false, row?: AppNotification) => {
    if (marking.current) return false;
    marking.current = true;
    const generation = sessionGeneration();
    try {
      if (all) await apiClient.markAllNotificationsRead(); else if (row && !row.isRead) await apiClient.markNotificationRead(row.id);
      if (isCurrentSession(generation)) await load();
      return isCurrentSession(generation);
    } catch (error) { if (isCurrentSession(generation)) setError(error instanceof Error ? error.message : t.common.error); return false; }
    finally { marking.current = false; }
  };
  const follow = async (row: AppNotification) => {
    // Relative, same-origin routes only; notification text is not a navigation grant.
    const url = row.actionUrl;
    if (!url || !url.startsWith('/') || url.startsWith('//') || url.includes('\\')) return;
    const generation = sessionGeneration();
    const saved = await mark(false, row);
    if (saved && isCurrentSession(generation)) { setOpen(false); navigate(url); }
  };
  return <Popover open={open} onOpenChange={value => { setOpen(value); if (value) void load(); }}>
    <PopoverTrigger asChild><button className="workspace-notification-trigger workspace-icon-button relative" aria-label={t.header.notifications} title={t.header.notifications}><Bell size={18} />{unread > 0 && <span className="notification-count">{unread > 99 ? '99+' : unread}</span>}</button></PopoverTrigger>
    <PopoverContent data-notification-inbox className="w-[min(400px,calc(100vw-24px))] p-0" align="end">
      <header className="notification-header"><span>{t.header.notifications} <small>{unread} {text('chưa đọc', 'unread')}</small></span><div><button className="workspace-icon-button" disabled={busy} aria-label={t.common.retry} title={t.common.retry} onClick={() => void load()}><RefreshCw size={14} className={busy ? 'animate-spin' : ''} /></button><button className="workspace-icon-button" disabled={!unread || busy} title={text('Đọc tất cả', 'Read all')} aria-label={text('Đọc tất cả', 'Read all')} onClick={() => void mark(true)}><CheckCheck size={15} /></button><button className="workspace-icon-button" title={text('Cấu hình thông báo', 'Notification settings')} aria-label={text('Cấu hình thông báo', 'Notification settings')} onClick={() => { setOpen(false); navigate('/settings?section=notifications'); }}><Settings2 size={15} /></button></div></header>
      <div className="notification-filters"><Select value={category} onValueChange={setCategory}><SelectTrigger aria-label={text('Loại thông báo', 'Notification category')}><SelectValue /></SelectTrigger><SelectContent>{[['all', text('Tất cả', 'All')], ['learning', text('Học tập', 'Learning')], ['jobs', text('Tác vụ & học liệu', 'Jobs & sources')], ['approval', text('Cần duyệt', 'Needs approval')], ['system', text('Hệ thống', 'System')]].map(([key, label]) => <SelectItem key={key} value={key}>{label}</SelectItem>)}</SelectContent></Select><label><input type="checkbox" checked={unreadOnly} onChange={event => setUnreadOnly(event.target.checked)} />{text('Chưa đọc', 'Unread')}</label></div>
      {error && <p role="alert" className="notification-error">{error}</p>}
      {syncError && <p role="status" className="notification-error">{text('Chưa kiểm tra được lịch nhắc mới; hộp thư vẫn dùng được.', 'New reminders could not be checked; your inbox is still available.')}</p>}
      <div className="notification-list">
        {busy && !rows.length ? <p className="settings-empty" role="status"><Loader2 size={18} className="animate-spin" /></p> : !rows.length && !error ? <p className="settings-empty">{text('Không có thông báo trong bộ lọc này.', 'No notifications match this filter.')}</p> : rows.map(row => <article data-notification-type={row.type} key={row.id} className={`notification-item${row.isRead ? '' : ' is-unread'}`}>
          <button className="notification-summary" aria-expanded={expanded === row.id} onClick={() => setExpanded(expanded === row.id ? null : row.id)}>{row.type === 'study_review' ? <Clock3 size={15} /> : row.type === 'learning_goal' ? <Target size={15} /> : row.type === 'learning_continue' ? <CirclePlay size={15} /> : row.type === 'learning_task' ? <ListTodo size={15} /> : <Bell size={15} />}<span><strong>{row.title}</strong><small>{new Date(row.createdAt).toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US')}</small></span><ChevronDown size={14} /></button>
          <p className={expanded === row.id ? '' : 'line-clamp-2'}>{row.message}</p>
          {expanded === row.id && <div className="notification-actions">{row.actionUrl && <button onClick={() => void follow(row)}>{text('Mở nội dung', 'Open item')}</button>}{!row.isRead && <button onClick={() => void mark(false, row)}>{text('Đánh dấu đã đọc', 'Mark read')}</button>}</div>}
        </article>)}
      </div>
      <footer className="notification-footer"><span>{rows.length}/{total}</span>{rows.length < total && <button disabled={busy} onClick={() => void load(true, rows.length)}>{busy ? <Loader2 size={14} className="animate-spin" /> : t.common.loadMore}</button>}</footer>
    </PopoverContent>
  </Popover>;
}
