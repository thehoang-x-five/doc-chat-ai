// Notebook presentation adapted from DeepTutor (Apache-2.0).
// TheDocAI owns persistence and scope; see fe/third-party/DeepTutor/README.md.
import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { useInfiniteQuery, useQueryClient } from '@tanstack/react-query';
import { useLocation, useNavigate, useOutletContext } from 'react-router-dom';
import { BookOpen, Check, Download, Loader2, MoreHorizontal, PenLine, Pin, Plus, RefreshCw, Search, Sparkles, Trash2, Upload, X } from 'lucide-react';
import type { AppOutletContext } from '@/App';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { apiClient } from '@/lib/api';
import { notebookAssistantPageHash } from '@/lib/notebookAssistant';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import type { MemoriFact } from '@/types/memori';
import { AlertDialog, AlertDialogContent, AlertDialogHeader, AlertDialogTitle, AlertDialogDescription, AlertDialogFooter, AlertDialogCancel, AlertDialogAction } from '@/components/ui/alert-dialog';
import NotebookRecordActions from './NotebookRecordActions';
import { NoteAppearancePicker, NoteCardIcon } from './NoteAppearancePicker';
import { NoteCompanion } from './NoteCompanion';
import { noteAppearanceKey, noteDisplay, readNoteAppearances, type NoteAppearance } from '@/lib/noteAppearance';
import { importNoteFile } from '@/lib/notebookFileImport';
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu';
import './notebook.css';
const NotePageEditor = lazy(() => import('./NotePageEditor'));

export function NotebookNotes({ workspaceId }: { workspaceId: string }) {
  const { user } = useAuth();
  const { language, t } = useI18n();
  const vi = language === 'vi';
  const { pushToast } = useOutletContext<AppOutletContext>();
  const client = useQueryClient();
  const location = useLocation();
  const navigate = useNavigate();
  const consumedRequest = useRef('');
  const requestedNote = useRef<{ key: string; noteId: number } | null>(null);
  const [openingNote, setOpeningNote] = useState(false);
  const [search, setSearch] = useState('');
  const [editor, setEditor] = useState<MemoriFact | 'new' | null>(null);
  const [draft, setDraft] = useState('');
  const [editorRevision, setEditorRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const alive = useRef(true);
  const [pendingDelete, setPendingDelete] = useState<MemoriFact | 'selected' | null>(null);
  const [discard, setDiscard] = useState(false);
  const [selection, setSelection] = useState<Set<number>>(new Set());
  const [selectionMode, setSelectionMode] = useState(false);
  const appearanceKey = noteAppearanceKey(user?.id || '', workspaceId);
  const [appearances, setAppearances] = useState(() => readNoteAppearances(localStorage, appearanceKey));
  const [appearance, setAppearance] = useState<NoteAppearance>({});
  const initialAppearance = useRef<NoteAppearance>({});
  const [companion, setCompanion] = useState(false);
  const [draftPageKey, setDraftPageKey] = useState(() => crypto.randomUUID());
  const [selectedPassage, setSelectedPassage] = useState('');
  const [insertion, setInsertion] = useState<{ id: number; text: string }>();
  const importInput = useRef<HTMLInputElement>(null);
  const importController = useRef<AbortController | null>(null);
  const [importing, setImporting] = useState(false);
  const queuedPageDelete = useRef(false);
  useEffect(() => { alive.current = true; return () => { alive.current = false; importController.current?.abort(); }; }, []);
  const notes = useInfiniteQuery({
    queryKey: ['memory', 'facts', workspaceId, user?.id, 'study', 'notebook'],
    initialPageParam: 0,
    queryFn: ({ pageParam }) => apiClient.listFacts({ workspaceId, entityId: user!.id, memoryType: 'study', limit: 50, offset: pageParam }),
    getNextPageParam: (last, pages) => last.length === 50 ? pages.length * 50 : undefined,
    enabled: Boolean(user && workspaceId),
  });
  const all = [...new Map((notes.data?.pages.flat() || []).filter(note => note.memoryType === 'study').map(note => [note.id, note])).values()];
  const visible = all.filter(note => note.content.toLocaleLowerCase().includes(search.toLocaleLowerCase())).sort((a, b) => Number(Boolean(b.isPinned)) - Number(Boolean(a.isPinned)));
  const appearanceChanged = appearance.icon !== initialAppearance.current.icon || appearance.cover !== initialAppearance.current.cover;
  const changed = editor === 'new' ? Boolean(draft.trim()) || appearanceChanged : editor && (draft !== editor.content || appearanceChanged);
  useEffect(() => {
    if (!changed) return;
    const beforeUnload = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ''; };
    window.addEventListener('beforeunload', beforeUnload);
    return () => window.removeEventListener('beforeunload', beforeUnload);
  }, [changed]);
  const openEditor = (note: MemoriFact | 'new') => { requestedNote.current = null; setOpeningNote(false); importController.current?.abort(); importController.current = null; setImporting(false); if (note === 'new') setDraftPageKey(crypto.randomUUID()); const next = note === 'new' ? {} : appearances[note.id] || {}; initialAppearance.current = next; setAppearance(next); setEditor(note); setDraft(note === 'new' ? '' : note.content); setCompanion(false); setSelectedPassage(''); setInsertion(undefined); setSelection(new Set()); setSelectionMode(false); };
  useEffect(() => {
    const request = (location.state as { notebookRequest?: { workspaceId: string; entityId: string; noteId?: number; create?: boolean } } | null)?.notebookRequest;
    if (!request || consumedRequest.current === location.key) return;
    consumedRequest.current = location.key;
    if (request.workspaceId === workspaceId && request.entityId === user?.id && !editor) {
      if (request.create) openEditor('new');
      else if (Number.isSafeInteger(request.noteId) && request.noteId! > 0) {
        requestedNote.current = { key: location.key, noteId: request.noteId! };
        setOpeningNote(true);
      }
    }
    navigate({ pathname: location.pathname, search: location.search }, { replace: true, state: null });
    // Consume navigation once before opening the editor or fetching another page.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.key, workspaceId, user?.id]);
  useEffect(() => {
    const target = requestedNote.current;
    if (!target || !openingNote || notes.isFetching) return;
    const note = notes.data?.pages.flat().find(note => note.id === target.noteId && note.memoryType === 'study');
    if (note) {
      requestedNote.current = null;
      setOpeningNote(false);
      openEditor(note);
    } else if (notes.isError || (!notes.hasNextPage && notes.isSuccess)) {
      requestedNote.current = null;
      setOpeningNote(false);
      pushToast({ type: 'error', message: vi ? 'Không mở được ghi chú. Ghi chú có thể đã bị xóa hoặc không còn truy cập được.' : 'Could not open this note. It may be deleted or unavailable.' });
    } else if (notes.hasNextPage) void notes.fetchNextPage();
    // Resolve the requested ID from the authorized list, not a stale recall preview.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [openingNote, notes.data, notes.isFetching, notes.isError, notes.isSuccess, notes.hasNextPage]);
  const requestClose = () => { if (busy) return; if (changed) setDiscard(true); else setEditor(null); };
  const refresh = () => {
    for (const domain of ['facts', 'stats', 'graph']) void client.invalidateQueries({ queryKey: ['memory', domain, workspaceId, user?.id] });
  };
  const mutate = async (action: () => Promise<unknown>, done: () => void) => {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    const generation = sessionGeneration();
    try {
      await action();
      if (!alive.current || !isCurrentSession(generation)) return;
      refresh();
      done();
    } catch (error) {
      if (alive.current && isCurrentSession(generation)) pushToast({ type: 'error', message: error instanceof Error ? error.message : t.common.error });
    } finally {
      busyRef.current = false;
      if (alive.current) setBusy(false);
    }
  };
  const save = () => {
    if (!editor || !user || !draft.trim()) return;
    const generation = sessionGeneration();
    void mutate(async () => {
      if (editor === 'new') {
        const pageKey = `draft-${draftPageKey}`;
        const history = await apiClient.getNotebookAssistantHistory(pageKey, workspaceId);
        const saved = await apiClient.request<{ note_id: number; page_key: string }>(`/api/v1/study/notebook-assistant/${pageKey}/promote`, {
          method: 'POST', body: JSON.stringify({ workspace_id: workspaceId, idempotency_key: draftPageKey,
            expected_revision: history.revision, page_content: draft, expected_page_hash: await notebookAssistantPageHash(draft), confirmed: true }),
        }, true);
        if (alive.current && isCurrentSession(generation)) persistAppearance(saved.note_id);
      } else {
        if (draft !== editor.content) await apiClient.updateFactContent(editor.id, draft, workspaceId, await notebookAssistantPageHash(editor.content));
        if (alive.current && isCurrentSession(generation)) persistAppearance(editor.id);
      }
    }, () => { setEditor(null); pushToast({ type: 'success', message: vi ? 'Đã lưu ghi chú' : 'Note saved' }); });
  };
  const persistAppearance = (id: number) => {
    try {
      const next = { ...readNoteAppearances(localStorage, appearanceKey), [id]: appearance };
      localStorage.setItem(appearanceKey, JSON.stringify(next)); setAppearances(next);
    } catch { pushToast({ type: 'info', message: vi ? 'Nội dung đã lưu, nhưng không lưu được giao diện trang trên trình duyệt.' : 'Content saved, but page appearance could not be stored in this browser.' }); }
  };
  const importDocument = async (file?: File) => {
    if (!file) return;
    importController.current?.abort();
    const controller = new AbortController(); importController.current = controller; setImporting(true);
    try {
      const generation = sessionGeneration(); const result = await importNoteFile(file, controller.signal);
      if (!alive.current || controller.signal.aborted || !isCurrentSession(generation)) return;
      openEditor('new'); setDraft(result.markdown);
      if (result.word) pushToast({ type: 'info', message: vi ? 'Đã nhập văn bản từ Word. Ảnh và bố cục Word không được giữ lại; vui lòng kiểm tra trước khi lưu.' : 'Word text imported. Images and Word layout are not retained; review before saving.' });
    } catch (error) {
      if (!alive.current || controller.signal.aborted) return;
      const messages: Record<string, [string, string]> = {
        extension: ['Chọn tệp Word .docx, Markdown hoặc văn bản (.doc cũ chưa được hỗ trợ).', 'Choose Word .docx, Markdown or text (.doc is not supported).'],
        'word-size': ['Tệp Word tối đa 5 MB.', 'Word files must be at most 5 MB.'],
        'text-size': ['Nội dung nhập tối đa 120 KB.', 'Imported text must be at most 120 KB.'],
        'empty-word': ['Tệp Word không có văn bản có thể nhập.', 'This Word file contains no importable text.'],
        'word-timeout': ['Đọc Word quá thời gian. Hãy thử tệp nhỏ hơn.', 'Word import timed out. Try a smaller file.'],
      };
      const code = error instanceof Error ? error.message : '';
      pushToast({ type: 'error', message: messages[code]?.[vi ? 0 : 1] || (vi ? 'Không thể nhập tệp. Tệp có thể bị hỏng, được bảo vệ hoặc chứa nội dung không hỗ trợ.' : 'Could not import this file. It may be invalid, protected or contain unsupported content.') });
    } finally { if (importController.current === controller) { importController.current = null; setImporting(false); } if (importInput.current) importInput.current.value = ''; }
  };
  const remove = () => {
    if (!pendingDelete) return;
    const ids = pendingDelete === 'selected' ? [...selection] : [pendingDelete.id];
    void mutate(() => apiClient.deleteFacts(ids, workspaceId), () => { setPendingDelete(null); setSelection(new Set()); setSelectionMode(false); if (editor && editor !== 'new' && ids.includes(editor.id)) setEditor(null); });
  };
  const cancelSelection = () => { setSelection(new Set()); setSelectionMode(false); };
  const toggleSelection = (id: number) => {
    if (busyRef.current) return;
    setSelection(previous => { const next = new Set(previous); if (next.has(id)) next.delete(id); else if (next.size < 100) next.add(id); return next; });
  };
  const deleteLabel = !selectionMode ? (vi ? 'Chọn ghi chú để xóa' : 'Select notes to delete') : (vi ? `Xóa ghi chú đã chọn (${selection.size})` : `Delete selected notes (${selection.size})`);
  const exportNotes = () => {
    downloadNote(visible.map(note => note.content).join('\n\n---\n\n'), 'so-tay');
  };
  const downloadNote = (content: string, name: string) => {
    const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const filename = Array.from(name, char => char.charCodeAt(0) < 32 ? '_' : char).join('').replace(/[<>:"/\\|?*]/g, '_');
    const anchor = document.createElement('a'); anchor.href = url; anchor.download = `${filename.slice(0, 100) || 'so-tay'}.md`; anchor.click(); URL.revokeObjectURL(url);
  };
  return <section className="notebook-console" data-notebook-notes>
    {openingNote && <div className="notebook-request-status" role="status">{vi ? 'Đang mở ghi chú…' : 'Opening note…'}<button className="workspace-icon-button" title={vi ? 'Hủy mở ghi chú' : 'Cancel opening note'} aria-label={vi ? 'Hủy mở ghi chú' : 'Cancel opening note'} onClick={() => { requestedNote.current = null; setOpeningNote(false); }}><X size={14} /></button></div>}
    {!editor && <><header className="notebook-shelf-header"><h1><PenLine size={17} />{vi ? 'Sổ tay' : 'Notebook'}</h1><div><input ref={importInput} hidden type="file" accept=".docx,.md,.markdown,.txt,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,text/markdown" onChange={event => void importDocument(event.target.files?.[0])} /><button type="button" onClick={() => importInput.current?.click()} className="note-decoration-button" data-import-note disabled={importing} title={vi ? 'Nhập Word .docx, Markdown hoặc văn bản' : 'Import Word .docx, Markdown or text'} aria-label={vi ? 'Nhập Word .docx, Markdown hoặc văn bản' : 'Import Word .docx, Markdown or text'}>{importing ? <Loader2 size={15} className="animate-spin" /> : <Upload size={15} />}<span>{importing ? (vi ? 'Đang nhập…' : 'Importing…') : (vi ? 'Nhập tệp' : 'Import file')}</span></button><button type="button" data-new-note onClick={() => openEditor('new')} className="notebook-primary"><Plus size={16} />{vi ? 'Trang mới' : 'New page'}</button></div></header><div className="notebook-shelf-body"><div className="notebook-toolbar">
      <label className="notebook-search"><Search size={16} /><input type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder={vi ? 'Tìm ghi chú…' : 'Find notes…'} aria-label={vi ? 'Tìm ghi chú' : 'Find notes'} /></label>
      <button className="workspace-icon-button" title={t.account.refresh} aria-label={t.account.refresh} onClick={() => void notes.refetch()}><RefreshCw size={16} className={notes.isFetching ? 'animate-spin' : ''} /></button>
      <button className="workspace-icon-button" title={vi ? 'Xuất ghi chú đang hiển thị' : 'Export visible notes'} aria-label={vi ? 'Xuất ghi chú đang hiển thị' : 'Export visible notes'} onClick={exportNotes} disabled={!visible.length}><Download size={16} /></button>
      <button type="button" data-note-bulk-delete className="workspace-icon-button text-destructive" disabled={busy || (selectionMode ? !selection.size : !visible.length)} title={deleteLabel} aria-label={deleteLabel} aria-pressed={selectionMode} onClick={() => selectionMode ? setPendingDelete('selected') : setSelectionMode(true)}><Trash2 size={16} /></button>
      {selectionMode && <button type="button" data-note-cancel-selection className="workspace-icon-button" disabled={busy} title={vi ? 'Hủy chọn' : 'Cancel selection'} aria-label={vi ? 'Hủy chọn' : 'Cancel selection'} onClick={cancelSelection}><X size={16} /></button>}
      <span className="notebook-page-count">{visible.length}{notes.hasNextPage ? '+' : ''} {vi ? 'trang' : 'pages'}</span>
    </div>
    {notes.isError && <div role="alert" className="py-4 text-sm text-destructive">{notes.error.message} <button type="button" onClick={() => void notes.refetch()}>{t.common.retry}</button></div>}
    {notes.isLoading && <div role="status" className="flex justify-center py-16"><Loader2 size={22} className="animate-spin" /></div>}
    {!notes.isLoading && !notes.isError && !visible.length && <div className="notebook-empty"><BookOpen size={36} strokeWidth={1.2} /><p>{search ? (vi ? 'Không tìm thấy ghi chú' : 'No matching notes') : (vi ? 'Chưa có ghi chú' : 'No notes yet')}</p><button onClick={() => openEditor('new')} className="notebook-primary"><Plus size={16} />{vi ? 'Ghi chú mới' : 'New note'}</button></div>}
    <div className="notebook-card-grid">{visible.map(note => {
      const display = noteDisplay(note.content, vi ? 'Không có tiêu đề' : 'Untitled'); const look = appearances[note.id] || {};
      return <article key={note.id} className={`notebook-card${look.cover ? ' has-cover' : ''}`} data-note-id={note.id}>
        <button type="button" className="notebook-card-open" data-open-note={note.id} onClick={() => selectionMode ? toggleSelection(note.id) : openEditor(note)} aria-label={display.title} aria-pressed={selectionMode ? selection.has(note.id) : undefined} disabled={busy && selectionMode}>
          {look.cover && <span className="notebook-card-cover" style={{ backgroundColor: look.cover }} />}
          <span className="notebook-card-body"><NoteCardIcon icon={look.icon} /><span className="notebook-record-title">{display.title}</span><span className="notebook-card-preview">{display.preview || (vi ? 'Trang trống' : 'Empty page')}</span><span className="notebook-record-meta">{note.createdAt ? new Date(note.createdAt).toLocaleDateString(vi ? 'vi-VN' : 'en-US') : (vi ? 'Đã lưu' : 'Saved')}</span></span>
        </button>
        <div className="notebook-card-controls">{selectionMode && <input type="checkbox" aria-label={`${vi ? 'Chọn' : 'Select'} ${display.title}`} checked={selection.has(note.id)} disabled={busy} onChange={() => toggleSelection(note.id)} />}<button type="button" className="workspace-icon-button" disabled={busy} onClick={() => void mutate(() => apiClient.pinFact(note.id, !note.isPinned, workspaceId), () => undefined)} title={vi ? 'Ghim / bỏ ghim' : 'Pin / unpin'} aria-label={vi ? 'Ghim / bỏ ghim' : 'Pin / unpin'} aria-pressed={Boolean(note.isPinned)}><Pin size={14} className={note.isPinned ? 'text-primary fill-primary/20' : ''} /></button><NotebookRecordActions targets={[]} disabled={busy} onEdit={() => openEditor(note)} onDelete={() => setPendingDelete(note)} onRelocate={() => undefined} /></div>
      </article>;
    })}</div>
    {notes.hasNextPage && <button type="button" disabled={notes.isFetchingNextPage} onClick={() => void notes.fetchNextPage()} className="mx-auto mt-4 block rounded-md border border-border px-4 py-2 text-sm">{notes.isFetchingNextPage ? (vi ? 'Đang tải…' : 'Loading…') : (vi ? 'Xem thêm' : 'Load more')}</button>}</div></>}
    {editor && <div className="note-writing-workspace" data-note-page>
      <div className="note-writing-main">
      <header className="note-page-topbar">
        <nav className="note-page-breadcrumb" aria-label={vi ? 'Điều hướng Sổ tay' : 'Notebook navigation'}><button type="button" data-note-back onClick={requestClose} disabled={busy} title={vi ? 'Về Sổ tay' : 'Back to notebook'}><PenLine size={17} /><span>{vi ? 'Sổ tay' : 'Notebook'}</span></button><span className="note-page-separator" aria-hidden="true">/</span><span className="note-page-crumb" aria-current="page" title={noteDisplay(draft, vi ? 'Trang mới' : 'New page').title}>{noteDisplay(draft, vi ? 'Trang mới' : 'New page').title}</span></nav>
        <span role="status" className="hidden text-xs text-muted-foreground sm:inline">{busy ? (vi ? 'Đang lưu…' : 'Saving…') : changed ? (vi ? 'Chưa lưu' : 'Unsaved') : (vi ? 'Đã lưu' : 'Saved')}</span>
        <button type="button" data-note-assistant-toggle onClick={() => setCompanion(!companion)} aria-pressed={companion} className="workspace-icon-button" title={vi ? 'Trợ lý Sổ tay' : 'Notebook assistant'} aria-label={vi ? 'Trợ lý Sổ tay' : 'Notebook assistant'}><Sparkles size={17} /></button>
        <button type="button" data-save-note onClick={save} disabled={busy || !draft.trim() || !changed} className="notebook-primary">{busy ? <Loader2 size={15} className="animate-spin" /> : <Check size={15} />}{t.common.save}</button>
        <DropdownMenu modal={false}>
          <DropdownMenuTrigger asChild><button type="button" data-note-page-menu className="workspace-icon-button" disabled={busy} title={vi ? 'Thao tác trang' : 'Page actions'} aria-label={vi ? 'Thao tác trang' : 'Page actions'}><MoreHorizontal size={17} /></button></DropdownMenuTrigger>
          <DropdownMenuContent align="end" collisionPadding={12} className="w-56" onCloseAutoFocus={event => { if (queuedPageDelete.current) { queuedPageDelete.current = false; event.preventDefault(); if (editor !== 'new') setPendingDelete(editor); } }}>
            <DropdownMenuItem data-note-export-page className="gap-2 text-xs font-normal" disabled={!draft.trim()} onSelect={() => downloadNote(draft, noteDisplay(draft, 'so-tay').title)}><Download size={15} />{vi ? 'Tải xuống trang' : 'Download page'}</DropdownMenuItem>
            <DropdownMenuItem data-note-pin-page className="gap-2 text-xs font-normal" disabled={editor === 'new'} onSelect={() => { if (editor !== 'new') void mutate(() => apiClient.pinFact(editor.id, !editor.isPinned, workspaceId), () => setEditor({ ...editor, isPinned: !editor.isPinned })); }}><Pin size={15} />{editor !== 'new' && editor.isPinned ? (vi ? 'Bỏ ghim trang' : 'Unpin page') : (vi ? 'Ghim trang' : 'Pin page')}</DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem data-note-delete-page className="gap-2 text-xs font-normal text-destructive" disabled={editor === 'new'} onSelect={() => { queuedPageDelete.current = true; }}><Trash2 size={15} />{vi ? 'Xóa trang' : 'Delete page'}</DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </header>
      <div className="note-writing-columns"><div className="note-writing-scroll">
        <Suspense fallback={<div role="status" className="py-16 text-center text-sm">{vi ? 'Đang mở trang…' : 'Opening page…'}</div>}><NotePageEditor key={`${typeof editor === 'string' ? editor : editor.id}:${editorRevision}`} pageKey={editor === 'new' ? `draft-${draftPageKey}` : `note-${editor.id}`} workspaceId={workspaceId} onOpenLearning={target => { if (!busy && (!changed || window.confirm(vi ? 'Rời trang và bỏ thay đổi chưa lưu?' : 'Leave this page and discard unsaved changes?'))) navigate(target); }} initialMarkdown={draft} onChange={setDraft} disabled={busy} decorations={<NoteAppearancePicker value={appearance} onChange={setAppearance} disabled={busy} />} onSelection={setSelectedPassage} insertion={insertion} onInserted={() => setInsertion(undefined)} /></Suspense>
      </div></div>
      </div>
      {companion && <NoteCompanion key={typeof editor === 'string' ? editor : editor.id} pageKey={editor === 'new' ? `draft-${draftPageKey}` : `note-${editor.id}`} markdown={draft} savedMarkdown={editor === 'new' ? undefined : editor.content}
        selection={selectedPassage} disabled={busy} onClose={() => { if (!busyRef.current) setCompanion(false); }}
        onInsert={text => { if (busyRef.current) return; setInsertion({ id: Date.now(), text }); }} />}
    </div>}
    <AlertDialog open={Boolean(pendingDelete)} onOpenChange={open => { if (!open && !busy) setPendingDelete(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Xóa ghi chú?' : 'Delete note?'}</AlertDialogTitle><AlertDialogDescription>{vi ? 'Ghi chú đã chọn sẽ bị xóa khỏi Sổ tay.' : 'Selected notes will be removed from your notebook.'}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel disabled={busy}>{t.common.cancel}</AlertDialogCancel><AlertDialogAction onClick={event => { event.preventDefault(); remove(); }} disabled={busy} className="bg-destructive text-destructive-foreground">{t.common.delete}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
    <AlertDialog open={discard} onOpenChange={setDiscard}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Bỏ thay đổi chưa lưu?' : 'Discard unsaved changes?'}</AlertDialogTitle><AlertDialogDescription>{vi ? 'Các thay đổi trong trình soạn thảo chưa được lưu.' : 'Your editor changes have not been saved.'}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Tiếp tục sửa' : 'Keep editing'}</AlertDialogCancel><AlertDialogAction onClick={() => { setDiscard(false); setEditor(null); }}>{vi ? 'Bỏ thay đổi' : 'Discard'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </section>;
}
