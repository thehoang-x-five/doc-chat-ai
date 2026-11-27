import { useState } from 'react';
import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { ArrowLeft, FileSpreadsheet, FileText, FolderOpen, Image as ImageIcon, Loader2, MessageSquare, Presentation, RefreshCw, X } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { sessionGeneration } from '@/lib/sessionScope';
import { generatedFileFormats, type GeneratedFile } from '@/lib/generatedFiles';
import { AgentFileDownload } from '@/components/agents/AgentFileDownload';
import { ImageLightbox } from '@/components/common/ImageLightbox';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import '@/routes/agents.css';
import { MessageContent } from './MessageContent';

export function GeneratedFilesPanel({ workspaceId, pageKey, conversationId, agentId, embedded = false, vi, onClose, onConversation }: {
  workspaceId: string; pageKey?: string; conversationId?: string; agentId?: string; embedded?: boolean; vi: boolean; onClose?: () => void;
  onConversation?: (id: string) => void;
}) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [type, setType] = useState('all');
  const [preview, setPreview] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<GeneratedFile | null>(null);
  const key = [user?.id, sessionGeneration(), workspaceId, pageKey, conversationId, agentId];
  const files = useInfiniteQuery({
    queryKey: ['generated-files', ...key, type], initialPageParam: 0,
    enabled: Boolean(user && type !== 'image'),
    queryFn: ({ pageParam }) => {
      const query = new URLSearchParams({ workspace_id: workspaceId, limit: '30', offset: String(pageParam) });
      if (type !== 'all') query.set('format', type);
      if (pageKey) query.set('page_key', pageKey);
      if (conversationId) query.set('conversation_id', conversationId);
      if (agentId) query.set('agent_id', agentId);
      return apiClient.request<{ items: GeneratedFile[]; next_offset: number | null }>(`/api/v1/study/files?${query}`, {}, true);
    },
    getNextPageParam: page => page.next_offset ?? undefined,
  });
  const images = useQuery({ queryKey: ['generated-file-images', ...key],
    enabled: Boolean(user && !pageKey && ['all', 'image'].includes(type)),
    queryFn: () => apiClient.getWorkspaceImages(workspaceId, conversationId, agentId) });
  const content = useQuery({ queryKey: ['generated-file-content', ...key, selectedFile?.id], enabled: Boolean(user && selectedFile),
    staleTime: 0, gcTime: 0, retry: false, queryFn: () => apiClient.getStudyArtifact(selectedFile!.id) });
  const origin = (file: GeneratedFile) => `${file.source_kind === 'internal_research' ? (vi ? 'Nghiên cứu nội bộ' : 'Internal research') : file.source_kind === 'notebook' || file.page_key ? (vi ? 'Sổ tay' : 'Notebook') : (vi ? 'Hội thoại' : 'Conversation')} · ${file.source_title || file.page_key || (vi ? 'Chưa có tên' : 'Untitled')}`;
  const openConversation = (id: string, messageId?: string) => {
    if (messageId) localStorage.setItem('scrollToMessageId', messageId);
    onConversation?.(id); onClose?.();
    navigate(`/chat?${new URLSearchParams({ workspace_id: workspaceId, conversation_id: id })}`);
    if (messageId) document.getElementById(`message-${messageId}`)?.scrollIntoView({ block: 'center' });
  };
  const entries = [
    ...(type === 'image' ? [] : (files.data?.pages.flatMap(page => page.items) || []).map(file => ({ kind: 'file' as const, file, at: file.created_at }))),
    ...(!pageKey && ['all', 'image'].includes(type) ? (images.data || []).map((image, index) => ({ kind: 'image' as const, image, index, at: image.created_at })) : []),
  ].sort((a, b) => b.at.localeCompare(a.at));
  const loading = type === 'image' ? images.isLoading : files.isLoading;
  const error = type === 'image' ? images.error : files.error || (type === 'all' ? images.error : null);
  if (selectedFile) return <section className="chat-details-surface generated-files-panel" data-file-preview={selectedFile.id}>
    <header className="reader-toolbar chat-panel-header generated-files-header"><button type="button" className="workspace-icon-button" onClick={() => setSelectedFile(null)} aria-label={vi ? 'Về danh sách tệp' : 'Back to files'} title={vi ? 'Về danh sách tệp' : 'Back to files'}><ArrowLeft size={15} /></button><h3 title={selectedFile.filename}>{selectedFile.filename}</h3><AgentFileDownload id={selectedFile.id} filename={selectedFile.filename} iconOnly /></header>
    <div className="min-h-0 flex-1 overflow-y-auto p-3"><p data-file-origin className="mb-3 break-words text-xs text-muted-foreground">{origin(selectedFile)}</p>
      {selectedFile.conversation_id && <button type="button" data-file-source={selectedFile.id} className="mb-4 inline-flex items-center gap-2 text-xs text-primary" onClick={() => openConversation(selectedFile.conversation_id!, selectedFile.source_id)}><MessageSquare size={14} />{vi ? 'Mở hội thoại gốc' : 'Open source conversation'}</button>}
      {content.isFetching ? <Loader2 size={17} className="animate-spin" role="status" /> : content.isError ? <p role="alert" className="break-words text-xs text-destructive">{content.error.message}</p> : content.data && <div data-file-preview-content className="min-w-0 overflow-x-auto text-sm"><MessageContent content={content.data.contentMarkdown} /></div>}
    </div>
  </section>;
  return <section key={agentId || conversationId || pageKey || workspaceId} className="chat-details-surface generated-files-panel" data-chat-panel={embedded ? undefined : 'files'} data-group-file-library={embedded && !agentId || undefined} data-agent-file-library={agentId}>
    <header className="reader-toolbar chat-panel-header generated-files-header">
      {!embedded && <><FolderOpen size={16} className="shrink-0" /><h3>{vi ? 'Tệp' : 'Files'}</h3></>}
      {embedded && <span className="min-w-0 flex-1 truncate text-xs text-muted-foreground">{agentId ? (vi ? 'Tệp của Agent' : 'Agent files') : (vi ? 'Tệp của nhóm' : 'Group files')}</span>}
      <Select value={type} onValueChange={value => { setPreview(null); setType(value); }}>
        <SelectTrigger data-file-type aria-label={vi ? 'Loại tệp' : 'File type'} className="h-7 w-28 shrink-0 text-xs"><SelectValue /></SelectTrigger>
        <SelectContent>{['all', ...(!pageKey ? ['image'] : []), ...generatedFileFormats].map(value => <SelectItem key={value} value={value} data-file-type-option={value} className="text-xs">{value === 'all' ? (vi ? 'Tất cả' : 'All files') : value === 'image' ? (vi ? 'Hình ảnh' : 'Images') : value.toUpperCase()}</SelectItem>)}</SelectContent>
      </Select>
      <button type="button" className="workspace-icon-button" data-files-refresh disabled={loading} aria-label={vi ? 'Tải lại tệp' : 'Refresh files'} title={vi ? 'Tải lại tệp' : 'Refresh files'} onClick={() => { if (type !== 'image') void files.refetch(); if (!pageKey && ['all', 'image'].includes(type)) void images.refetch(); }}><RefreshCw size={14} /></button>
      {onClose && !embedded && <button type="button" className="workspace-icon-button" onClick={onClose} aria-label={vi ? 'Đóng' : 'Close'} title={vi ? 'Đóng' : 'Close'}><X size={16} /></button>}
    </header>
    <div className="min-h-0 flex-1 overflow-y-auto p-3" aria-busy={loading}>
      {loading && <div role="status" className="flex justify-center py-8"><Loader2 size={18} className="animate-spin text-muted-foreground" aria-label={vi ? 'Đang tải tệp' : 'Loading files'} /></div>}
      {error && <p role="alert" className="mb-3 break-words text-xs text-destructive">{error.message}</p>}
      {!loading && !error && !entries.length && <div className="flex flex-col items-center gap-2 py-12 text-xs text-muted-foreground"><FolderOpen size={25} strokeWidth={1.4} />{vi ? 'Chưa có tệp' : 'No files yet'}</div>}
      <div className="divide-y divide-border">{!error && entries.map(entry => entry.kind === 'file' ? <article key={entry.file.id} data-managed-file={entry.file.id} className="flex min-w-0 items-start gap-2.5 py-3">
        <span className="mt-2 shrink-0 text-muted-foreground">{['xlsx', 'csv'].includes(entry.file.format) ? <FileSpreadsheet size={18} /> : entry.file.format === 'pptx' ? <Presentation size={18} /> : <FileText size={18} />}</span>
        <div className="min-w-0 flex-1"><button type="button" data-file-open={entry.file.id} className="max-w-full truncate text-left text-xs hover:underline" title={entry.file.filename} onClick={() => setSelectedFile(entry.file)}>{entry.file.filename}</button><p className="mt-1.5 text-[11px] text-muted-foreground">{entry.file.format.toUpperCase()} · {new Date(entry.at).toLocaleString(vi ? 'vi-VN' : 'en-US')}{entry.file.draft ? ` · ${vi ? 'Bản nháp' : 'Draft'}` : ''}</p><p data-file-origin className="mt-1 break-words text-[11px] text-muted-foreground [overflow-wrap:anywhere]">{origin(entry.file)}</p></div>
        <div className="flex shrink-0 flex-col gap-1"><AgentFileDownload id={entry.file.id} filename={entry.file.filename} iconOnly />{entry.file.conversation_id && <button type="button" data-file-source={entry.file.id} className="workspace-icon-button" aria-label={vi ? 'Mở hội thoại gốc' : 'Open source conversation'} title={vi ? 'Mở hội thoại gốc' : 'Open source conversation'} onClick={() => openConversation(entry.file.conversation_id!, entry.file.source_id)}><MessageSquare size={14} /></button>}</div>
      </article> : <article key={`image:${entry.image.message_id}:${entry.index}`} className="py-3" data-managed-image>
        <button type="button" className="block w-full overflow-hidden rounded-md bg-muted/30" onClick={() => setPreview(entry.image.url)} aria-label={vi ? 'Xem ảnh' : 'View image'}><img src={entry.image.url} alt={entry.image.conversation_title || (vi ? 'Ảnh hội thoại' : 'Conversation image')} className="h-36 w-full object-contain" loading="lazy" /></button>
        <div className="mt-2 flex min-w-0 items-center gap-2 text-xs text-muted-foreground"><ImageIcon size={13} className="shrink-0" /><span className="min-w-0 flex-1 truncate">{entry.image.conversation_title}</span><button type="button" className="workspace-icon-button shrink-0" title={vi ? 'Mở hội thoại' : 'Open conversation'} aria-label={vi ? 'Mở hội thoại' : 'Open conversation'} onClick={() => openConversation(entry.image.conversation_id, entry.image.message_id)}><MessageSquare size={14} /></button></div>
      </article>)}</div>
      {!error && type !== 'image' && files.hasNextPage && <button type="button" data-files-more disabled={files.isFetchingNextPage} className="my-3 flex w-full items-center justify-center gap-2 text-xs text-muted-foreground" onClick={() => void files.fetchNextPage()}>{files.isFetchingNextPage && <Loader2 size={13} className="animate-spin" />}{vi ? 'Xem thêm' : 'Load more'}</button>}
    </div>
    <ImageLightbox isOpen={Boolean(preview)} imageUrl={preview || ''} onClose={() => setPreview(null)} />
  </section>;
}
