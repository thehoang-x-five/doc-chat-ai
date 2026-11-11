import { useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { Check, Loader2, Moon, RotateCcw, Sun } from 'lucide-react';
import type { AppOutletContext } from '@/App';
import { useI18n } from '@/lib/i18n';
import { usePersonalPreferences } from '@/lib/personalPreferences';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { MessageContent } from '@/components/chat/MessageContent';

export default function AppearanceSettings() {
  const { theme, setTheme, pushToast } = useOutletContext<AppOutletContext>();
  const { t, language, setLanguage } = useI18n();
  const preferences = usePersonalPreferences();
  const [draft, setDraft] = useState<typeof preferences.data.display | null>(null);
  const value = draft || preferences.data?.display;
  const text = (vi: string, en: string) => language === 'vi' ? vi : en;
  const persist = async () => {
    if (!preferences.data || !draft) return;
    try { await preferences.save({ ...preferences.data, display: draft }); setDraft(null); pushToast({ type: 'success', message: text('Đã lưu giao diện.', 'Display saved.') }); }
    catch (error) { pushToast({ type: 'error', message: error instanceof Error ? error.message : t.common.error }); }
  };
  return <div className="settings-preferences" aria-labelledby="appearance-title">
    <h2 id="appearance-title">{t.settings.appearance}</h2>
    <div className="settings-theme-options" role="group" aria-label={t.settings.theme}>
      {(['light', 'dark'] as const).map(mode => <button key={mode} data-theme-choice={mode} aria-pressed={theme === mode} onClick={() => setTheme(mode)}><span className={`settings-theme-preview ${mode}`}><i /><i /><i /></span><span>{mode === 'light' ? <Sun size={15} /> : <Moon size={15} />}{mode === 'light' ? t.settings.light : t.settings.dark}{theme === mode && <Check size={14} />}</span></button>)}
    </div>
    <div className="settings-field-row"><span>{t.settings.uiLanguage}</span><div className="settings-segment" role="group" aria-label={t.settings.uiLanguage}><button aria-pressed={language === 'vi'} onClick={() => setLanguage('vi')}>Tiếng Việt</button><button aria-pressed={language === 'en'} onClick={() => setLanguage('en')}>English</button></div></div>
    {preferences.isPending && <p role="status"><Loader2 className="animate-spin" size={16} /></p>}
    {preferences.isError && <p className="settings-error" role="alert">{text('Không tải được tùy chọn hiển thị.', 'Could not load display settings.')} <button onClick={() => void preferences.refetch()}>{t.common.retry}</button></p>}
    {value && <>
      <div className="settings-field-row"><label htmlFor="learning-text-size">{text('Cỡ chữ nội dung', 'Content text size')}</label><Select value={String(value.text_size)} onValueChange={size => setDraft({ ...value, text_size: Number(size) as typeof value.text_size })}><SelectTrigger id="learning-text-size"><SelectValue /></SelectTrigger><SelectContent>{[13, 14, 15, 16, 18].map(size => <SelectItem key={size} value={String(size)}>{size} px</SelectItem>)}</SelectContent></Select></div>
      <div className="settings-field-row"><label htmlFor="learning-line-spacing">{text('Giãn dòng', 'Line spacing')}</label><Select value={value.line_spacing} onValueChange={line_spacing => setDraft({ ...value, line_spacing: line_spacing as typeof value.line_spacing })}><SelectTrigger id="learning-line-spacing"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="compact">{text('Gọn', 'Compact')}</SelectItem><SelectItem value="normal">{text('Tiêu chuẩn', 'Normal')}</SelectItem><SelectItem value="relaxed">{text('Thoáng', 'Relaxed')}</SelectItem></SelectContent></Select></div>
      <div className="settings-field-row"><label htmlFor="code-line-numbers">{text('Số dòng trong code', 'Code line numbers')}</label><Switch id="code-line-numbers" checked={value.code_line_numbers} onCheckedChange={code_line_numbers => setDraft({ ...value, code_line_numbers })} /></div>
      <div className="settings-field-row"><label htmlFor="code-wrap">{text('Ngắt dòng code dài', 'Wrap long code lines')}</label><Switch id="code-wrap" checked={value.code_wrap} onCheckedChange={code_wrap => setDraft({ ...value, code_wrap })} /></div>
      <div className="settings-content-preview" data-display-preview style={{ fontSize: value.text_size, lineHeight: value.line_spacing === 'compact' ? 1.45 : value.line_spacing === 'relaxed' ? 1.9 : 1.65 }}><p>{text('Một ví dụ nhỏ giúp bạn đối chiếu kiến thức với dữ liệu và tự kiểm tra lại cách giải.', 'A short example helps connect knowledge to evidence and check your reasoning.')}</p><MessageContent displayPreferences={value} content={'```python\nfor topic in learning_plan:\n    practice(topic)\n    review_evidence(topic)\n```'} /></div>
      <div className="settings-save-row"><button className="workspace-icon-button" disabled={preferences.saving || !draft} onClick={() => setDraft(null)} aria-label={t.common.cancel} title={t.common.cancel}><RotateCcw size={15} /></button><button data-save-display className="settings-primary-button" disabled={!draft || preferences.saving} onClick={() => void persist()}>{preferences.saving ? <Loader2 size={15} className="animate-spin" /> : <Check size={15} />}{t.common.save}</button></div>
    </>}
  </div>;
}
