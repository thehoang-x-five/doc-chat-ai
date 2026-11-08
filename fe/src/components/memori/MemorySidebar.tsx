import { useEffect, useRef, useState, type ReactNode } from 'react';
import { useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { Brain, Check, CheckSquare, Loader2, MessageSquareMore, MoreHorizontal, Pin, Plus, RefreshCw, Search, Settings2, Trash2, X } from 'lucide-react';
import { apiClient } from '@/lib/api';
import { useAuthStore } from '@/lib/authStore';
import { useI18n } from '@/lib/i18n';
import { remainingMemorySelection } from '@/lib/memoryGraph';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import type { MemoriFact, PendingMemoryFact } from '@/types/memori';
import { MemoryGraph } from './MemoryGraph';
import './memoryPanel.css';

interface MemorySidebarProps {
  workspaceId: string;
  entityId: string;
  currentQuery?: string;
  className?: string;
  onClose?: () => void;
}

export function MemorySidebar({ workspaceId, entityId, currentQuery = '', className = '', onClose }: MemorySidebarProps) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const text = (vn: string, en: string) => vi ? vn : en;
  const client = useQueryClient();
  const [search, setSearch] = useState('');
  const [tab, setTab] = useState('recall');
  const [debounced, setDebounced] = useState('');
  const [autoRecall, setAutoRecall] = useState(true);
  const [selection, setSelection] = useState<number[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [addOpen, setAddOpen] = useState(false);
  const [draft, setDraft] = useState('');
  const [importance, setImportance] = useState(1);
  const mounted = useRef(false);
  const mutationLock = useRef(false);
  const scope = ['memory', 'workspace-panel', workspaceId, entityId];
  const scopeParams = { workspaceId, entityId, memoryType: 'memory' as const };
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(search.trim()), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const facts = useInfiniteQuery({
    queryKey: [...scope, 'facts'],
    queryFn: ({ pageParam }) => apiClient.listFacts({ ...scopeParams, limit: 50, offset: pageParam }),
    initialPageParam: 0,
    getNextPageParam: (lastPage, pages) => lastPage.length === 50 ? pages.length * 50 : undefined,
  });
  const recallQuery = debounced || (autoRecall && currentQuery.trim().length > 3 ? currentQuery.trim() : '');
  const recall = useQuery({
    queryKey: [...scope, 'recall', recallQuery],
    queryFn: () => apiClient.recallFacts({ ...scopeParams, query: recallQuery, limit: 12 }),
    enabled: Boolean(recallQuery),
  });
  const graph = useQuery({ queryKey: [...scope, 'graph'], queryFn: () => apiClient.getKnowledgeGraph({ ...scopeParams, limit: 150 }) });
  const stats = useQuery({ queryKey: [...scope, 'stats'], queryFn: () => apiClient.getMemoryStats(scopeParams) });
  const pending = useQuery({
    queryKey: [...scope, 'pending'],
    queryFn: () => apiClient.listPendingMemoryFacts({ workspaceId, entityId, limit: 100 }),
    refetchInterval: 10_000,
  });
  const saved = [...new Map((facts.data?.pages.flat() ?? []).filter(fact => fact.memoryType !== 'study').map(fact => [fact.id, fact])).values()];
  const recalled = (recall.data?.facts ?? []).filter(fact => fact.memoryType !== 'study');
  const recent = [...saved].sort((a, b) => (Date.parse(b.createdAt || '') || 0) - (Date.parse(a.createdAt || '') || 0) || b.id - a.id).slice(0, 6);
  const refresh = () => { void client.invalidateQueries({ queryKey: scope }); };

  // Fence local publication too: the panel may close while a server write finishes.
  async function mutate(operation: () => Promise<void>): Promise<boolean> {
    if (mutationLock.current || useAuthStore.getState().user?.id !== entityId
      || localStorage.getItem('currentWorkspaceId') !== workspaceId) return false;
    mutationLock.current = true;
    setBusy(true);
    setError('');
    const startToken = useAuthStore.getState().accessToken;
    const active = () => mounted.current && useAuthStore.getState().user?.id === entityId
      && useAuthStore.getState().accessToken === startToken && localStorage.getItem('currentWorkspaceId') === workspaceId;
    try {
      await operation();
      if (!active()) return false;
      await client.invalidateQueries({ queryKey: scope });
      for (const kind of ['facts', 'graph', 'stats']) void client.invalidateQueries({ queryKey: ['memory', kind] });
      return active();
    } catch {
      if (active()) setError(text('Không thể lưu thay đổi. Vui lòng thử lại.', 'Could not save changes. Please retry.'));
      return false;
    } finally {
      mutationLock.current = false;
      if (mounted.current) setBusy(false);
    }
  }
  const add = async () => {
    const content = draft.trim();
    if (!content) return;
    const success = await mutate(async () => {
      const ids = await apiClient.addFacts({ workspaceId, entityId, facts: [{ content, importanceScore: importance, memoryType: 'memory', sourceType: 'manual' }] });
      if (!ids.length) throw new Error('No new fact persisted');
    });
    if (success) { setDraft(''); setImportance(1); setAddOpen(false); }
  };
  const deleteSelected = async () => {
    const ids = [...(selection ?? [])];
    let deleted: number[] = [];
    const success = await mutate(async () => { const result = await apiClient.deleteFacts(ids, workspaceId); deleted = result.deletedIds; });
    if (!success) return;
    const remaining = remainingMemorySelection(ids, deleted);
    setSelection(remaining.length ? remaining : null);
    if (remaining.length) setError(text(`${remaining.length} sự kiện chưa xóa được.`, `${remaining.length} facts could not be deleted.`));
  };
  const content = (fact: MemoriFact | PendingMemoryFact) => (vi ? fact.contentVi : fact.contentEn) || fact.content;
  const iconButton = (label: string, icon: ReactNode, click: () => void, disabled = false) => <button type="button" className="workspace-icon-button" title={label} aria-label={label} onClick={click} disabled={disabled}>{icon}</button>;
  const factRow = (fact: MemoriFact, isRecall: boolean, readOnly = isRecall) => <article className={`memory-fact${readOnly ? ' memory-fact-recalled' : ''}`} key={fact.id} data-memory-fact={fact.id}>
    <div className="memory-fact-heading">
      {selection !== null && !readOnly && <input type="checkbox" aria-label={text('Chọn sự kiện', 'Select fact')} checked={selection.includes(fact.id)} disabled={busy || (selection.length >= 100 && !selection.includes(fact.id))} onChange={event => setSelection(old => event.target.checked ? [...new Set([...(old ?? []), fact.id])].slice(0, 100) : (old ?? []).filter(id => id !== fact.id))} />}
      {fact.sourceType === 'conversation' ? <MessageSquareMore size={12} className="memory-source-icon" /> : <Plus size={12} className="memory-source-icon" />}
      <span className="memory-muted">{fact.sourceType === 'conversation' ? text('Từ hội thoại', 'From chat') : text('Thêm thủ công', 'Added manually')}</span>
      {fact.isPinned && <Pin size={12} className="text-primary" aria-label={text('Đã ghim', 'Pinned')} />}
      {!readOnly && <FactActions key={`${fact.id}:${fact.importanceScore}:${fact.isPinned}`} fact={fact} busy={busy} mutate={mutate} workspaceId={workspaceId} />}
    </div>
    <p>{content(fact)}</p>
    <div className="memory-fact-meta">{!readOnly && <span>{text('Quan trọng', 'Importance')} {fact.importanceScore ?? 1}/10</span>}
      {isRecall && Number.isFinite(fact.similarity) && <span className="memory-match">{Math.round(Math.max(0, Math.min(1, fact.similarity)) * 100)}% {text('khớp', 'match')}</span>}
      {fact.createdAt && <time dateTime={fact.createdAt}>{new Date(fact.createdAt).toLocaleDateString(vi ? 'vi-VN' : 'en-US')}</time>}
    </div>
  </article>;
  return <div className={`chat-details-surface memory-panel ${className}`} data-chat-panel="memory" data-memory-mode={tab}>
    <header className="reader-toolbar chat-panel-header"><Brain size={17} /><h3>{text('Bộ nhớ dài hạn', 'Long-term memory')}</h3>
      <Popover><PopoverTrigger asChild><button className="workspace-icon-button memory-pending-trigger" data-memory-pending-button title={text('Sự kiện chờ duyệt', 'Pending facts')} aria-label={text('Sự kiện chờ duyệt', 'Pending facts')}><MessageSquareMore size={16} />{pending.isError ? <span>!</span> : Boolean(pending.data?.length) && <span>{pending.data!.length >= 100 ? '99+' : pending.data!.length}</span>}</button></PopoverTrigger>
        <PopoverContent align="end" className="memory-popover memory-pending-popover" data-memory-pending>
          <h4>{text('Sự kiện chờ duyệt', 'Pending facts')}</h4>
          {pending.isPending && <p className="memory-empty" role="status">{text('Đang tải…', 'Loading…')}</p>}
          {pending.isError && <p className="memory-error" role="alert">{text('Không tải được sự kiện chờ duyệt.', 'Pending facts unavailable.')}<button onClick={() => void pending.refetch()}>{text('Thử lại', 'Retry')}</button></p>}
          {pending.data?.length === 0 && <p className="memory-empty">{text('Không có sự kiện chờ duyệt.', 'No pending facts.')}</p>}
          {(pending.data ?? []).map(candidate => <PendingCard key={candidate.id} candidate={candidate} content={content(candidate)} busy={busy}
            review={(approve, score) => mutate(() => approve ? apiClient.approvePendingMemoryFact({ workspaceId, entityId, candidateId: candidate.id, importanceScore: score }) : apiClient.rejectPendingMemoryFact({ workspaceId, entityId, candidateId: candidate.id }))} />)}
          {error && <p role="alert" className="memory-error">{error}</p>}
        </PopoverContent>
      </Popover>
      <button type="button" className="workspace-icon-button" data-memory-config aria-pressed={tab === 'config'} aria-label={text('Cấu hình bộ nhớ', 'Memory configuration')} title={text('Cấu hình bộ nhớ', 'Memory configuration')} onClick={() => { setTab(tab === 'config' ? 'recall' : 'config'); setAddOpen(false); }}><Settings2 size={15} /></button>
      {iconButton(text('Làm mới bộ nhớ', 'Refresh memory'), <RefreshCw size={15} className={pending.isFetching || facts.isFetching ? 'animate-spin' : ''} />, refresh, busy)}
      {onClose && iconButton(text('Đóng bộ nhớ', 'Close memory'), <X size={17} />, onClose)}
    </header>
    {tab === 'recall' && <div className="memory-view-heading"><h4>{text('Sự kiện được gợi nhớ', 'Recalled facts')}</h4>{recallQuery && !recall.isPending && !recall.isError && <span>{recalled.length}</span>}</div>}
    {tab === 'recall' && <div className="memory-panel-body chat-scrollbar" data-memory-view="recall">
      <div className="memory-toolbar"><label className="memory-search"><Search size={14} /><input placeholder={text('Tìm sự kiện…', 'Search facts…')} aria-label={text('Tìm sự kiện', 'Search facts')} value={search} onChange={event => setSearch(event.target.value)} />{search && iconButton(text('Xóa tìm kiếm', 'Clear search'), <X size={13} />, () => setSearch(''))}</label></div>
      <section className="memory-recalled">
        <label className="memory-auto"><input type="checkbox" checked={autoRecall} onChange={event => setAutoRecall(event.target.checked)} />{text('Gợi nhớ theo hội thoại', 'Recall from conversation')}</label>
        {recallQuery && <div className="memory-query-context" data-memory-query><span>{debounced ? text('Đang tìm', 'Searching') : text('Theo câu hỏi gần nhất', 'Latest question')}</span><p title={recallQuery}>{recallQuery}</p></div>}
        {!recallQuery && <div className="memory-section-heading memory-recall-heading"><Brain size={14} /><h4>{text('Đã lưu gần đây', 'Recently saved')}</h4></div>}
        {error && <p className="memory-error" role="alert">{error}</p>}
        {recallQuery ? <>
          {recall.isPending && <p className="memory-empty" role="status">{text('Đang gợi nhớ…', 'Recalling…')}</p>}
          {recall.isError && <p className="memory-error" role="alert">{text('Không thể gợi nhớ.', 'Recall unavailable.')}<button onClick={() => void recall.refetch()}>{text('Thử lại', 'Retry')}</button></p>}
          {!recall.isPending && !recall.isError && !recalled.length && <div className="memory-recall-empty" data-memory-recall-empty><Brain size={26} strokeWidth={1.3} /><p>{text('Không có sự kiện liên quan.', 'No relevant facts.')}</p><button className="memory-command" onClick={() => setTab('config')}><Settings2 size={14} />{text('Xem bộ nhớ đã lưu', 'View saved memory')}</button></div>}
          {recalled.map(fact => factRow(fact, true))}
        </> : <div data-memory-recent>
          {facts.isPending && <p className="memory-empty" role="status">{text('Đang tải…', 'Loading…')}</p>}
          {facts.isError && <p className="memory-error" role="alert">{text('Không tải được bộ nhớ.', 'Memory unavailable.')}<button onClick={() => void facts.refetch()}>{text('Thử lại', 'Retry')}</button></p>}
          {recent.map(fact => factRow(fact, false, true))}
          {!facts.isPending && !facts.isError && !recent.length && <div className="memory-recall-empty" data-memory-recall-empty><Brain size={26} strokeWidth={1.3} /><p>{text('Chưa có sự kiện đã lưu.', 'No saved facts yet.')}</p><button className="memory-command" onClick={() => { setTab('config'); setAddOpen(true); }}><Plus size={14} />{text('Thêm sự kiện', 'Add fact')}</button></div>}
        </div>}
      </section>
    </div>}
    {tab === 'config' && <div className="memory-panel-body chat-scrollbar" data-memory-view="config">
      {error && <p className="memory-error" role="alert">{error}</p>}
      <MemoryGraph triples={graph.data ?? []} stats={stats.data} loading={graph.isPending || stats.isPending} failed={graph.isError || stats.isError} retry={refresh} />
      <section data-memory-saved>
      <div className="memory-section-heading memory-saved-heading">
        <h4>{text('Sự kiện đã lưu', 'Saved facts')}</h4>{selection !== null && <span>{selection.length} {text('đã chọn', 'selected')}</span>}
        <Popover open={addOpen} onOpenChange={setAddOpen}><PopoverTrigger asChild><button className="workspace-icon-button" title={text('Thêm sự kiện', 'Add fact')} aria-label={text('Thêm sự kiện', 'Add fact')}><Plus size={16} /></button></PopoverTrigger>
        <PopoverContent align="end" className="memory-popover" data-memory-add>
          <form onSubmit={event => { event.preventDefault(); void add(); }}>
            <h4>{text('Thêm sự kiện', 'Add fact')}</h4>
            <textarea className="memory-input" value={draft} onChange={event => setDraft(event.target.value)} maxLength={10_000} rows={5} required aria-label={text('Nội dung sự kiện', 'Fact content')} />
            <Importance value={importance} onChange={setImportance} disabled={busy} />
            <button className="memory-command" disabled={busy || !draft.trim()} type="submit">{busy ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />}{text('Thêm vào bộ nhớ', 'Add to memory')}</button>
            {error && <p role="alert" className="text-destructive">{error}</p>}
          </form>
        </PopoverContent>
      </Popover>
      {selection === null ? iconButton(text('Xóa hàng loạt', 'Bulk delete'), <Trash2 size={15} />, () => setSelection([])) : <>
        {iconButton(text('Chọn tối đa 100 sự kiện đã tải', 'Select up to 100 loaded facts'), <CheckSquare size={15} />, () => setSelection(selection.length === Math.min(100, saved.length) ? [] : saved.slice(0, 100).map(fact => fact.id)), busy)}
        <Popover><PopoverTrigger asChild><button className="workspace-icon-button text-destructive" disabled={!selection.length || busy} aria-label={text('Xóa đã chọn', 'Delete selected')} title={text('Xóa đã chọn', 'Delete selected')}><Trash2 size={15} /></button></PopoverTrigger>
          <PopoverContent align="end" className="memory-popover"><h4>{text(`Xóa ${selection.length} sự kiện?`, `Delete ${selection.length} facts?`)}</h4><ul className="memory-delete-list">{selection.map(id => <li key={id}>{saved.find(fact => fact.id === id)?.content || `#${id}`}</li>)}</ul><button className="memory-command text-destructive" disabled={busy} onClick={() => void deleteSelected()}><Trash2 size={14} />{text('Xác nhận xóa', 'Confirm deletion')}</button></PopoverContent>
        </Popover>
        {iconButton(text('Hủy chọn', 'Cancel selection'), <X size={15} />, () => setSelection(null), busy)}
      </>}
    </div>
        {facts.isPending && <p className="memory-empty" role="status">{text('Đang tải…', 'Loading…')}</p>}
        {facts.isError && <p className="memory-error" role="alert">{text('Không tải được bộ nhớ.', 'Memory unavailable.')}<button onClick={() => void facts.refetch()}>{text('Thử lại', 'Retry')}</button></p>}
        {!facts.isPending && !facts.isError && !saved.length && <p className="memory-empty">{text('Chưa có sự kiện đã lưu.', 'No saved facts yet.')}</p>}
        {saved.map(fact => factRow(fact, false))}
        {facts.hasNextPage && <button className="memory-command" disabled={facts.isFetchingNextPage || busy} onClick={() => void facts.fetchNextPage()}>{text('Tải thêm', 'Load more')}</button>}
      </section>
    </div>}
  </div>;
}

function Importance({ value, onChange, disabled }: { value: number; onChange: (value: number) => void; disabled?: boolean }) {
  const { language } = useI18n();
  return <label className="memory-importance">{language === 'vi' ? 'Độ quan trọng' : 'Importance'} <output>{value}/10</output><input type="range" min={0} max={10} step={0.5} value={value} onChange={event => onChange(Number(event.target.value))} disabled={disabled} /></label>;
}

function FactActions({ fact, busy, workspaceId, mutate }: {
  fact: MemoriFact; busy: boolean; workspaceId: string; mutate: (operation: () => Promise<void>) => Promise<boolean>;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [score, setScore] = useState(fact.importanceScore ?? 1);
  const run = async (operation: () => Promise<void>) => { if (await mutate(operation)) setOpen(false); };
  return <Popover open={open} onOpenChange={value => { setOpen(value); setConfirm(false); }}>
    <PopoverTrigger asChild><button className="workspace-icon-button memory-fact-more" disabled={busy} title={vi ? 'Thao tác sự kiện' : 'Fact actions'} aria-label={vi ? 'Thao tác sự kiện' : 'Fact actions'}><MoreHorizontal size={15} /></button></PopoverTrigger>
    <PopoverContent align="end" className="memory-popover">
      {confirm ? <><h4>{vi ? 'Xóa sự kiện này?' : 'Delete this fact?'}</h4><p>{fact.content}</p><button className="memory-command text-destructive" disabled={busy} onClick={() => void run(async () => { await apiClient.deleteFact(fact.id, workspaceId); })}><Trash2 size={14} />{vi ? 'Xác nhận xóa' : 'Confirm deletion'}</button><button className="memory-command" onClick={() => setConfirm(false)} disabled={busy}>{vi ? 'Hủy' : 'Cancel'}</button></> : <>
        <button className="memory-command" disabled={busy} onClick={() => void run(async () => { await apiClient.pinFact(fact.id, !fact.isPinned, workspaceId); })}><Pin size={14} />{fact.isPinned ? (vi ? 'Bỏ ghim' : 'Unpin') : (vi ? 'Ghim sự kiện' : 'Pin fact')}</button>
        <Importance value={score} onChange={setScore} disabled={busy || fact.isPinned} />
        <button className="memory-command" disabled={busy || fact.isPinned || score === fact.importanceScore} onClick={() => void run(async () => { await apiClient.updateFactImportance(fact.id, score, workspaceId); })}><Check size={14} />{vi ? 'Lưu độ quan trọng' : 'Save importance'}</button>
        <button className="memory-command text-destructive" disabled={busy} onClick={() => setConfirm(true)}><Trash2 size={14} />{vi ? 'Xóa sự kiện' : 'Delete fact'}</button>
      </>}
    </PopoverContent>
  </Popover>;
}

function PendingCard({ candidate, content, busy, review }: { candidate: PendingMemoryFact; content: string; busy: boolean; review: (approve: boolean, score: number) => Promise<boolean> }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [score, setScore] = useState(candidate.importanceScore);
  const [rejecting, setRejecting] = useState(false);
  return <article className="memory-fact" data-memory-candidate={candidate.id}><p>{content}</p>
    <Importance value={score} onChange={setScore} disabled={busy} />
    <div className="memory-review-actions">
      {rejecting ? <><button className="memory-command text-destructive" disabled={busy} onClick={() => void review(false, score)}><Trash2 size={13} />{vi ? 'Xác nhận bỏ qua' : 'Confirm rejection'}</button><button className="workspace-icon-button" disabled={busy} onClick={() => setRejecting(false)} aria-label={vi ? 'Hủy bỏ qua' : 'Cancel rejection'} title={vi ? 'Hủy bỏ qua' : 'Cancel rejection'}><X size={13} /></button></> : <>
        <button className="memory-command" disabled={busy} onClick={() => void review(true, score)}><Check size={13} />{vi ? 'Duyệt' : 'Approve'}</button>
        <button className="memory-command" disabled={busy} onClick={() => setRejecting(true)}><X size={13} />{vi ? 'Bỏ qua' : 'Reject'}</button>
      </>}
    </div>
  </article>;
}
