// Navigation pattern inspired by DeepTutor's Apache-2.0 CommandPalette.
// Data and routing stay on TheDocAI's existing workspace-scoped contracts.
import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BookOpen, FileText, Folder, MessageSquare, NotebookPen, Settings, ShieldCheck, SlidersHorizontal, SquarePen } from 'lucide-react';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { useConversations } from '@/lib/hooks/useConversations';
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from '@/components/ui/command';
import { Dialog, DialogContent, DialogTitle } from '@/components/ui/dialog';
import { useWorkspace } from './WorkspaceContext';
import styles from '@/components/deeptutor/workspace.module.css';

const normalize = (value: string) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLocaleLowerCase();

export function JumpToDialog({ onClose, returnFocus }: { onClose: () => void; returnFocus: HTMLElement | null }) {
  const { user } = useAuth();
  const { language } = useI18n();
  const vi = language === 'vi';
  const { workspaceId, documents, documentsLoading, documentsError, refreshDocuments, openDocument } = useWorkspace();
  const { conversations, isLoading, error, refetch, hasMore, loadMore, isLoadingMore } = useConversations(workspaceId);
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [pageError, setPageError] = useState(false);
  const needle = normalize(query.trim());
  const matches = (value: string) => normalize(value).includes(needle);
  const places = [
    { id: 'new', label: vi ? 'Hội thoại mới' : 'New conversation', icon: SquarePen, path: '/chat', disabled: !workspaceId },
    { id: 'chat', label: vi ? 'Hội thoại' : 'Chat', icon: MessageSquare, path: '/chat' },
    { id: 'study', label: vi ? 'Tác vụ và kết quả' : 'Studio and results', icon: BookOpen, path: '/chat', state: { studyLaunchRequested: workspaceId }, disabled: !workspaceId },
    { id: 'knowledge', label: vi ? 'Học liệu' : 'Resources', icon: Folder, path: '/chat?materials=1' },
    { id: 'notebook', label: vi ? 'Sổ tay' : 'Notebook', icon: NotebookPen, path: '/notebook' },
    { id: 'learning', label: vi ? 'Học tập' : 'Learning', icon: BookOpen, path: '/learning' },
    { id: 'ai-config', label: vi ? 'Mô hình và kết nối' : 'Models and connections', icon: SlidersHorizontal, path: '/ai-config' },
    { id: 'settings', label: vi ? 'Cài đặt' : 'Settings', icon: Settings, path: '/settings' },
    ...(user?.role === 'admin' ? [{ id: 'users', label: vi ? 'Quản trị' : 'Administration', icon: ShieldCheck, path: '/users' }] : []),
  ].filter(item => matches(item.label));
  const rows = useMemo(() => conversations.filter(row => row.workspaceId === workspaceId && !row.isArchived)
    .sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt)), [conversations, workspaceId]);
  const matchingRows = rows.filter(row => matches(`${row.title} ${row.note || ''}`));
  const sources = documents.filter(row => row.workspaceId === workspaceId && matches(row.name));
  const run = (action: () => void) => { onClose(); action(); };
  const more = async () => {
    setPageError(false);
    try { await loadMore(); } catch { setPageError(true); }
  };
  return <Dialog open onOpenChange={open => { if (!open) onClose(); }}>
    <DialogContent data-jump-to className={styles.jumpDialog} aria-describedby={undefined} onCloseAutoFocus={event => {
      event.preventDefault();
      if (returnFocus?.isConnected) returnFocus.focus();
      else document.querySelector<HTMLButtonElement>('.workspace-mobile-menu, [data-sidebar-search]')?.focus();
    }}>
      <DialogTitle className="sr-only">{vi ? 'Chuyển nhanh' : 'Jump to'}</DialogTitle>
      <Command shouldFilter={false} label={vi ? 'Chuyển nhanh' : 'Jump to'}>
        <CommandInput value={query} onValueChange={setQuery} placeholder={vi ? 'Tìm trang, hội thoại, học liệu…' : 'Search pages, conversations, resources…'} aria-label={vi ? 'Chuyển nhanh' : 'Jump to'} />
        <CommandList className={styles.jumpList}>
          <CommandEmpty>{vi ? 'Không có kết quả.' : 'No results.'}</CommandEmpty>
          {places.length > 0 && <CommandGroup heading={vi ? 'Chuyển đến' : 'Jump to'}>{places.map(item => <CommandItem key={item.id} value={`page:${item.id}`} disabled={item.disabled} onSelect={() => run(() => navigate(item.id === 'new' ? `/chat?workspace_id=${encodeURIComponent(workspaceId!)}&draft=${crypto.randomUUID()}` : item.path, { state: item.state }))}>
            <item.icon size={16} strokeWidth={1.6} /><span>{item.label}</span>
          </CommandItem>)}</CommandGroup>}
          {matchingRows.length > 0 && <CommandGroup heading={vi ? 'Hội thoại' : 'Conversations'}>{(needle ? matchingRows : matchingRows.slice(0, 5)).map(row => <CommandItem key={row.id} value={`conversation:${row.id}`} data-jump-conversation={row.id}
            onSelect={() => run(() => navigate(`/chat?workspace_id=${encodeURIComponent(workspaceId!)}&conversation_id=${encodeURIComponent(row.id)}`))}>
            <MessageSquare size={16} strokeWidth={1.6} /><span title={row.title}>{row.title}</span>
          </CommandItem>)}</CommandGroup>}
          {sources.length > 0 && <CommandGroup heading={vi ? 'Học liệu' : 'Resources'}>{(needle ? sources : sources.slice(0, 5)).map(row => <CommandItem key={row.id} value={`document:${row.id}`} data-jump-document={row.id} onSelect={() => run(() => openDocument(row))}>
            <FileText size={16} strokeWidth={1.6} /><span title={row.name}>{row.name}</span>
          </CommandItem>)}</CommandGroup>}
          {(isLoading || documentsLoading) && <p role="status" className={styles.jumpStatus}>{vi ? 'Đang tải…' : 'Loading…'}</p>}
          {Boolean(error) && <button className={styles.jumpStatus} type="button" onClick={() => { void refetch(); }}>{vi ? 'Không tải được hội thoại. Thử lại' : 'Could not load conversations. Retry'}</button>}
          {documentsError && <button className={styles.jumpStatus} type="button" onClick={refreshDocuments}>{vi ? 'Không tải được học liệu. Thử lại' : 'Could not load resources. Retry'}</button>}
          {hasMore && <button className={styles.jumpStatus} type="button" disabled={isLoadingMore} onClick={() => { void more(); }}>{isLoadingMore ? (vi ? 'Đang tải…' : 'Loading…') : (vi ? 'Tải thêm hội thoại' : 'Load more conversations')}</button>}
          {pageError && <p role="alert" className={styles.jumpStatus}>{vi ? 'Không tải thêm được hội thoại. Vui lòng thử lại.' : 'Could not load more conversations. Please retry.'}</p>}
        </CommandList>
      </Command>
    </DialogContent>
  </Dialog>;
}
