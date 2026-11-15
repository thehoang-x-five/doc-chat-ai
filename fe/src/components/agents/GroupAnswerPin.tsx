import { useEffect, useRef, useState } from 'react';
import { Loader2, Pin } from 'lucide-react';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { agentsApi, type AgentGroup } from '@/lib/agentsApi';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { useI18n } from '@/lib/i18n';

export function GroupAnswerPin({ workspaceId, conversationId, messageId, exchangeId, sourceRunId, content, group, disabled, active, onSaved }: {
  workspaceId: string; conversationId: string; messageId: string; exchangeId?: string; sourceRunId?: string; content: string; group: AgentGroup;
  disabled: boolean; active: boolean; onSaved: (saved: AgentGroup) => void;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [open, setOpen] = useState(false);
  const [quote, setQuote] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const generation = useRef(0);
  const revision = useRef(group.revision);
  const selection = useRef('');
  useEffect(() => {
    const fence = generation;
    if (!active) { setOpen(false); setBusy(false); }
    return () => { fence.current++; };
  }, [active]);
  function captureSelection() {
    const selected = window.getSelection();
    const element = document.getElementById(exchangeId ? `agent-answer-${exchangeId}` : `message-${messageId}`);
    selection.current = selected && element?.contains(selected.anchorNode) && element.contains(selected.focusNode) ? selected.toString().trim() : '';
  }
  function changeOpen(value: boolean) {
    if (busy) return;
    if (value) {
      const selected = selection.current;
      selection.current = '';
      setQuote(selected || content.trim());
      setError(selected && !content.includes(selected) ? (vi ? 'Đoạn chọn không khớp văn bản gốc. Chọn lại một đoạn nguyên văn.' : 'The selection does not match the original text. Choose an exact passage.') : '');
      revision.current = group.revision;
    }
    setOpen(value);
  }
  async function pin() {
    if (busy || disabled || !active || !quote.trim() || quote.length > 4000) return;
    const ticket = ++generation.current;
    const session = sessionGeneration();
    setBusy(true); setError('');
    try {
      const saved = await agentsApi.pinAnswer(workspaceId, conversationId, revision.current, messageId, quote.trim(), exchangeId, sourceRunId);
      if (ticket === generation.current && isCurrentSession(session)) { onSaved(saved); setOpen(false); }
    } catch (cause) {
      if (ticket === generation.current && isCurrentSession(session)) setError(cause instanceof Error ? cause.message : String(cause));
    } finally { if (ticket === generation.current && isCurrentSession(session)) setBusy(false); }
  }
  const pinned = group.config.whiteboard?.some(entry => (sourceRunId ? entry.source_run_id === sourceRunId : entry.source_message_id === messageId) && (entry.source_exchange_id || undefined) === exchangeId);
  return <Popover modal={false} open={active && open} onOpenChange={changeOpen}>
    <PopoverTrigger asChild><button type="button" data-answer-pin={messageId} className={`workspace-icon-button ${pinned ? 'text-primary' : ''}`} disabled={disabled || busy} onPointerDown={captureSelection} title={vi ? 'Ghim vào bộ nhớ nhóm' : 'Pin to group memory'} aria-label={vi ? 'Ghim vào bộ nhớ nhóm' : 'Pin to group memory'}><Pin size={14} strokeWidth={1.6} /></button></PopoverTrigger>
    <PopoverContent side="top" align="start" collisionPadding={12} className="w-[min(360px,calc(100vw-24px))] space-y-3 p-3" data-answer-pin-popover>
      <h4 className="text-sm font-normal">{vi ? 'Ghim vào bộ nhớ nhóm' : 'Pin to group memory'}</h4>
      <label className="block space-y-1 text-xs text-muted-foreground">{vi ? 'Đoạn ghim' : 'Pinned passage'}<textarea data-answer-pin-quote rows={5} value={quote} onChange={event => { setQuote(event.target.value); setError(''); }} disabled={busy} className="max-h-60 w-full resize-y rounded-md border border-border bg-background p-2 text-xs leading-relaxed text-foreground [overflow-wrap:anywhere]" /></label>
      <div className="flex items-center justify-between gap-2 text-[11px] text-muted-foreground"><span>{vi ? 'Ngữ cảnh chung · Chưa kiểm chứng' : 'Shared context · Unverified'}</span><span className={quote.length > 4000 ? 'text-destructive' : ''}>{quote.length}/4000</span></div>
      {error && <p role="alert" className="break-words text-xs text-destructive">{error}</p>}
      <button type="button" data-answer-pin-confirm disabled={busy || disabled || !quote.trim() || quote.length > 4000} onClick={() => void pin()} className="flex w-full items-center justify-center gap-2 rounded-md bg-primary p-2 text-xs text-primary-foreground disabled:opacity-50">{busy ? <Loader2 size={14} className="animate-spin" /> : <Pin size={14} />}{vi ? 'Ghim' : 'Pin'}</button>
    </PopoverContent>
  </Popover>;
}
