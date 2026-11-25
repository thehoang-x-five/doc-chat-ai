import { useEffect, useRef, useState } from 'react';
import { useInfiniteQuery } from '@tanstack/react-query';
import { Check, ChevronDown, FilePenLine, Loader2, Plus, RotateCcw, X } from 'lucide-react';
import { apiClient, type NotebookAssistantMessage } from '@/lib/api';
import { notebookAssistantPageHash } from '@/lib/notebookAssistant';
import { exactNoteAnchor, previewNoteProposal, type NoteEditOperation, type NoteProposal } from '@/lib/notebookEdits';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

export function NoteEditProposals({ workspaceId, pageKey, threadId, scope, markdown, savedMarkdown, selection,
  message, disabled, vi, current, onDismiss, onApplying, onApplied }: {
  workspaceId: string; pageKey: string; threadId?: string; scope: string;
  markdown: string; savedMarkdown?: string; selection: string; message: NotebookAssistantMessage | null;
  disabled: boolean; vi: boolean; current: () => boolean; onDismiss: () => void;
  onApplying: (busy: boolean) => void; onApplied?: (before: string, after: string) => void;
}) {
  const [operation, setOperation] = useState<NoteEditOperation>('replace');
  const [error, setError] = useState('');
  const [working, setWorking] = useState(false);
  const owner = useRef<AbortController | null>(null);
  const latestMarkdown = useRef(markdown); latestMarkdown.current = markdown;
  const workingCallback = useRef(onApplying); workingCallback.current = onApplying;
  const saved = savedMarkdown !== undefined && savedMarkdown === markdown && pageKey.startsWith('note-');
  const query = useInfiniteQuery({
    queryKey: ['notebook-proposals', scope, threadId || 'default'], initialPageParam: 0,
    queryFn: ({ pageParam, signal }) => apiClient.listNotebookProposals(pageKey, workspaceId, threadId, pageParam, signal),
    getNextPageParam: last => last.next_offset ?? undefined,
    enabled: pageKey.startsWith('note-'), retry: false,
  });
  useEffect(() => () => { owner.current?.abort(); if (owner.current) workingCallback.current(false); }, []);
  const rows = query.isError ? [] : [...new Map((query.data?.pages.flatMap(page => page.items) || []).map(row => [row.id, row])).values()];
  const labels: Record<NoteEditOperation, string> = {
    insert: vi ? 'Chèn cuối trang' : 'Append to page', replace: vi ? 'Thay đoạn đã chọn' : 'Replace passage',
    delete: vi ? 'Xóa đoạn đã chọn' : 'Delete passage', comment: vi ? 'Nhận xét đoạn đã chọn' : 'Comment on passage',
  };
  const explain = (failure: unknown) => {
    const code = failure instanceof Error ? failure.message : String(failure);
    if (code === 'NOTE_SELECTION_MISSING') return vi ? 'Chọn đúng một đoạn trong trang trước.' : 'Select an exact passage from the page first.';
    if (code === 'NOTE_SELECTION_AMBIGUOUS') return vi ? 'Đoạn này xuất hiện nhiều lần. Chọn đoạn dài hơn để xác định đúng vị trí.' : 'This passage occurs more than once. Select a longer unique passage.';
    return code;
  };
  const mutate = async (action: (signal: AbortSignal, snapshot: string) => Promise<void>) => {
    if (disabled || owner.current || !current()) return;
    const controller = new AbortController(); owner.current = controller;
    const snapshot = latestMarkdown.current;
    setWorking(true); setError(''); workingCallback.current(true);
    try { await action(controller.signal, snapshot); }
    catch (failure) { if (current() && !controller.signal.aborted) setError(explain(failure)); }
    finally {
      if (owner.current === controller) {
        owner.current = null; workingCallback.current(false);
        if (current()) { setWorking(false); void query.refetch(); }
      }
    }
  };
  const suggest = () => {
    if (!message || !saved || !onApplied) return;
    void mutate(async (signal, snapshot) => {
      const anchor = exactNoteAnchor(snapshot, selection, operation);
      const hash = await notebookAssistantPageHash(snapshot);
      if (!current() || signal.aborted || latestMarkdown.current !== snapshot) return;
      await apiClient.suggestNotebookEdit(pageKey, { workspace_id: workspaceId, thread_id: threadId,
        message_id: message.id, operation, page_hash: hash, ...anchor, idempotency_key: crypto.randomUUID() }, signal);
      if (current() && !signal.aborted) onDismiss();
    });
  };
  const resolve = (proposal: NoteProposal, decision: 'accept' | 'reject') => {
    if (decision === 'accept' && (!saved || !onApplied)) return;
    void mutate(async (signal, snapshot) => {
      const hash = await notebookAssistantPageHash(snapshot);
      let preview: string | undefined;
      if (decision === 'accept') {
        if (hash !== proposal.base_hash) throw new Error(vi ? 'Trang đã thay đổi. Đề xuất chưa được áp dụng.' : 'The page changed. No edit was applied.');
        preview = previewNoteProposal(snapshot, proposal);
      }
      if (!current() || signal.aborted || latestMarkdown.current !== snapshot) return;
      const result = await apiClient.resolveNotebookEdit(pageKey, proposal.id, {
        workspace_id: workspaceId, decision, expected_page_hash: hash,
      }, signal);
      if (!current() || signal.aborted) return;
      if (decision === 'accept') {
        if (result.proposal.status !== 'accepted' || result.page_content !== preview
          || result.page_hash !== await notebookAssistantPageHash(result.page_content)) throw new Error('NOTE_EDIT_RECEIPT_MISMATCH');
        if (latestMarkdown.current !== snapshot) throw new Error(vi ? 'Máy chủ đã lưu, nhưng bản nháp vừa đổi. Giữ bản nháp và mở lại trang để đối chiếu.' : 'The server saved the edit, but the draft changed. Keep the draft and reopen the page to compare.');
        onApplied?.(snapshot, result.page_content);
      }
    });
  };
  if (!pageKey.startsWith('note-')) return null;
  return <section className="note-edit-proposals" data-note-proposals aria-busy={working}>
    {(message || rows.length > 0 || query.isError) && <h3><FilePenLine size={14} />{vi ? 'Đề xuất sửa' : 'Edit proposals'}{working && <Loader2 size={14} className="animate-spin" />}</h3>}
    {message && <div className="space-y-2" data-note-proposal-compose>
      <div className="flex min-w-0 items-center gap-1"><Select value={operation} onValueChange={value => setOperation(value as NoteEditOperation)} disabled={disabled || working}>
        <SelectTrigger className="h-8 min-w-0 flex-1 text-xs" aria-label={vi ? 'Thao tác đề xuất' : 'Proposed operation'}><SelectValue /></SelectTrigger>
        <SelectContent>{Object.entries(labels).map(([key, label]) => <SelectItem key={key} value={key}>{label}</SelectItem>)}</SelectContent>
      </Select><button type="button" className="workspace-icon-button" disabled={disabled || working} onClick={onDismiss} title={vi ? 'Đóng đề xuất' : 'Close proposal'} aria-label={vi ? 'Đóng đề xuất' : 'Close proposal'}><X size={14} /></button></div>
      {!saved && <p role="status" className="text-xs text-muted-foreground">{vi ? 'Lưu bản nháp trước khi đề xuất hoặc duyệt sửa.' : 'Save the draft before proposing or accepting edits.'}</p>}
      <button type="button" data-note-proposal-create className="note-edit-command" disabled={disabled || working || !saved || !onApplied} onClick={suggest}><Plus size={14} />{vi ? 'Tạo bản xem trước' : 'Create preview'}</button>
    </div>}
    {error && <p role="alert" className="break-words text-xs text-destructive">{error}</p>}
    {query.isError && <button type="button" className="note-edit-command" disabled={disabled || working} onClick={() => void query.refetch()}><RotateCcw size={13} />{vi ? 'Tải lại đề xuất' : 'Retry proposals'}</button>}
    {rows.map(row => <details key={row.id} className="note-edit-proposal" data-note-proposal={row.id} open={row.status === 'pending'}>
      <summary><ChevronDown size={13} /><span>{row.operation ? labels[row.operation] : (vi ? 'Đề xuất' : 'Proposal')}</span><span className="ml-auto text-muted-foreground">{({ pending: vi ? 'Chờ duyệt' : 'Pending', accepted: vi ? 'Đã duyệt' : 'Accepted', rejected: vi ? 'Đã bỏ qua' : 'Rejected', unavailable: vi ? 'Nguồn không còn' : 'Unavailable' })[row.status]}</span></summary>
      {row.status !== 'unavailable' && <>
        {row.original && <div><p>{vi ? 'Bản gốc' : 'Original'}</p><pre>{row.original}</pre></div>}
        {row.operation !== 'delete' && <div><p>{row.operation === 'comment' ? (vi ? 'Nhận xét' : 'Comment') : (vi ? 'Nội dung mới' : 'New text')}</p><pre>{row.replacement}</pre></div>}
        {row.status === 'pending' && <div className="flex flex-wrap gap-2">
          <button type="button" data-note-proposal-accept className="note-edit-command" disabled={disabled || working || !saved || !onApplied} onClick={() => resolve(row, 'accept')}><Check size={13} />{vi ? 'Chấp nhận' : 'Accept'}</button>
          <button type="button" data-note-proposal-reject className="note-edit-command" disabled={disabled || working} onClick={() => resolve(row, 'reject')}><X size={13} />{vi ? 'Bỏ qua' : 'Reject'}</button>
        </div>}
      </>}
    </details>)}
    {query.hasNextPage && <button type="button" className="note-edit-command" disabled={disabled || working || query.isFetchingNextPage} onClick={() => void query.fetchNextPage()}><Plus size={13} />{vi ? 'Tải thêm đề xuất' : 'More proposals'}</button>}
  </section>;
}
