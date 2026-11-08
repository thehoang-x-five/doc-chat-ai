import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowUpRight, BookOpen, Check, FileText, Loader2, NotebookPen, Plus, RefreshCw, Search, Trash2, X } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { apiClient } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { noteAppearanceKey, noteDisplay, readNoteAppearances } from '@/lib/noteAppearance';
import type { MemoriFact } from '@/types/memori';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { NOTEBOOK_DRAFT_MAX_BYTES, notebookChatDraftKey, readNotebookChatDraft } from '@/lib/notebookChatDraft';
import { Popover, PopoverAnchor, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import './notebook.css';
import './notebookSidebar.css';
const NotePageEditor = lazy(() => import('./NotePageEditor'));

export type NotebookDraftRequest = { id: string; markdown: string };

export function NotebookSidebar({ workspaceId, entityId, currentQuery = '', onClose, draftRequest, onDraftRequestHandled, conversationRecall = true }: {
  workspaceId: string; entityId: string; currentQuery?: string; onClose: () => void;
  draftRequest?: NotebookDraftRequest; onDraftRequestHandled?: () => void;
  conversationRecall?: boolean;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const tr = (vn: string, en: string) => vi ? vn : en;
  const navigate = useNavigate();
  const client = useQueryClient();
  const [search, setSearch] = useState('');
  const [query, setQuery] = useState('');
  const [autoRecall, setAutoRecall] = useState(true);
  const [preview, setPreview] = useState<MemoriFact | null>(null);
  const draftKey = notebookChatDraftKey(entityId, workspaceId);
  const [draft, setDraft] = useState(() => readNotebookChatDraft(sessionStorage, draftKey));
  const [composing, setComposing] = useState(() => Boolean(readNotebookChatDraft(sessionStorage, draftKey)));
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');
  const [draftStored, setDraftStored] = useState(true);
  const [editorVersion, setEditorVersion] = useState(0);
  const [replacement, setReplacement] = useState<NotebookDraftRequest | null>(null);
  const consumedRequest = useRef('');
  const alive = useRef(false);
  const savingRef = useRef(false);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  useEffect(() => {
    if (!draft.trim()) return;
    const beforeUnload = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ''; };
    window.addEventListener('beforeunload', beforeUnload);
    return () => window.removeEventListener('beforeunload', beforeUnload);
  }, [draft]);
  const key = ['memory', 'facts', workspaceId, entityId, 'study', 'chat-panel'];
  const appearances = readNoteAppearances(localStorage, noteAppearanceKey(entityId, workspaceId));
  useEffect(() => {
    const timer = setTimeout(() => setQuery(search.trim()), 300);
    return () => clearTimeout(timer);
  }, [search]);
  const recallQuery = query || (conversationRecall && autoRecall && currentQuery.trim().length > 3 ? currentQuery.trim() : '');
  const notes = useInfiniteQuery({
    queryKey: key,
    queryFn: ({ pageParam }) => apiClient.listFacts({ workspaceId, entityId, memoryType: 'study', limit: 50, offset: pageParam }),
    initialPageParam: 0,
    getNextPageParam: (last, pages) => last.length === 50 ? pages.length * 50 : undefined,
    enabled: !recallQuery,
  });
  const recall = useQuery({
    queryKey: [...key, 'recall', recallQuery],
    queryFn: () => apiClient.recallFacts({ workspaceId, entityId, memoryType: 'study', query: recallQuery, limit: 12 }),
    enabled: Boolean(recallQuery),
  });
  const recent = [...new Map((notes.data?.pages.flat() ?? []).filter(note => note.memoryType === 'study').map(note => [note.id, note])).values()];
  const results = recallQuery ? (recall.data?.facts ?? []).filter(note => note.memoryType === 'study') : recent;
  const loading = recallQuery ? recall.isPending : notes.isPending;
  const failed = recallQuery ? recall.isError : notes.isError;
  const refreshing = recallQuery ? recall.isFetching : notes.isFetching;
  const refresh = () => { void client.invalidateQueries({ queryKey: key }); };
  const openPage = (note?: MemoriFact) => navigate('/notebook', {
    state: { notebookRequest: { workspaceId, entityId, ...(note ? { noteId: note.id } : { create: true }) } },
  });
  const updateDraft = (value: string) => {
    setDraft(value);
    setSaveError('');
    try { sessionStorage.setItem(draftKey, value); setDraftStored(true); }
    catch { setDraftStored(false); }
  };
  useEffect(() => {
    if (!draftRequest || consumedRequest.current === draftRequest.id || saving) return;
    consumedRequest.current = draftRequest.id;
    if (draft.trim()) setReplacement(draftRequest);
    else {
      setDraft(draftRequest.markdown); setPreview(null); setComposing(true); setSaveError('');
      setEditorVersion(version => version + 1);
      try { sessionStorage.setItem(draftKey, draftRequest.markdown); setDraftStored(true); }
      catch { setDraftStored(false); }
    }
    onDraftRequestHandled?.();
  }, [draftRequest, draft, draftKey, saving, onDraftRequestHandled]);
  const discard = () => {
    if (savingRef.current) return;
    try { sessionStorage.removeItem(draftKey); } catch { /* The visible draft still clears. */ }
    setDraft(''); setComposing(false); setSaveError(''); setEditorVersion(version => version + 1);
  };
  const save = async () => {
    const markdown = draft.trim();
    if (!markdown || savingRef.current) return;
    if (new TextEncoder().encode(markdown).length > NOTEBOOK_DRAFT_MAX_BYTES) {
      setSaveError(tr('Ghi chú tối đa 120 KB.', 'Notes must be at most 120 KB.')); return;
    }
    savingRef.current = true; setSaving(true); setSaveError('');
    const generation = sessionGeneration();
    const current = () => isCurrentSession(generation) && localStorage.getItem('currentWorkspaceId') === workspaceId;
    try {
      const ids = await apiClient.addFacts({ workspaceId, entityId, facts: [{ content: markdown, memoryType: 'study', sourceType: 'study_note', importanceScore: 1 }] });
      if (!current()) return;
      if (!ids.length) throw new Error('Not persisted');
      // Clear only the submitted version; a newer browser draft must survive a late response.
      try { if (readNotebookChatDraft(sessionStorage, draftKey) === draft) sessionStorage.removeItem(draftKey); } catch { /* Keep the saved result even if browser storage is unavailable. */ }
      void client.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId, entityId, 'study'] });
      void client.invalidateQueries({ queryKey: ['memory', 'stats', workspaceId, entityId] });
      if (!alive.current) return;
      setDraft(''); setComposing(false); setEditorVersion(version => version + 1);
      setPreview({ id: ids[0], content: markdown, memoryType: 'study', sourceType: 'study_note', importanceScore: 1, similarity: 0, lexicalScore: 0, rankScore: 0 });
    } catch {
      if (alive.current && current()) setSaveError(tr('Chưa lưu được ghi chú. Nội dung có thể đã tồn tại; bản nháp vẫn được giữ.', 'Note not saved. It may already exist; your draft is retained.'));
    } finally {
      savingRef.current = false;
      if (alive.current) setSaving(false);
    }
  };
  const icon = (note: MemoriFact) => appearances[note.id]?.icon
    ? <span className="notebook-side-page-icon" aria-hidden="true">{appearances[note.id].icon}</span> : <FileText size={17} strokeWidth={1.5} />;
  return <div className="chat-details-surface notebook-side" data-chat-panel="notebook">
    <header className="reader-toolbar chat-panel-header"><NotebookPen size={17} /><Popover open={Boolean(replacement)} onOpenChange={open => { if (!open) setReplacement(null); }}><PopoverAnchor asChild><h3>{tr('Sổ tay', 'Notebook')}</h3></PopoverAnchor><PopoverContent align="start" className="notebook-side-replacement" data-notebook-replace-confirm><p>{tr('Bạn đang có bản nháp chưa lưu. Thay bằng câu trả lời này?', 'You have an unsaved draft. Replace it with this answer?')}</p><div><button type="button" onClick={() => setReplacement(null)}>{tr('Giữ bản nháp', 'Keep draft')}</button><button type="button" disabled={saving} data-notebook-replace-answer onClick={() => {
      if (!replacement || savingRef.current) return;
      updateDraft(replacement.markdown); setPreview(null); setComposing(true); setEditorVersion(version => version + 1); setReplacement(null);
    }}>{tr('Thay bản nháp', 'Replace draft')}</button></div></PopoverContent></Popover>
      <button type="button" className="workspace-icon-button" onClick={() => navigate('/notebook')} title={tr('Mở toàn bộ Sổ tay', 'Open notebook')} aria-label={tr('Mở toàn bộ Sổ tay', 'Open notebook')}><ArrowUpRight size={16} /></button>
      <button type="button" className="workspace-icon-button" disabled={refreshing} onClick={refresh} title={tr('Làm mới sổ tay', 'Refresh notebook')} aria-label={tr('Làm mới sổ tay', 'Refresh notebook')}><RefreshCw size={15} className={refreshing ? 'animate-spin' : ''} /></button>
      <button type="button" className="workspace-icon-button" onClick={onClose} title={tr('Đóng sổ tay', 'Close notebook')} aria-label={tr('Đóng sổ tay', 'Close notebook')}><X size={17} /></button>
    </header>
    {composing ? <>
      <div className="notebook-side-preview-toolbar"><button className="workspace-icon-button" disabled={saving} onClick={() => setComposing(false)} title={tr('Về danh sách, giữ bản nháp', 'Back to notes, keep draft')} aria-label={tr('Về danh sách, giữ bản nháp', 'Back to notes, keep draft')}><ArrowLeft size={15} /></button><span>{tr('Trang mới', 'New page')}</span><span className="notebook-side-draft-status" role="status">{saving ? tr('Đang lưu…', 'Saving…') : draftStored ? tr('Bản nháp', 'Draft') : tr('Chưa giữ được bản nháp', 'Draft not retained')}</span>
        <Popover><PopoverTrigger asChild><button className="workspace-icon-button" disabled={saving || !draft} aria-label={tr('Bỏ bản nháp', 'Discard draft')} title={tr('Bỏ bản nháp', 'Discard draft')}><Trash2 size={14} /></button></PopoverTrigger><PopoverContent align="end" className="notebook-side-discard"><p>{tr('Bỏ nội dung chưa lưu?', 'Discard unsaved content?')}</p><button disabled={saving} onClick={discard}>{tr('Bỏ bản nháp', 'Discard draft')}</button></PopoverContent></Popover>
      </div>
      {saveError && <p className="notebook-side-save-error" role="alert">{saveError}</p>}
      <div className="notebook-side-editor chat-scrollbar" data-notebook-side-editor>
        <Suspense fallback={<p className="notebook-side-status" role="status">{tr('Đang mở trình soạn thảo…', 'Opening editor…')}</p>}><NotePageEditor key={editorVersion} initialMarkdown={draft} onChange={updateDraft} disabled={saving} compact /></Suspense>
      </div>
    </> : preview ? <>
      <div className="notebook-side-preview-toolbar"><button className="workspace-icon-button" onClick={() => setPreview(null)} title={tr('Về danh sách ghi chú', 'Back to notes')} aria-label={tr('Về danh sách ghi chú', 'Back to notes')}><ArrowLeft size={15} /></button><span>{noteDisplay(preview.content, tr('Không có tiêu đề', 'Untitled')).title}</span><button className="workspace-icon-button" data-notebook-open-page onClick={() => openPage(preview)} title={tr('Mở trang để chỉnh sửa', 'Open page to edit')} aria-label={tr('Mở trang để chỉnh sửa', 'Open page to edit')}><ArrowUpRight size={15} /></button></div>
      <article className="notebook-side-preview prose prose-sm dark:prose-invert chat-scrollbar" data-notebook-side-preview>
        <ReactMarkdown remarkPlugins={[remarkGfm]} skipHtml components={{ img: () => null, a: ({ children, href }) => <a href={href} target="_blank" rel="noopener noreferrer">{children}</a> }}>{preview.content}</ReactMarkdown>
      </article>
    </> : <>
      <div className="notebook-side-search-row"><label className="notebook-side-search"><Search size={14} /><input value={search} onChange={event => setSearch(event.target.value)} placeholder={tr('Tìm ghi chú…', 'Find notes…')} aria-label={tr('Tìm trong sổ tay', 'Search notebook')} />{search && <button className="workspace-icon-button" onClick={() => setSearch('')} title={tr('Xóa tìm kiếm', 'Clear search')} aria-label={tr('Xóa tìm kiếm', 'Clear search')}><X size={13} /></button>}</label></div>
      <div className="notebook-side-body chat-scrollbar">
        {conversationRecall && <label className="notebook-side-auto"><input type="checkbox" checked={autoRecall} onChange={event => setAutoRecall(event.target.checked)} />{tr('Gợi nhớ theo hội thoại', 'Recall from conversation')}</label>}
        {recallQuery && <div className="notebook-side-context"><span>{query ? tr('Đang tìm', 'Searching') : tr('Theo câu hỏi gần nhất', 'Latest question')}</span><p title={recallQuery}>{recallQuery}</p></div>}
        <div className="notebook-side-list-heading"><BookOpen size={14} /><h4>{recallQuery ? tr('Sổ tay được gợi nhớ', 'Recalled notes') : tr('Ghi chú đã lưu', 'Saved notes')}</h4>{!loading && !failed && <span>{results.length}{!recallQuery && notes.hasNextPage ? '+' : ''}</span>}</div>
        {loading && <p className="notebook-side-status" role="status">{tr('Đang tìm ghi chú…', 'Finding notes…')}</p>}
        {failed && <div className="notebook-side-status" role="alert"><p>{tr('Không tải được ghi chú.', 'Could not load notes.')}</p><button onClick={refresh}>{tr('Thử lại', 'Retry')}</button></div>}
        {!loading && !failed && !results.length && <div className="notebook-side-empty"><NotebookPen size={27} strokeWidth={1.2} /><p>{recallQuery ? tr('Không có ghi chú liên quan.', 'No relevant notes.') : tr('Chưa có ghi chú.', 'No notes yet.')}</p><button onClick={() => recallQuery ? navigate('/notebook') : setComposing(true)}>{recallQuery ? tr('Mở Sổ tay', 'Open notebook') : tr('Tạo trang mới', 'Create page')}</button></div>}
        {results.map(note => {
          const display = noteDisplay(note.content, tr('Không có tiêu đề', 'Untitled'));
          return <button type="button" key={note.id} className="notebook-side-record" data-notebook-side-note={note.id} onClick={() => setPreview(note)}>
            {icon(note)}<span className="notebook-side-record-body"><span className="notebook-side-record-title">{display.title}</span>{display.preview && <span className="notebook-side-record-excerpt">{display.preview}</span>}<span className="notebook-side-record-meta">{recallQuery && Number.isFinite(note.similarity) && <span>{Math.round(Math.max(0, Math.min(1, note.similarity)) * 100)}% {tr('khớp', 'match')}</span>}{note.createdAt && <time dateTime={note.createdAt}>{new Date(note.createdAt).toLocaleDateString(vi ? 'vi-VN' : 'en-US')}</time>}</span></span>
          </button>;
        })}
        {!recallQuery && notes.hasNextPage && <button className="notebook-side-load" disabled={notes.isFetchingNextPage} onClick={() => void notes.fetchNextPage()}>{tr('Tải thêm', 'Load more')}</button>}
      </div>
    </>}
    <footer className="notebook-side-footer">{composing ? <button onClick={() => void save()} disabled={saving || !draft.trim()} data-notebook-side-save>{saving ? <Loader2 size={14} className="animate-spin" /> : <Check size={14} />}{tr('Lưu vào Sổ tay', 'Save to notebook')}</button> : <button onClick={() => { setPreview(null); setComposing(true); }} data-notebook-side-new><Plus size={14} />{draft.trim() ? tr('Tiếp tục bản nháp', 'Continue draft') : tr('Trang mới', 'New page')}</button>}</footer>
  </div>;
}
