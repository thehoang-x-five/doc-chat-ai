import { useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { MapPin, LocateFixed } from 'lucide-react';
import { apiClient } from '@/lib/api';
import { notebookAssistantPageHash } from '@/lib/notebookAssistant';
import { useAuth } from '@/lib/auth';
import { sessionGeneration } from '@/lib/sessionScope';

type Anchor = { thread_id: string; block_id: string; text?: string; state: string };
export function NoteThreadAnchor({ workspaceId, pageKey, threadId, markdown, savedMarkdown, selection, vi, current }:
  { workspaceId: string; pageKey: string; threadId?: string; markdown: string; savedMarkdown?: string;
    selection: string; vi: boolean; current: () => boolean }) {
  const [error, setError] = useState('');
  const { user } = useAuth();
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const query = useQuery({ queryKey: ['notebook-anchors', user?.id, sessionGeneration(), workspaceId, pageKey], retry: false,
    queryFn: () => apiClient.request<{ revision: number; page_hash: string; items: Anchor[] }>(
      `/api/v1/study/notebook-assistant/${pageKey}/anchors?workspace_id=${workspaceId}`, { cache: 'no-store' }, true),
    enabled: pageKey.startsWith('note-') });
  const anchor = query.data?.items.find(row => row.thread_id === threadId);
  const bind = async () => {
    if (lock.current || !current() || !threadId || !selection || markdown !== savedMarkdown || !query.data) return;
    const start = markdown.indexOf(selection);
    if (start < 0 || markdown.indexOf(selection, start + 1) >= 0) { setError(vi ? 'Chọn một đoạn duy nhất trong trang.' : 'Select one unique passage.'); return; }
    lock.current = true; setBusy(true); setError('');
    try {
      await apiClient.request(`/api/v1/study/notebook-assistant/${pageKey}/anchors`, { method: 'PUT', body: JSON.stringify({
        workspace_id: workspaceId, thread_id: threadId, expected_revision: query.data.revision,
        page_hash: await notebookAssistantPageHash(markdown), block_id: anchor?.block_id || crypto.randomUUID(),
        start: Array.from(markdown.slice(0, start)).length, end: Array.from(markdown.slice(0, start) + selection).length, text: selection,
      }) }, true);
      if (current()) await query.refetch();
    } catch (failure) { if (current()) setError(failure instanceof Error ? failure.message : String(failure)); }
    finally { lock.current = false; if (current()) setBusy(false); }
  };
  if (!pageKey.startsWith('note-')) return null;
  return <div className="flex min-w-0 flex-wrap items-center gap-1 px-3 py-1 text-xs" data-note-thread-anchor>
    <button className="workspace-icon-button" type="button" disabled={busy || !threadId || !selection || markdown !== savedMarkdown || !query.data}
      aria-label={vi ? 'Gắn hội thoại vào đoạn chọn' : 'Anchor conversation to selection'} title={vi ? 'Gắn hội thoại vào đoạn chọn' : 'Anchor conversation to selection'} onClick={() => void bind()}><MapPin size={14} /></button>
    {anchor && <button className="workspace-icon-button" type="button" disabled={anchor.state !== 'current' || markdown !== savedMarkdown}
      aria-label={vi ? 'Mở đoạn đã gắn' : 'Open anchored passage'} title={vi ? 'Mở đoạn đã gắn' : 'Open anchored passage'}
      onClick={() => window.dispatchEvent(new CustomEvent('notebook-open-anchor', { detail: { pageKey, text: anchor.text } }))}><LocateFixed size={14} /></button>}
    {anchor && anchor.state !== 'current' && <span className="text-muted-foreground">{vi ? 'Đoạn đã thay đổi hoặc bị xóa' : 'Passage changed or deleted'}</span>}
    {error && <span role="alert" className="break-words text-destructive">{error}</span>}
  </div>;
}
