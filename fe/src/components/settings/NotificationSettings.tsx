import { useState } from 'react';
import { Check, Loader2, RotateCcw } from 'lucide-react';
import { useI18n } from '@/lib/i18n';
import { usePersonalPreferences, type PersonalPreferences } from '@/lib/personalPreferences';
import { Switch } from '@/components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

export default function NotificationSettings() {
  const { t, language } = useI18n();
  const preferences = usePersonalPreferences();
  const [draft, setDraft] = useState<PersonalPreferences['reminders'] | null>(null);
  const [message, setMessage] = useState('');
  const value = draft || preferences.data?.reminders;
  const text = (vi: string, en: string) => language === 'vi' ? vi : en;
  const save = async () => {
    if (!draft || !preferences.data) return;
    try { await preferences.save({ ...preferences.data, reminders: draft }); setDraft(null); setMessage(text('Đã lưu cấu hình thông báo.', 'Notification settings saved.')); }
    catch (error) { setMessage(error instanceof Error ? error.message : t.common.error); }
  };
  return <div className="settings-preferences" data-notification-settings>
    {preferences.isPending && <p role="status"><Loader2 className="animate-spin" size={18} /></p>}
    {preferences.isError && <p role="alert" className="settings-error">{text('Không tải được cấu hình.', 'Could not load preferences.')} <button onClick={() => void preferences.refetch()}>{t.common.retry}</button></p>}
    {value && <>
      <h2>{text('Nhắc học cá nhân', 'Personal learning reminders')}</h2>
      <div className="settings-field-row"><label htmlFor="reminder-enabled">{text('Bật nhắc học', 'Enable learning reminders')}</label><Switch id="reminder-enabled" checked={value.enabled} onCheckedChange={enabled => { setMessage(''); setDraft({ ...value, enabled }); }} /></div>
      <div className="settings-field-row"><label htmlFor="reminder-hour">{text('Giờ tổng hợp nhắc học', 'Learning reminder time')}</label><Select value={String(value.hour)} onValueChange={hour => setDraft({ ...value, hour: Number(hour) })}><SelectTrigger id="reminder-hour"><SelectValue /></SelectTrigger><SelectContent>{Array.from({ length: 24 }, (_, hour) => <SelectItem key={hour} value={String(hour)}>{String(hour).padStart(2, '0')}:00</SelectItem>)}</SelectContent></Select></div>
      <div className="settings-field-row"><label htmlFor="reminder-timezone">{text('Múi giờ', 'Timezone')}</label><input id="reminder-timezone" value={value.timezone} maxLength={64} onChange={event => setDraft({ ...value, timezone: event.target.value })} /></div>
      {(['reviews', 'goals', 'tasks', 'unfinished', 'calendar'] as const).map(key => <div className="settings-field-row" key={key}><label htmlFor={`reminder-${key}`}>{({ reviews: text('Flashcard/chủ đề đến lịch ôn', 'Due flashcards and topic reviews'), goals: text('Mục tiêu gần hạn, quá hạn', 'Upcoming and overdue goals'), tasks: text('Việc học chưa xong đến hạn', 'Due unfinished study tasks'), unfinished: text('Bài đã lưu đang làm dở', 'Saved unfinished practice'), calendar: text('Buổi học có nhắc lịch', 'Scheduled study sessions') })[key]}</label><Switch id={`reminder-${key}`} checked={value[key]} onCheckedChange={checked => setDraft({ ...value, [key]: checked })} /></div>)}
      <p className="settings-caption">{text('Nhắc học được kiểm khi ứng dụng đang mở. Buổi học dùng thời điểm nhắc đã chọn trong lịch; không gửi email hoặc push khi đóng ứng dụng.', 'Reminders are checked while the app is open. Study sessions use their configured calendar alerts. No email or off-app push is sent.')}</p>
      {message && <p role="status" className="settings-caption">{message}</p>}
      <div className="settings-save-row"><button className="workspace-icon-button" disabled={!draft || preferences.saving} aria-label={t.common.cancel} title={t.common.cancel} onClick={() => { setDraft(null); setMessage(''); }}><RotateCcw size={15} /></button><button data-save-reminders className="settings-primary-button" disabled={!draft || preferences.saving} onClick={() => void save()}>{preferences.saving ? <Loader2 size={15} className="animate-spin" /> : <Check size={15} />}{t.common.save}</button></div>
    </>}
  </div>;
}
