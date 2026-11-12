import { useCallback, useEffect, useRef, useState } from 'react';
import { Check, History, Loader2, Plus, RefreshCw, Search, Trash2, X } from 'lucide-react';
import { agentsApi, type AgentMemoryAudit, type AgentMemoryEntry, type AgentMemoryScope, type AgentMemoryStatus } from '@/lib/agentsApi';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { isResourceUnavailable } from '@/lib/resourceAccess';
import { useI18n } from '@/lib/i18n';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';

export function AgentMemoryPanel({ workspaceId, scope, targetId, canWrite, active = true, reviewRequest }: {
  workspaceId: string; scope: AgentMemoryScope; targetId: string; canWrite: boolean; active?: boolean; reviewRequest?: string | null;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [status, setStatus] = useState<Exclude<AgentMemoryStatus, 'deleted'>>(reviewRequest ? 'pending' : 'approved');
  const [query, setQuery] = useState('');
  const [rows, setRows] = useState<AgentMemoryEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [adding, setAdding] = useState(false);
  const [content, setContent] = useState('');
  const [expiry, setExpiry] = useState('90');
  const [confirm, setConfirm] = useState<AgentMemoryEntry | null>(null);
  const [history, setHistory] = useState<{ id: string; items: AgentMemoryAudit[] } | null>(null);
  useEffect(() => { if (reviewRequest) { setStatus('pending'); setQuery(''); setRows([]); setHistory(null); } }, [reviewRequest]);
  const requestId = useRef(crypto.randomUUID());
  const generation = useRef(0);
  const mutation = useRef(false);
  const session = useRef(sessionGeneration()).current;
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const current = useCallback((ticket: number) => alive.current && generation.current === ticket && isCurrentSession(session), [session]);
  const fail = useCallback((cause: unknown) => {
    setError(cause instanceof Error ? cause.message : String(cause));
    if (isResourceUnavailable(cause)) { setRows([]); setTotal(0); setHistory(null); setContent(''); setAdding(false); }
  }, []);
  const load = useCallback(async (offset = 0) => {
    if (mutation.current) return;
    const ticket = ++generation.current;
    setBusy(true); setError('');
    try {
      const page = await agentsApi.memories(workspaceId, scope, targetId, status, query.trim(), offset);
      if (current(ticket)) { setRows(old => offset ? [...old, ...page.items.filter(item => !old.some(row => row.id === item.id))] : page.items); setTotal(page.total); }
    } catch (cause) { if (current(ticket)) fail(cause); }
    finally { if (current(ticket)) setBusy(false); }
  }, [workspaceId, scope, targetId, status, query, current, fail]);
  useEffect(() => {
    if (!active) return;
    const timer = setTimeout(() => void load(), 200);
    return () => clearTimeout(timer);
  }, [load, active]);
  async function mutate(action: () => Promise<unknown>, created = false) {
    if (!canWrite || mutation.current) return;
    mutation.current = true;
    const ticket = ++generation.current;
    setBusy(true); setSaving(true); setError('');
    try {
      await action();
      if (current(ticket)) {
        if (created) { setContent(''); setAdding(false); requestId.current = crypto.randomUUID(); }
        setHistory(null);
        mutation.current = false;
        await load();
      }
    } catch (cause) { if (current(ticket)) fail(cause); }
    finally { mutation.current = false; if (alive.current && isCurrentSession(session)) { setBusy(false); setSaving(false); } }
  }
  async function showHistory(entry: AgentMemoryEntry) {
    if (busy) return;
    if (history?.id === entry.id) { setHistory(null); return; }
    const ticket = ++generation.current;
    setBusy(true); setError('');
    try { const value = await agentsApi.memoryHistory(workspaceId, scope, targetId, entry.id); if (current(ticket)) setHistory({ id: entry.id, items: value.items }); }
    catch (cause) { if (current(ticket)) fail(cause); }
    finally { if (current(ticket)) setBusy(false); }
  }
  const labels = vi ? { approved: 'Đã duyệt', pending: 'Cần duyệt', rejected: 'Đã bỏ qua' } : { approved: 'Approved', pending: 'Pending', rejected: 'Rejected' };
  return <section data-agent-memory={scope} className="mx-auto flex w-full min-w-0 max-w-3xl flex-col gap-3">
    <div className="flex min-w-0 items-center gap-2">
      <label className="flex min-w-0 flex-1 items-center gap-2 rounded-md border border-border px-2"><Search size={14} className="shrink-0 text-muted-foreground" /><input data-memory-search value={query} maxLength={200} disabled={saving} onChange={event => setQuery(event.target.value)} placeholder={vi ? 'Tìm ghi nhớ...' : 'Search memories...'} aria-label={vi ? 'Tìm ghi nhớ' : 'Search memories'} className="h-9 min-w-0 flex-1 bg-transparent text-xs outline-none" /></label>
      <Select value={status} disabled={busy} onValueChange={value => { setRows([]); setHistory(null); setStatus(value as typeof status); }}><SelectTrigger data-memory-status className="h-9 w-[110px] shrink-0 text-xs" aria-label={vi ? 'Trạng thái ghi nhớ' : 'Memory status'}><SelectValue /></SelectTrigger><SelectContent>{Object.entries(labels).map(([value, label]) => <SelectItem data-memory-filter={value} key={value} value={value}>{label}</SelectItem>)}</SelectContent></Select>
    </div>
    <div className="flex items-center gap-1"><span className="mr-auto text-xs text-muted-foreground">{scope === 'agent' ? (vi ? 'Bộ nhớ riêng' : 'Private memory') : (vi ? 'Bộ nhớ chung của nhóm' : 'Shared group memory')} · {total}</span><button type="button" className="workspace-icon-button" disabled={busy} onClick={() => void load()} aria-label={vi ? 'Tải lại ghi nhớ' : 'Reload memories'} title={vi ? 'Tải lại ghi nhớ' : 'Reload memories'}><RefreshCw size={14} /></button><button type="button" className="workspace-icon-button" data-memory-add disabled={busy || !canWrite} aria-expanded={adding} onClick={() => setAdding(value => !value)} aria-label={vi ? 'Thêm ghi nhớ' : 'Add memory'} title={vi ? 'Thêm ghi nhớ' : 'Add memory'}>{adding ? <X size={14} /> : <Plus size={14} />}</button></div>
    {error && <p role="alert" className="break-words text-xs text-destructive">{error}</p>}
    {adding && <form data-memory-form className="space-y-2" onSubmit={event => { event.preventDefault(); if (content.trim()) void mutate(() => agentsApi.addMemory(workspaceId, scope, targetId, requestId.current, content.trim(), expiry === 'never' ? null : Number(expiry)), true); }}>
      <textarea data-memory-content rows={3} maxLength={2000} value={content} disabled={saving || !canWrite} onChange={event => { requestId.current = crypto.randomUUID(); setContent(event.target.value); }} aria-label={vi ? 'Nội dung ghi nhớ' : 'Memory content'} className="w-full resize-y rounded-md border border-border bg-background p-2 text-sm" />
      <div className="flex gap-2"><Select value={expiry} disabled={saving} onValueChange={value => { requestId.current = crypto.randomUUID(); setExpiry(value); }}><SelectTrigger aria-label={vi ? 'Lưu trong' : 'Retention'} className="h-8 flex-1 text-xs"><SelectValue /></SelectTrigger><SelectContent>{['7', '30', '90', 'never'].map(value => <SelectItem key={value} value={value}>{value === 'never' ? (vi ? 'Không hết hạn' : 'No expiry') : `${value} ${vi ? 'ngày' : 'days'}`}</SelectItem>)}</SelectContent></Select><button type="submit" data-memory-save disabled={busy || !canWrite || !content.trim()} className="inline-flex items-center gap-2 rounded-md bg-primary px-3 text-xs text-primary-foreground disabled:opacity-50"><Check size={14} />{vi ? 'Lưu' : 'Save'}</button></div>
    </form>}
    {busy && <Loader2 role="status" size={15} className="animate-spin text-muted-foreground" />}
    <div className="space-y-2">{rows.map(entry => {
      const expired = !!entry.expires_at && new Date(entry.expires_at).getTime() <= Date.now();
      return <article key={entry.id} data-memory-entry={entry.id} className="min-w-0 rounded-md border border-border p-3">
        <p className="whitespace-pre-wrap break-words text-sm leading-relaxed [overflow-wrap:anywhere]">{entry.content}</p>
        <div className="mt-2 flex min-w-0 items-center gap-1"><span className="mr-auto min-w-0 text-[11px] text-muted-foreground">{entry.provenance.source === 'manual' ? (vi ? 'Bạn đã thêm' : 'Added by you') : (vi ? 'Agent đề xuất' : 'Agent proposal')}{entry.expires_at ? ` · ${expired ? (vi ? 'Hết hạn' : 'Expired') : (vi ? 'Đến' : 'Until')} ${new Date(entry.expires_at).toLocaleDateString(vi ? 'vi-VN' : 'en-US')}` : ''}</span>
          {entry.status === 'pending' && <><button type="button" data-memory-approve className="workspace-icon-button text-primary" disabled={busy || !canWrite || expired} title={vi ? 'Duyệt ghi nhớ' : 'Approve memory'} aria-label={vi ? 'Duyệt ghi nhớ' : 'Approve memory'} onClick={() => void mutate(() => agentsApi.reviewMemory(workspaceId, scope, targetId, entry, 'approve'))}><Check size={14} /></button><button type="button" data-memory-reject className="workspace-icon-button" disabled={busy || !canWrite} title={vi ? 'Bỏ qua ghi nhớ' : 'Reject memory'} aria-label={vi ? 'Bỏ qua ghi nhớ' : 'Reject memory'} onClick={() => void mutate(() => agentsApi.reviewMemory(workspaceId, scope, targetId, entry, 'reject'))}><X size={14} /></button></>}
          <button type="button" data-memory-history className="workspace-icon-button" disabled={busy} title={vi ? 'Lịch sử ghi nhớ' : 'Memory history'} aria-label={vi ? 'Lịch sử ghi nhớ' : 'Memory history'} onClick={() => void showHistory(entry)}><History size={14} /></button><button type="button" data-memory-delete className="workspace-icon-button" disabled={busy || !canWrite} title={vi ? 'Xóa ghi nhớ' : 'Delete memory'} aria-label={vi ? 'Xóa ghi nhớ' : 'Delete memory'} onClick={() => setConfirm(entry)}><Trash2 size={14} /></button>
        </div>
        {entry.provenance.source_quote && <details className="mt-2 text-xs text-muted-foreground"><summary className="cursor-pointer">{vi ? 'Nguồn đề xuất' : 'Proposal source'}</summary><p className="mt-2 whitespace-pre-wrap break-words [overflow-wrap:anywhere]">{entry.provenance.source_quote}</p></details>}
        {history?.id === entry.id && <ul data-memory-audit className="mt-2 space-y-1 text-[11px] text-muted-foreground">{history.items.map(item => <li key={item.revision}>v{item.revision} · {({ create: vi ? 'Đã thêm' : 'Created', propose: vi ? 'Đã đề xuất' : 'Proposed', approve: vi ? 'Đã duyệt' : 'Approved', reject: vi ? 'Đã bỏ qua' : 'Rejected', delete: vi ? 'Đã xóa' : 'Deleted' } as Record<string, string>)[item.action] || item.action} · {new Date(item.occurred_at).toLocaleString(vi ? 'vi-VN' : 'en-US')}</li>)}</ul>}
      </article>;
    })}</div>
    {!busy && !error && !rows.length && <p className="py-5 text-center text-xs text-muted-foreground">{vi ? 'Chưa có ghi nhớ.' : 'No memories.'}</p>}
    {rows.length < total && <button type="button" data-memory-more disabled={busy} onClick={() => void load(rows.length)} className="self-center p-2 text-xs text-muted-foreground">{vi ? 'Xem thêm' : 'Show more'}</button>}
    <AlertDialog open={!!confirm} onOpenChange={open => { if (!open) setConfirm(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Xóa ghi nhớ?' : 'Delete memory?'}</AlertDialogTitle><AlertDialogDescription>{vi ? 'Nội dung và đoạn nguồn sẽ bị xóa. Lịch sử chỉ giữ mã băm, thời điểm và hành động; tin nhắn gốc không thay đổi.' : 'The content and source quote will be erased. The audit keeps only a hash, timestamp and action; original messages are unchanged.'}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Hủy' : 'Cancel'}</AlertDialogCancel><AlertDialogAction data-memory-confirm-delete onClick={() => { const entry = confirm; setConfirm(null); if (entry) void mutate(() => agentsApi.reviewMemory(workspaceId, scope, targetId, entry, 'delete')); }}>{vi ? 'Xóa' : 'Delete'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </section>;
}
