// Adapted from DeepTutor RecordList/OrganizedSessionList (Apache-2.0).
// All records and mutations use TheDocAI's scoped APIs, not an upstream store.
import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Archive, ArchiveRestore, ArrowDownUp, Check, ListChecks, Loader2, MessageSquare, MoreHorizontal, NotebookPen, Pin, Search, Trash2, X } from 'lucide-react';
import { useConversations } from '@/lib/hooks/useConversations';
import { useConversationActions } from '@/lib/hooks/useConversationActions';
import type { Conversation } from '@/lib/api';
import { useChatStore } from '@/stores/chatStore';
import { useBubbleStore } from '@/stores/bubbleStore';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { useI18n } from '@/lib/i18n';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger, DropdownMenuRadioGroup, DropdownMenuRadioItem } from '@/components/ui/dropdown-menu';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import styles from './workspace.module.css';

export function ConversationTimeline({ onSelect, focusSearch = 0 }: { onSelect?: () => void; focusSearch?: number }) {
  const { t, language } = useI18n();
  const vi = language === 'vi';
  const { workspaceId, activeConversationId } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const archived = params.get('archive') === '1';
  const { conversations, isLoading, error, refetch, hasMore, loadMore, isLoadingMore } = useConversations(workspaceId, archived);
  const actions = useConversationActions(workspaceId);
  const sending = useChatStore(state => state.sendingMap);
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [sort, setSort] = useState<'updatedAt' | 'createdAt'>('updatedAt');
  const [selecting, setSelecting] = useState(false);
  const [selected, setSelected] = useState<string[]>([]);
  const [dialog, setDialog] = useState<{ workspaceId: string; kind: 'note' | 'delete'; rows: Conversation[] } | null>(null);
  const [note, setNote] = useState('');
  useEffect(() => { if (focusSearch) setSearching(true); }, [focusSearch]);
  useEffect(() => { setQuery(''); setSelected([]); setSelecting(false); setDialog(null); }, [workspaceId, archived]);
  const rows = useMemo(() => {
    const needle = query.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    return [...conversations].filter(row => Boolean(row.isArchived) === archived && row.title.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().includes(needle))
      .sort((a, b) => Number(Boolean(sending[b.id])) - Number(Boolean(sending[a.id])) || Date.parse(b[sort]) - Date.parse(a[sort]));
  }, [conversations, query, sending, sort, archived]);
  const today = new Date().setHours(0, 0, 0, 0);
  const groups = [
    { label: vi ? 'Đã ghim' : 'Pinned', rows: rows.filter(row => row.isPinned) },
    { label: vi ? 'Hôm nay' : 'Today', rows: rows.filter(row => !row.isPinned && Date.parse(row[sort]) >= today) },
    { label: vi ? 'Trong tuần' : 'Within a week', rows: rows.filter(row => !row.isPinned && Date.parse(row[sort]) < today && Date.parse(row[sort]) >= today - 6 * 86400000) },
    { label: vi ? 'Trước đó' : 'Earlier', rows: rows.filter(row => !row.isPinned && (!Number.isFinite(Date.parse(row[sort])) || Date.parse(row[sort]) < today - 6 * 86400000)) },
  ];
  const relative = (time: string) => {
    const seconds = Math.max(0, (Date.now() - Date.parse(time)) / 1000);
    if (!Number.isFinite(seconds)) return '';
    const unit = seconds < 3600 ? 'minute' : seconds < 86400 ? 'hour' : 'day';
    const amount = Math.max(1, Math.floor(seconds / (unit === 'minute' ? 60 : unit === 'hour' ? 3600 : 86400)));
    return new Intl.RelativeTimeFormat(vi ? 'vi' : 'en', { numeric: 'auto' }).format(-amount, unit);
  };
  const toggle = (id: string) => setSelected(current => current.includes(id) ? current.filter(value => value !== id) : [...current, id]);
  const openDelete = (items: Conversation[]) => { if (workspaceId) setDialog({ workspaceId, kind: 'delete', rows: items }); };
  const openNote = (row: Conversation) => { setNote(row.note || ''); if (workspaceId) setDialog({ workspaceId, kind: 'note', rows: [row] }); };
  const bubble = (row: Conversation) => {
    let model = 'auto';
    try { model = JSON.parse(sessionStorage.getItem(`chat-ui:${workspaceId}`) || '{}').selectedModel || 'auto'; } catch { /* Invalid local UI snapshot uses Auto. */ }
    useBubbleStore.getState().openBubble({ conversationId: row.id, workspaceId: row.workspaceId, title: row.title, model });
    onSelect?.();
  };
  const visibleSelected = rows.filter(row => selected.includes(row.id));
  return <section className={styles.timeline} data-conversation-timeline data-archived={archived}>
    <header><h2>{archived ? t.chat.viewArchive : vi ? 'Hội thoại' : 'Conversations'} <span>{conversations.filter(row => Boolean(row.isArchived) === archived).length}</span></h2>
      {selecting ? <>
        <button type="button" className="workspace-icon-button" title={t.common.selectAll} aria-label={t.common.selectAll} onClick={() => setSelected(visibleSelected.length === rows.length ? [] : rows.filter(row => !sending[row.id]).map(row => row.id))}><Check size={14} /></button>
        <button type="button" className="workspace-icon-button" data-conversation-bulk-delete title={t.common.deleteSelected} aria-label={t.common.deleteSelected} disabled={!visibleSelected.length || actions.busy} onClick={() => openDelete(visibleSelected)}><Trash2 size={14} /></button>
        <button type="button" className="workspace-icon-button" title={t.common.cancelSelection} aria-label={t.common.cancelSelection} onClick={() => { setSelected([]); setSelecting(false); }}><X size={14} /></button>
      </> : <>
        <button type="button" className="workspace-icon-button" data-conversation-select title={t.common.selectItems} aria-label={t.common.selectItems} onClick={() => setSelecting(true)}><ListChecks size={14} /></button>
        <button type="button" className="workspace-icon-button" data-conversation-archive-toggle aria-pressed={archived} title={archived ? (vi ? 'Hội thoại đang dùng' : 'Active conversations') : t.chat.viewArchive} aria-label={archived ? (vi ? 'Hội thoại đang dùng' : 'Active conversations') : t.chat.viewArchive} onClick={() => { const next = new URLSearchParams(params); if (archived) next.delete('archive'); else next.set('archive', '1'); setParams(next, { replace: true }); }}>{archived ? <ArchiveRestore size={14} /> : <Archive size={14} />}</button>
        <DropdownMenu><DropdownMenuTrigger asChild><button type="button" className="workspace-icon-button" data-conversation-sort aria-label={vi ? 'Sắp xếp hội thoại' : 'Sort conversations'} title={sort === 'updatedAt' ? (vi ? 'Hoạt động gần nhất' : 'Last active') : (vi ? 'Thời gian tạo' : 'Created time')}><ArrowDownUp size={14} /></button></DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-48" data-conversation-sort-menu><DropdownMenuRadioGroup value={sort} onValueChange={value => { if (value === 'updatedAt' || value === 'createdAt') setSort(value); }}>
            <DropdownMenuRadioItem value="updatedAt" data-sort-by="updatedAt">{vi ? 'Hoạt động gần nhất' : 'Last active'}</DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="createdAt" data-sort-by="createdAt">{vi ? 'Thời gian tạo' : 'Created time'}</DropdownMenuRadioItem>
          </DropdownMenuRadioGroup></DropdownMenuContent>
        </DropdownMenu>
        <button type="button" className="workspace-icon-button" data-conversation-search-toggle onClick={() => setSearching(value => !value)} aria-expanded={searching} aria-label={vi ? 'Tìm hội thoại' : 'Find conversations'} title={vi ? 'Tìm hội thoại' : 'Find conversations'}><Search size={14} /></button>
      </>}
    </header>
    {searching && <label className={styles.timelineSearch}><Search size={14} /><input key={focusSearch} autoFocus type="search" data-conversation-search value={query} onChange={event => setQuery(event.target.value)} placeholder={vi ? 'Tìm hội thoại...' : 'Find conversations...'} aria-label={vi ? 'Tìm hội thoại' : 'Find conversations'} onKeyDown={event => { if (event.key === 'Escape') { setQuery(''); setSearching(false); } }} /><button type="button" onClick={() => setQuery('')} title={vi ? 'Xóa tìm kiếm' : 'Clear search'} aria-label={vi ? 'Xóa tìm kiếm' : 'Clear search'}><X size={13} /></button></label>}
    {actions.error && <p role="alert" className="px-3 py-2 text-xs text-destructive">{actions.error}</p>}
    {isLoading && <div className={styles.timelineState} role="status"><Loader2 size={16} className="animate-spin" /></div>}
    {error && <button type="button" className={styles.timelineState} onClick={() => void refetch()}>{vi ? 'Không tải được. Thử lại' : 'Could not load. Retry'}</button>}
    {!isLoading && !error && rows.length === 0 && <p className={styles.timelineState}>{vi ? 'Chưa có hội thoại' : 'No conversations'}</p>}
    {groups.filter(group => group.rows.length).map(group => <div key={group.label} className={styles.dayGroup}>
      <h3>{group.label}</h3>
      {group.rows.map(row => <div key={row.id} className={styles.conversationRow} data-conversation-row={row.id} data-active={activeConversationId === row.id}>
        {selecting && <input type="checkbox" className="ml-2 h-3.5 w-3.5 shrink-0" aria-label={`${t.common.selectItems}: ${row.title}`} disabled={Boolean(sending[row.id]) || actions.busy} checked={selected.includes(row.id)} onChange={() => toggle(row.id)} />}
        <Link to={`/chat?workspace_id=${encodeURIComponent(workspaceId || '')}&conversation_id=${encodeURIComponent(row.id)}${archived ? '&archive=1' : ''}`} onClick={event => { if (selecting) { event.preventDefault(); if (!sending[row.id] && !actions.busy) toggle(row.id); } else onSelect?.(); }} data-conversation-id={row.id} aria-current={activeConversationId === row.id ? 'page' : undefined} className={styles.conversation} title={`${row.title}\n${row.messageCount} ${t.analytics.messages}${row.note ? `\n${row.note}` : ''}`}>
          {row.isPinned ? <Pin size={12} className="shrink-0 text-muted-foreground" /> : <i data-running={Boolean(sending[row.id])} />}
          <span>{row.title || (vi ? 'Hội thoại mới' : 'New chat')}{row.note && <small className={styles.conversationNote}>{row.note}</small>}</span><time dateTime={row[sort]} title={row[sort]}>{relative(row[sort])}</time>
        </Link>
        {!selecting && <DropdownMenu><DropdownMenuTrigger asChild><button type="button" className={styles.conversationMenu} data-conversation-menu={row.id} title={vi ? 'Thao tác hội thoại' : 'Conversation actions'} aria-label={`${vi ? 'Thao tác hội thoại' : 'Conversation actions'}: ${row.title}`} disabled={actions.busy || Boolean(sending[row.id])}><MoreHorizontal size={15} /></button></DropdownMenuTrigger>
          <DropdownMenuContent align="start" side="right" className="w-52" data-conversation-actions>
            <DropdownMenuItem onSelect={() => void actions.pin(row)}><Pin className="mr-2 h-4 w-4" />{row.isPinned ? t.chat.unpin : t.chat.pin}</DropdownMenuItem>
            <DropdownMenuItem onSelect={() => openNote(row)}><NotebookPen className="mr-2 h-4 w-4" />{t.chat.addNote}</DropdownMenuItem>
            <DropdownMenuItem onSelect={() => void actions.archive(row)}><Archive className="mr-2 h-4 w-4" />{row.isArchived ? t.chat.unarchive : t.chat.archive}</DropdownMenuItem>
            <DropdownMenuItem onSelect={() => bubble(row)}><MessageSquare className="mr-2 h-4 w-4" />{t.chat.openInBubble}</DropdownMenuItem>
            <DropdownMenuSeparator /><DropdownMenuItem className="text-destructive focus:text-destructive" onSelect={() => openDelete([row])}><Trash2 className="mr-2 h-4 w-4" />{t.common.delete}</DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>}
      </div>)}
    </div>)}
    {hasMore && <button type="button" className={styles.timelineState} disabled={isLoadingMore} onClick={() => void loadMore().catch(() => void refetch())}>{isLoadingMore ? '...' : vi ? 'Xem thêm' : 'Show more'}</button>}
    <Dialog open={Boolean(dialog && dialog.workspaceId === workspaceId)} onOpenChange={open => { if (!open && !actions.busy) setDialog(null); }}><DialogContent className="max-w-sm" onEscapeKeyDown={event => { if (actions.busy) event.preventDefault(); }} onPointerDownOutside={event => { if (actions.busy) event.preventDefault(); }}>
      <DialogTitle>{dialog?.kind === 'note' ? t.chat.addNote : t.common.delete}</DialogTitle>
      <DialogDescription>{dialog?.kind === 'note' ? dialog.rows[0].title : t.chat.confirmDelete}</DialogDescription>
      {dialog?.kind === 'note' && <textarea aria-label={t.chat.addNote} className="min-h-24 w-full rounded border border-input bg-background p-2 text-sm" value={note} disabled={actions.busy} onChange={event => setNote(event.target.value)} />}
      {actions.error && <p role="alert" className="text-xs text-destructive">{actions.error}</p>}
      <div className="flex justify-end gap-2"><button type="button" disabled={actions.busy} className="rounded px-3 py-2 text-sm hover:bg-muted" onClick={() => setDialog(null)}>{t.common.cancel}</button><button type="button" disabled={actions.busy || !dialog} data-confirm-conversation-action className="rounded bg-primary px-3 py-2 text-sm text-primary-foreground disabled:opacity-50" onClick={async () => {
        if (!dialog) return;
        const done = dialog.kind === 'note' ? await actions.note(dialog.rows[0], note) : await actions.remove(dialog.rows.map(row => row.id));
        if (done) { setDialog(null); setSelected([]); setSelecting(false); }
      }}>{actions.busy ? <Loader2 size={16} className="animate-spin" /> : dialog?.kind === 'note' ? t.common.save : `${t.common.delete} (${dialog?.rows.length || 0})`}</button></div>
    </DialogContent></Dialog>
  </section>;
}
