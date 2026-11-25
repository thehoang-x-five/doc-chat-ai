import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocation, useNavigate } from 'react-router-dom';
import { Archive, ArrowDownUp, Check, ChevronRight, Download, FileImage, FileSpreadsheet, FileText, ListFilter, Loader2, MoreHorizontal, Pencil, Plus, RefreshCw, Search, Smile, Sparkles, Tag, Trash2, Upload, X } from 'lucide-react';
import { apiClient, type Category, type Document } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useIsMobile } from '@/hooks/use-mobile';
import { useI18n } from '@/lib/i18n';
import { sessionGeneration, isCurrentSession } from '@/lib/sessionScope';
import { QUERY_KEYS, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';
import { isSourceReady, sourceBusy, sourceGroups, sourceStatus, sourceProgress, normalizeSourceSearch, selectSourceGroup } from '@/lib/sourceLibrary';
import { toggleSource } from '@/lib/workspaceModel';
import { validateFile, formatBytes } from '@/utils/file';
import { isYoutubeUrl } from '@/utils/sourceUrls';
import { FILE_INPUT_ACCEPT } from '@/components/common/DocumentViewer';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger, DropdownMenuSeparator, DropdownMenuRadioGroup, DropdownMenuRadioItem, DropdownMenuCheckboxItem, DropdownMenuSub, DropdownMenuSubContent, DropdownMenuSubTrigger } from '@/components/ui/dropdown-menu';
import { Popover, PopoverAnchor, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useWorkspace } from './WorkspaceContext';

type Modal = { kind: 'create' } | { kind: 'category'; category: Category } | { kind: 'rename'; document: Document } | { kind: 'summary'; category: Category } | { kind: 'add' } | { kind: 'progress' } | null;
type SourceConfirmation = { ids: string[]; category?: Category };
function SourceCheckbox({ checked, mixed, ...props }: { checked: boolean; mixed?: boolean; onChange: () => void; disabled?: boolean; 'aria-label': string }) {
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => { if (ref.current) ref.current.indeterminate = Boolean(mixed); }, [mixed]);
  return <input {...props} ref={ref} type="checkbox" checked={checked} aria-checked={mixed ? 'mixed' : checked} className="source-checkbox" />;
}

export function SourceLibrary({ onOpen }: { onOpen?: () => void }) {
  const workspace = useWorkspace();
  const { workspaceId, documents, documentsLoading, documentsError, refreshDocuments, openDocument, selection, setSelection } = workspace;
  const { user } = useAuth();
  const mobile = useIsMobile();
  const { language } = useI18n();
  const vi = language === 'vi';
  const tr = (vn: string, en: string) => vi ? vn : en;
  const location = useLocation();
  const navigate = useNavigate();
  const cache = useQueryClient();
  const [query, setQuery] = useState('');
  const [grouped, setGrouped] = useState(true);
  const [unlabelledOnly, setUnlabelledOnly] = useState(false);
  const [archived, setArchived] = useState(false);
  const [sort, setSort] = useState<'name' | 'date' | 'status' | 'size'>('date');
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [batch, setBatch] = useState(false);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [modal, setModal] = useState<Modal>(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [inputMode, setInputMode] = useState<'file' | 'url' | 'text'>('file');
  const [sourceText, setSourceText] = useState('');
  const [autoLabel, setAutoLabel] = useState(true);
  const [importCategory, setImportCategory] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const alive = useRef(true);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [history, setHistory] = useState<{ name: string; at: string }[]>([]);
  const [queue, setQueue] = useState<string[]>([]);
  const [confirm, setConfirm] = useState<SourceConfirmation | null>(null);
  const pendingMenuOverlay = useRef<{ modal: Exclude<Modal, null> } | { confirm: SourceConfirmation } | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const popoverAnchor = useRef<HTMLElement>(null);
  const [dragging, setDragging] = useState(false);
  const [progressIds, setProgressIds] = useState<Set<string>>(new Set());
  const categoriesKey = useMemo(() => ['source-categories', workspaceId], [workspaceId]);
  const categories = useQuery({ queryKey: categoriesKey, queryFn: () => apiClient.getCategories(workspaceId!), enabled: Boolean(workspaceId) });
  const members = useQuery({ queryKey: QUERY_KEYS.workspaceMembers(workspaceId || ''), queryFn: () => apiClient.getWorkspaceMembers(workspaceId!), enabled: Boolean(workspaceId) });
  const canWrite = members.data?.some(member => member.userId === user?.id && ['OWNER', 'EDITOR'].includes(member.role)) === true;
  const archivedDocs = useQuery({ queryKey: QUERY_KEYS.documents(workspaceId || '', true), queryFn: () => apiClient.getDocuments(workspaceId!, { includeArchived: true }), enabled: Boolean(workspaceId && archived) });
  const cats = useMemo(() => (categories.data || []).filter(cat => cat.workspaceId === workspaceId), [categories.data, workspaceId]);
  const allDocs = useMemo(() => (archived ? archivedDocs.data || [] : documents).filter(doc => doc.workspaceId === workspaceId && doc.status !== 'DELETED' && (archived ? doc.status === 'ARCHIVED' : doc.status !== 'ARCHIVED')), [archived, archivedDocs.data, documents, workspaceId]);
  const readyIds = documents.filter(isSourceReady).map(doc => doc.id);
  const sourceSelected = new Set(selection.kind === 'all' ? readyIds : selection.ids);
  const filtered = useMemo(() => {
    const needle = normalizeSourceSearch(query.trim());
    const catIds = new Set(cats.map(cat => cat.id));
    return allDocs.filter(doc => (!unlabelledOnly || !doc.categoryId || !catIds.has(doc.categoryId)) && normalizeSourceSearch(`${doc.name} ${cats.find(cat => cat.id === doc.categoryId)?.name || ''}`).includes(needle))
      .sort((a, b) => sort === 'name' ? a.name.localeCompare(b.name) : sort === 'status' ? a.status.localeCompare(b.status) : sort === 'size' ? (b.size || 0) - (a.size || 0) : Date.parse(b.createdAt) - Date.parse(a.createdAt));
  }, [query, allDocs, unlabelledOnly, cats, sort]);
  const groups = sourceGroups(filtered, cats);
  const displayedCats = groups.categories.filter(group => !unlabelledOnly && (!query.trim() || group.documents.length || normalizeSourceSearch(group.category.name).includes(normalizeSourceSearch(query))));
  const selectedRows = allDocs.filter(doc => selected.has(doc.id));
  const currentGeneration = useRef(sessionGeneration());
  const current = useCallback(() => alive.current && isCurrentSession(currentGeneration.current) && localStorage.getItem('currentWorkspaceId') === workspaceId, [workspaceId]);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const linkedId = new URLSearchParams(location.search).get('docId');
  const linkedDoc = useQuery({ queryKey: ['linked-source', workspaceId, linkedId], queryFn: () => apiClient.getDocument(linkedId!), enabled: Boolean(workspaceId && linkedId), retry: false });
  useEffect(() => {
    if (!linkedDoc.data || linkedDoc.data.workspaceId !== workspaceId || !linkedId) return;
    openDocument(linkedDoc.data);
    const params = new URLSearchParams(location.search); params.delete('docId');
    navigate({ pathname: location.pathname, search: params.toString() }, { replace: true });
    onOpen?.();
  }, [linkedDoc.data, linkedId, workspaceId, openDocument, location.pathname, location.search, navigate, onOpen]);
  const refresh = useCallback(() => {
    if (!workspaceId || !current()) return;
    refreshDocuments();
    void cache.invalidateQueries({ queryKey: ['reader-document', workspaceId] });
    void cache.invalidateQueries({ queryKey: categoriesKey });
    void cache.invalidateQueries({ queryKey: QUERY_KEYS.documents(workspaceId, true) });
    window.dispatchEvent(new CustomEvent(WORKSPACE_DATA_CHANGED_EVENT, { detail: { workspaceId, domains: ['documents', 'categories'] } }));
  }, [workspaceId, current, refreshDocuments, cache, categoriesKey]);
  useEffect(() => {
    const changed = (event: Event) => {
      const detail = (event as CustomEvent<{ workspaceId?: string }>).detail;
      if (detail?.workspaceId === workspaceId) void cache.invalidateQueries({ queryKey: categoriesKey });
    };
    window.addEventListener(WORKSPACE_DATA_CHANGED_EVENT, changed);
    return () => window.removeEventListener(WORKSPACE_DATA_CHANGED_EVENT, changed);
  }, [workspaceId, cache, categoriesKey]);
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    if (params.get('sourceAction') === 'add') { setModal({ kind: 'add' }); params.delete('sourceAction'); navigate({ pathname: location.pathname, search: params.toString() }, { replace: true }); }
  }, [location.pathname, location.search, navigate]);

  const perform = async (action: () => Promise<void>, close = false) => {
    if (busyRef.current || !current()) return;
    busyRef.current = true; setBusy(true); setError(''); setMessage('');
    try { await action(); if (current()) { refresh(); if (close) setModal(null); } }
    catch (failure) { if (current()) setError(failure instanceof Error ? failure.message : tr('Không thể hoàn tất thao tác.', 'Could not complete the action.')); }
    finally { busyRef.current = false; if (current()) { setBusy(false); setQueue([]); } }
  };
  const edit = (next: Modal) => { setError(''); setName(next?.kind === 'category' ? next.category.name : next?.kind === 'rename' ? next.document.name : ''); setDescription(next?.kind === 'category' ? next.category.description || '' : ''); setModal(next); };
  const menuCloseFocus = (event: Event) => {
    const pending = pendingMenuOverlay.current;
    pendingMenuOverlay.current = null;
    if (pending) {
      // Finish the menu focus scope before mounting the next portalled surface.
      event.preventDefault();
      if ('modal' in pending) edit(pending.modal);
      else { setError(''); setConfirm(pending.confirm); }
    } else if (document.querySelector('.source-library-dialog')) event.preventDefault();
  };
  const download = async (doc: Document) => {
    const result = await apiClient.downloadDocumentBlob(doc.id);
    if (!current()) return;
    if (!result.blob.size) throw new Error(tr('Tệp tải về rỗng.', 'Downloaded file is empty.'));
    const url = URL.createObjectURL(result.blob);
    const a = document.createElement('a'); a.href = url; a.download = result.filename || doc.name; document.body.append(a); a.click(); a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    setHistory(previous => [{ name: a.download, at: new Date().toISOString() }, ...previous].slice(0, 50));
  };
  const classify = async (rows: Document[]) => {
    let failed = 0;
    for (const doc of rows) {
      if (!current()) break;
      setQueue([tr('AI phân loại', 'AI categorization'), doc.name]);
      try { await apiClient.categorizeDocument(doc.id); } catch { failed++; }
    }
    if (current()) setMessage(`${tr('Đã gửi phân loại', 'Categorization submitted')}: ${rows.length - failed}/${rows.length}${failed ? ` · ${tr('Lỗi', 'Failed')}: ${failed}` : ''}`);
    if (failed) throw new Error(tr('Một số nguồn chưa phân loại được. Các nguồn còn lại được giữ nguyên.', 'Some sources could not be categorized. Other sources are unchanged.'));
  };
  const added = async (doc: Document) => {
    if (!current()) return;
    refreshDocuments();
    if (importCategory) await apiClient.setDocumentCategory(doc.id, importCategory);
    else if (autoLabel) await apiClient.categorizeDocument(doc.id);
  };
  const upload = (files: File[]) => perform(async () => {
    if (!canWrite || !workspaceId) return;
    const failures: string[] = [];
    for (const file of files) {
      if (!current()) break;
      const valid = validateFile(file);
      if (!file.size) { failures.push(`${file.name}: ${tr('tệp rỗng', 'empty file')}`); continue; }
      if (valid.valid === false) { failures.push(`${file.name}: ${valid.code}`); continue; }
      setQueue([tr('Đang tải lên', 'Uploading'), file.name]);
      try { const doc = await apiClient.uploadDocument(workspaceId, file); await added(doc); }
      catch (failure) { failures.push(`${file.name}: ${failure instanceof Error ? failure.message : 'Error'}`); }
    }
    if (current()) { refresh(); setMessage(tr('Đã hoàn tất lượt tải tệp. Đang xử lý nền.', 'Upload batch finished. Background processing continues.')); }
    if (failures.length) throw new Error(failures.join('\n'));
    if (current()) setModal(null);
  });
  const importSource = () => perform(async () => {
    if (!canWrite || !workspaceId) return;
    if (inputMode === 'text') {
      if (sourceText.trim().length < 40) throw new Error(tr('Nội dung cần ít nhất 40 ký tự.', 'Content needs at least 40 characters.'));
      const title = name.trim() || tr('Ghi chú học liệu', 'Study note');
      const filename = Array.from(title).map(char => char.charCodeAt(0) < 32 ? '-' : char).join('').replace(/[<>:"/\\|?*]/g, '-').slice(0, 80);
      await added(await apiClient.uploadDocument(workspaceId, new File([`# ${title}\n\n${sourceText.trim()}\n`], `${filename}.md`, { type: 'text/markdown' })));
    } else {
      const urls = sourceText.split(/\r?\n/).map(value => value.trim()).filter(Boolean);
      if (!urls.length) return;
      for (const value of urls) {
        const parsed = new URL(value);
        if (!['https:', 'http:'].includes(parsed.protocol) || /\.(mp4|webm|mov|mkv|avi|mpeg|mpg|3gp|3g2|mp3|wav|ogg|flac|m4a|aac|opus)$/i.test(parsed.pathname)) throw new Error(tr('Chỉ nhận URL web hoặc transcript YouTube. Audio cần tải tệp.', 'Use web URLs or YouTube transcripts. Upload audio as a file.'));
      }
      for (const url of urls) {
        if (!current()) break;
        setQueue([tr('Đang nhập nguồn', 'Importing source'), url]);
        await added(await apiClient.uploadDocumentFromUrl(workspaceId, { url, title: urls.length === 1 ? name.trim() || undefined : undefined, sourceType: isYoutubeUrl(url) ? 'youtube' : 'web' }));
      }
    }
    if (current()) { setSourceText(''); setName(''); }
  }, true);
  const confirmDelete = () => perform(async () => {
    if (!canWrite || !confirm) return;
    if (confirm.category) { await apiClient.deleteCategory(confirm.category.id); if (current()) setConfirm(null); return; }
    const failures: string[] = [];
    const removed = new Set<string>();
    for (const id of confirm.ids) {
      if (!current()) break;
      setQueue([tr('Đang xóa', 'Deleting'), allDocs.find(doc => doc.id === id)?.name || id]);
      try { await apiClient.deleteDocument(id); removed.add(id); } catch { failures.push(id); }
    }
    if (current()) {
      for (const key of [false, true]) cache.setQueryData<Document[]>(QUERY_KEYS.documents(workspaceId!, key), previous => previous?.filter(doc => !removed.has(doc.id)));
      setSelected(previous => new Set([...previous].filter(id => !removed.has(id))));
      setSelection({ kind: 'selected', ids: readyIds.filter(id => sourceSelected.has(id) && !removed.has(id)) });
      for (const id of removed) workspace.closeReaderTab(id);
      setConfirm(failures.length ? { ids: failures } : null);
      setMessage(`${tr('Đã xóa', 'Deleted')}: ${removed.size}/${confirm.ids.length}`);
    }
    if (failures.length) throw new Error(tr('Một số tệp xóa thất bại. Chỉ các tệp thất bại còn trong xác nhận.', 'Some deletes failed. Only failed files remain in the confirmation.'));
  });
  const pickGroup = (ids: string[]) => {
    if (batch) setSelected(previous => { const next = new Set(previous); const remove = ids.length > 0 && ids.every(id => next.has(id)); for (const id of ids) { if (remove) next.delete(id); else next.add(id); } return next; });
    else setSelection(selectSourceGroup(selection, ids, readyIds));
  };
  const checkedGroup = (ids: string[]) => {
    const allowed = batch ? ids : ids.filter(id => readyIds.includes(id));
    const set = batch ? selected : sourceSelected;
    const count = allowed.filter(id => set.has(id)).length;
    return { checked: allowed.length > 0 && count === allowed.length, mixed: count > 0 && count < allowed.length, disabled: !allowed.length || busy };
  };
  const statusText = (doc: Document) => {
    const labels = { enriched: tr('Đã làm giàu', 'Enriched'), enriching: tr('Đang làm giàu', 'Enriching'), ready: tr('Sẵn sàng', 'Ready'), processing: tr('Đang xử lý', 'Processing'), failed: doc.status === 'READY_BASIC' ? tr('Làm giàu lỗi', 'Enrichment failed') : tr('Lỗi', 'Failed'), archived: tr('Lưu trữ', 'Archived'), queued: tr('Chờ xử lý', 'Queued') };
    return labels[sourceStatus(doc)];
  };
  const renderDocument = (doc: Document) => {
    const Icon = doc.mimeType.startsWith('image/') ? FileImage : /csv|xlsx/.test(doc.name) ? FileSpreadsheet : FileText;
    const usable = isSourceReady(doc) && !archived;
    const reprocessable = !doc.mimeType.startsWith('video/') && !/\.(mp4|webm|mov|mkv|avi|mpeg|mpg|3gp|3g2)$/i.test(doc.name);
    return <div key={doc.id} className="source-row library-source-row" data-source-id={doc.id}>
      <button type="button" className="source-document" onClick={() => { openDocument(doc); onOpen?.(); }} title={`${doc.name}\n${formatBytes(doc.size)} · ${doc.chunkCount || 0} chunks`}><Icon size={17} /><span><span className="source-name">{doc.name}</span><span className="source-state" data-source-status={sourceStatus(doc)} title={doc.processingStep}>{sourceBusy(doc) ? <Loader2 size={10} className="animate-spin" /> : <i data-ready={usable} />}{statusText(doc)}{sourceBusy(doc) && typeof doc.processingProgress === 'number' ? ` · ${doc.processingProgress}%` : ''}</span></span></button>
      <DropdownMenu modal={false}><DropdownMenuTrigger asChild><button type="button" className="workspace-icon-button source-item-menu" data-source-menu={doc.id} disabled={busy} title={tr('Thao tác nguồn', 'Source actions')} aria-label={`${tr('Thao tác nguồn', 'Source actions')}: ${doc.name}`}><MoreHorizontal size={16} /></button></DropdownMenuTrigger>
        <DropdownMenuContent align="start" side="right" collisionPadding={8} className="w-52" data-source-actions onCloseAutoFocus={menuCloseFocus}>
          <DropdownMenuSub><DropdownMenuSubTrigger disabled={!canWrite || archived}><Tag size={15} className="mr-2" />{tr('Chuyển đến', 'Move to')}</DropdownMenuSubTrigger><DropdownMenuSubContent className="max-h-72 overflow-y-auto" data-source-label-options>
            {[{ id: '', name: tr('Nguồn chưa gắn nhãn', 'Unlabelled sources') }, ...cats].map(cat => <DropdownMenuItem key={cat.id} onSelect={() => void perform(() => apiClient.setDocumentCategory(doc.id, cat.id || null))}><span className="mr-2 w-4">{(doc.categoryId || '') === cat.id && <Check size={14} />}</span>{cat.name}</DropdownMenuItem>)}
          </DropdownMenuSubContent></DropdownMenuSub>
          <DropdownMenuItem disabled={!canWrite} onSelect={() => { pendingMenuOverlay.current = { modal: { kind: 'rename', document: doc } }; }}><Pencil size={15} className="mr-2" />{tr('Đổi tên nguồn', 'Rename source')}</DropdownMenuItem>
          <DropdownMenuItem onSelect={() => void perform(() => download(doc))}><Download size={15} className="mr-2" />{tr('Tải về', 'Download')}</DropdownMenuItem>
          <DropdownMenuItem disabled={!canWrite || !usable} onSelect={() => void perform(() => classify([doc]))}><Sparkles size={15} className="mr-2" />{tr('AI phân loại', 'Categorize with AI')}</DropdownMenuItem>
          <DropdownMenuItem disabled={!canWrite || sourceBusy(doc) || !reprocessable || archived} onSelect={() => void perform(async () => { await apiClient.reindexDocument(doc.id); })}><RefreshCw size={15} className="mr-2" />{tr('Xử lý lại', 'Reprocess')}</DropdownMenuItem>
          <DropdownMenuItem disabled={!canWrite || doc.status !== 'READY_BASIC' || sourceBusy(doc) || archived} onSelect={() => void perform(async () => { await apiClient.retryDocumentEnrichment(doc.id); })}><Sparkles size={15} className="mr-2" />{tr('Thử lại làm giàu', 'Retry enrichment')}</DropdownMenuItem>
          <DropdownMenuItem disabled={!canWrite || sourceBusy(doc)} onSelect={() => void perform(async () => { if (archived) await apiClient.restoreDocument(doc.id); else await apiClient.archiveDocument(doc.id); })}><Archive size={15} className="mr-2" />{archived ? tr('Khôi phục', 'Restore') : tr('Lưu trữ', 'Archive')}</DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem disabled={!canWrite} className="text-destructive focus:text-destructive" onSelect={() => { pendingMenuOverlay.current = { confirm: { ids: [doc.id] } }; }}><Trash2 size={15} className="mr-2" />{tr('Xóa nguồn', 'Delete source')}</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <SourceCheckbox checked={batch ? selected.has(doc.id) : usable && sourceSelected.has(doc.id)} disabled={busy || (!batch && !usable)} aria-label={`${batch ? tr('Chọn xóa', 'Select for deletion') : tr('Chọn nguồn', 'Select source')}: ${doc.name}`} onChange={() => { if (batch) pickGroup([doc.id]); else setSelection(toggleSource(selection, doc.id, readyIds)); }} />
    </div>;
  };
  const summary = modal?.kind === 'summary' ? cats.find(cat => cat.id === modal.category.id) || modal.category : null;
  const processing = documents.filter(sourceBusy);
  const progressRows = documents.filter(doc => sourceBusy(doc) || progressIds.has(doc.id));
  return <section className="source-library source-explorer" data-source-library data-source-view={archived ? 'archived' : 'active'} aria-label={tr('Học liệu trong workspace', 'Workspace study materials')} onDragOver={event => { if (canWrite && !busy) event.preventDefault(); }} onDrop={event => { event.preventDefault(); if (canWrite && !busy && event.dataTransfer.files.length) void upload(Array.from(event.dataTransfer.files)); }}>
    <header className="source-section-heading" ref={popoverAnchor}><h2>{tr('HỌC LIỆU', 'SOURCES')} <span>{allDocs.length}</span></h2><div className="flex items-center gap-1">
      <button type="button" className="workspace-icon-button" onClick={refresh} disabled={busy} title={tr('Làm mới', 'Refresh')} aria-label={tr('Làm mới học liệu', 'Refresh materials')}><RefreshCw size={14} /></button>
      <button type="button" data-add-source className="workspace-icon-button" disabled={!canWrite || busy} onClick={() => edit({ kind: 'add' })} title={tr('Thêm học liệu', 'Add sources')} aria-label={tr('Thêm học liệu', 'Add sources')}><Plus size={17} /></button>
    </div></header>
    <label className="source-search"><Search size={14} /><input value={query} onChange={event => setQuery(event.target.value)} placeholder={tr('Tìm học liệu…', 'Find sources…')} aria-label={tr('Tìm học liệu', 'Find sources')} /></label>
    <div className="source-library-toolbar">
      <DropdownMenu modal={false}><DropdownMenuTrigger asChild><button type="button" className="workspace-icon-button" data-source-organize aria-label={tr('Sắp xếp học liệu', 'Organize sources')} title={tr('Sắp xếp học liệu', 'Organize sources')}><Tag size={16} /></button></DropdownMenuTrigger><DropdownMenuContent align="start" className="w-56" data-source-organize-menu onCloseAutoFocus={menuCloseFocus}>
        <DropdownMenuItem disabled={!canWrite || busy} onSelect={() => { pendingMenuOverlay.current = { modal: { kind: 'create' } }; }}><Plus size={15} className="mr-2" />{tr('Thêm nhãn mới', 'New label')}</DropdownMenuItem>
        <DropdownMenuItem disabled={!canWrite || busy || !allDocs.some(isSourceReady)} onSelect={() => void perform(() => classify(allDocs.filter(isSourceReady)))}><Sparkles size={15} className="mr-2" />{tr('AI phân loại nguồn', 'Organize with AI')}</DropdownMenuItem>
      </DropdownMenuContent></DropdownMenu>
      <DropdownMenu modal={false}><DropdownMenuTrigger asChild><button type="button" className="workspace-icon-button" data-source-filter aria-label={tr('Lọc học liệu', 'Filter sources')} title={tr('Lọc học liệu', 'Filter sources')} data-active={unlabelledOnly || archived || !grouped}><ListFilter size={16} /></button></DropdownMenuTrigger><DropdownMenuContent align="start" className="w-56" data-source-filter-menu>
        <DropdownMenuRadioGroup value={unlabelledOnly ? 'unlabelled' : 'all'} onValueChange={value => setUnlabelledOnly(value === 'unlabelled')}>
          <DropdownMenuRadioItem value="all">{tr('Tất cả các nguồn', 'All sources')}</DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="unlabelled">{tr('Nguồn chưa gắn nhãn', 'Unlabelled sources')}</DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuCheckboxItem checked={!grouped} onCheckedChange={value => setGrouped(!value)}>{tr('Chế độ xem danh sách', 'List view')}</DropdownMenuCheckboxItem>
        <DropdownMenuCheckboxItem checked={archived} onCheckedChange={value => { setArchived(value); setBatch(false); setSelected(new Set()); }}>{tr('Nguồn lưu trữ', 'Archived sources')}</DropdownMenuCheckboxItem>
      </DropdownMenuContent></DropdownMenu>
      <DropdownMenu><DropdownMenuTrigger asChild><button type="button" className="workspace-icon-button" aria-label={tr('Thứ tự nguồn', 'Source order')} title={tr('Thứ tự nguồn', 'Source order')}><ArrowDownUp size={16} /></button></DropdownMenuTrigger><DropdownMenuContent align="start"><DropdownMenuRadioGroup value={sort} onValueChange={value => { if (value === 'date' || value === 'name' || value === 'status' || value === 'size') setSort(value); }}>{[['date', tr('Mới nhất', 'Newest')], ['name', tr('Tên', 'Name')], ['status', tr('Trạng thái', 'Status')], ['size', tr('Kích thước lớn nhất', 'Largest first')]].map(([id, label]) => <DropdownMenuRadioItem key={id} value={id}>{label}</DropdownMenuRadioItem>)}</DropdownMenuRadioGroup></DropdownMenuContent></DropdownMenu>
      <button type="button" data-source-batch-toggle className="workspace-icon-button" disabled={!canWrite || busy} aria-pressed={batch} onClick={() => { setBatch(previous => !previous); setSelected(new Set()); }} title={tr('Chọn xóa hàng loạt', 'Bulk delete selection')} aria-label={tr('Chọn xóa hàng loạt', 'Bulk delete selection')}><Trash2 size={15} /></button>
      <label className="source-select-all" title={batch ? tr('Chọn tất cả để xóa', 'Select all for deletion') : tr('Chọn tất cả nguồn', 'Select all sources')}><SourceCheckbox {...checkedGroup(filtered.map(doc => doc.id))} aria-label={batch ? tr('Chọn tất cả để xóa', 'Select all for deletion') : tr('Chọn tất cả nguồn', 'Select all sources')} onChange={() => { if (!batch && filtered.length === documents.length && !query && !unlabelledOnly) setSelection(selection.kind === 'all' ? { kind: 'selected', ids: [] } : { kind: 'all' }); else pickGroup(filtered.map(doc => doc.id)); }} /></label>
    </div>
    {batch && <div className="source-batch-toolbar"><span>{selectedRows.length} {tr('đã chọn', 'selected')}</span><button type="button" data-source-bulk-delete disabled={!canWrite || busy || !selectedRows.length} title={tr('Xóa đã chọn', 'Delete selected')} aria-label={tr('Xóa đã chọn', 'Delete selected')} onClick={() => setConfirm({ ids: selectedRows.map(doc => doc.id) })}><Trash2 size={14} /></button><button type="button" onClick={() => { setBatch(false); setSelected(new Set()); }} disabled={busy} title={tr('Hủy chọn', 'Cancel selection')} aria-label={tr('Hủy chọn', 'Cancel selection')}><X size={15} /></button></div>}
    {(archived || unlabelledOnly) && <div className="source-filter-caption">{archived ? tr('Nguồn lưu trữ', 'Archived sources') : tr('Nguồn chưa gắn nhãn', 'Unlabelled sources')}</div>}
    {(documentsLoading || categories.isLoading || (archived && archivedDocs.isLoading)) && <div role="status" className="source-empty"><Loader2 size={18} className="animate-spin" /></div>}
    {(documentsError || categories.isError || (archived && archivedDocs.isError)) && <button type="button" className="source-empty" onClick={refresh}>{tr('Không tải được. Thử lại', 'Could not load. Retry')}</button>}
    {error && <p role="alert" className="source-library-error">{error}</p>}
    {message && <p role="status" className="source-library-message">{message}</p>}
    {busy && <div role="status" className="source-library-message"><Loader2 size={13} className="animate-spin" />{queue.join(' · ') || tr('Đang xử lý…', 'Working…')}</div>}
    <div className="source-list library-list">
      {grouped ? <>{displayedCats.map(({ category, documents: rows }) => <div className="source-label-group" key={category.id}>
        <div className="source-label-row" data-source-category={category.id}>
          <button type="button" className="source-label-toggle" aria-expanded={expanded.has(category.id) || Boolean(query.trim())} onClick={() => setExpanded(previous => { const next = new Set(previous); if (next.has(category.id)) next.delete(category.id); else next.add(category.id); return next; })} title={category.name}><ChevronRight size={15} className={expanded.has(category.id) || query.trim() ? 'rotate-90' : ''} />{category.icon && <span>{category.icon}</span>}<span>{category.name}</span><small>{rows.length}</small></button>
          <DropdownMenu modal={false}><DropdownMenuTrigger asChild><button className="workspace-icon-button source-item-menu" type="button" data-category-menu={category.id} title={tr('Thao tác nhãn', 'Label actions')} aria-label={`${tr('Thao tác nhãn', 'Label actions')}: ${category.name}`} disabled={busy}><MoreHorizontal size={16} /></button></DropdownMenuTrigger><DropdownMenuContent side="right" align="start" className="w-56" data-category-actions onCloseAutoFocus={menuCloseFocus}>
            <DropdownMenuItem disabled={!canWrite} onSelect={() => { pendingMenuOverlay.current = { modal: { kind: 'category', category } }; }}><Pencil size={15} className="mr-2" />{tr('Đổi tên', 'Rename')}</DropdownMenuItem>
            <DropdownMenuItem onSelect={() => { pendingMenuOverlay.current = { modal: { kind: 'summary', category } }; }}><FileText size={15} className="mr-2" />{tr('Xem tóm tắt danh mục', 'Category summary')}</DropdownMenuItem>
            <DropdownMenuSub><DropdownMenuSubTrigger disabled={!canWrite}><Smile size={15} className="mr-2" />{tr('Biểu tượng', 'Icon')}</DropdownMenuSubTrigger><DropdownMenuSubContent>{['📚', '🏷️', '💡', '🧠', '📊', ''].map(icon => <DropdownMenuItem key={icon} onSelect={() => void perform(async () => { await apiClient.updateCategory(category.id, { icon }); })}>{icon || tr('Bỏ biểu tượng', 'Remove icon')}</DropdownMenuItem>)}</DropdownMenuSubContent></DropdownMenuSub>
            <DropdownMenuSeparator /><DropdownMenuItem disabled={!canWrite} className="text-destructive focus:text-destructive" onSelect={() => { pendingMenuOverlay.current = { confirm: { ids: [], category } }; }}><Trash2 size={15} className="mr-2" />{tr('Xóa nhãn', 'Delete label')}</DropdownMenuItem>
          </DropdownMenuContent></DropdownMenu>
          <SourceCheckbox {...checkedGroup(rows.map(doc => doc.id))} aria-label={`${batch ? tr('Chọn nhóm để xóa', 'Select group for deletion') : tr('Chọn nhãn', 'Select label')}: ${category.name}`} onChange={() => pickGroup(rows.map(doc => doc.id))} />
        </div>
        {(expanded.has(category.id) || Boolean(query.trim())) && <div className="source-label-children">{rows.map(renderDocument)}{!rows.length && <p className="source-library-message">{tr('Chưa có nguồn', 'No sources')}</p>}</div>}
      </div>)}{groups.unlabelled.map(renderDocument)}</> : filtered.map(renderDocument)}
      {!filtered.length && !displayedCats.length && !documentsLoading && <p className="source-empty">{query ? tr('Không có kết quả.', 'No results.') : tr('Chưa có học liệu.', 'No sources yet.')}</p>}
    </div>
    <div className="source-library-footer"><Popover><PopoverTrigger asChild><button type="button" className="workspace-icon-button" title={tr('Lịch sử tải về', 'Download history')} aria-label={tr('Lịch sử tải về', 'Download history')}><Download size={15} /></button></PopoverTrigger><PopoverContent className="source-history" align="start" collisionPadding={12}><h3>{tr('Lịch sử tải về', 'Download history')}</h3>{history.length ? <ul>{history.map((row, index) => <li key={index}><FileText size={15} /><div><span>{row.name}</span><time dateTime={row.at}>{new Date(row.at).toLocaleTimeString()}</time></div></li>)}</ul> : <p>{tr('Chưa có lượt tải trong phiên này.', 'No downloads in this session.')}</p>}</PopoverContent></Popover><button type="button" className="source-progress-trigger" data-source-processing onClick={() => { setProgressIds(new Set(processing.map(doc => doc.id))); edit({ kind: 'progress' }); }}><span>{processing.length} {tr('đang xử lý', 'processing')}</span><ChevronRight size={12} /></button></div>
    <Popover open={Boolean(modal)} onOpenChange={open => { if (!open && !busy) setModal(null); }}><PopoverAnchor virtualRef={popoverAnchor} /><PopoverContent side={mobile ? 'bottom' : 'right'} align="start" sideOffset={12} collisionPadding={12} className="source-library-dialog source-library-popover" aria-labelledby="source-popover-title" onEscapeKeyDown={event => { if (busy) event.preventDefault(); }} onInteractOutside={event => { if (busy) event.preventDefault(); }}>
      <div className="source-popover-heading"><h2 id="source-popover-title">{modal?.kind === 'add' ? tr('Thêm học liệu', 'Add sources') : modal?.kind === 'progress' ? tr('Tiến trình xử lý', 'Processing progress') : modal?.kind === 'summary' ? summary?.name : modal?.kind === 'rename' ? tr('Đổi tên nguồn', 'Rename source') : modal?.kind === 'category' ? tr('Đổi tên nhãn', 'Rename label') : tr('Thêm nhãn mới', 'New label')}</h2><button type="button" disabled={busy} onClick={() => setModal(null)} aria-label={tr('Đóng', 'Close')} title={tr('Đóng', 'Close')}><X size={15} /></button></div>
      {error && <p role="alert" className="text-sm text-destructive whitespace-pre-wrap">{error}</p>}
      {modal?.kind === 'progress' ? <div className="source-progress-list" data-source-progress-list>{progressRows.length ? progressRows.map(doc => <div className="source-progress-row" key={doc.id} data-progress-id={doc.id}><button type="button" onClick={() => { openDocument(doc); setModal(null); onOpen?.(); }} title={doc.name}><FileText size={15} /><span>{doc.name}</span></button><div><small>{statusText(doc)}</small><small>{sourceProgress(doc) === undefined ? tr('Chưa có số liệu', 'No progress reported') : `${sourceProgress(doc)}%`}</small></div><progress max={100} value={sourceProgress(doc)} aria-label={`${tr('Tiến trình', 'Progress')}: ${doc.name}`} /><small className="source-processing-step">{doc.processingStep}</small></div>) : <p className="source-library-message">{tr('Không có tệp đang xử lý.', 'No files are processing.')}</p>}{documentsError && <p role="alert">{tr('Chưa cập nhật được tiến trình.', 'Progress could not be refreshed.')}</p>}</div> : modal?.kind === 'summary' && summary ? <><article className="source-summary prose prose-sm dark:prose-invert" data-category-summary><ReactMarkdown remarkPlugins={[remarkGfm]}>{summary.contentSummary || tr('Danh mục chưa có tóm tắt.', 'No category summary yet.')}</ReactMarkdown></article>{summary.description && <p className="text-xs text-muted-foreground">{summary.description}</p>}<button type="button" disabled={!canWrite || busy} onClick={() => void perform(async () => { const result = await apiClient.refreshCategorySummary(summary.id); if (current()) cache.setQueryData<Category[]>(categoriesKey, previous => previous?.map(cat => cat.id === summary.id ? { ...cat, contentSummary: result.summary } : cat)); })}><Sparkles size={15} />{busy ? tr('Đang tạo…', 'Generating…') : tr('Cập nhật tóm tắt AI', 'Refresh AI summary')}</button></> : modal?.kind === 'add' ? <>
        <div className="source-import-tabs" role="group" aria-label={tr('Loại nguồn', 'Source type')}>{(['file', 'url', 'text'] as const).map(mode => <button type="button" key={mode} aria-pressed={inputMode === mode} disabled={busy} onClick={() => { setInputMode(mode); setSourceText(''); }}>{mode === 'file' ? tr('Tệp', 'Files') : mode === 'url' ? 'URL / YouTube' : tr('Văn bản', 'Text')}</button>)}</div>
        {inputMode === 'file' ? <><input ref={fileInput} type="file" multiple accept={FILE_INPUT_ACCEPT} hidden data-library-upload onChange={event => { const files = Array.from(event.target.files || []); event.target.value = ''; if (files.length) void upload(files); }} /><button type="button" className="source-upload-button" data-source-dropzone data-dragging={dragging} disabled={busy || !canWrite} onDragOver={event => { event.preventDefault(); event.stopPropagation(); if (!busy && canWrite) { event.dataTransfer.dropEffect = 'copy'; setDragging(true); } }} onDragLeave={() => setDragging(false)} onDrop={event => { event.preventDefault(); event.stopPropagation(); setDragging(false); if (canWrite && !busy && event.dataTransfer.files.length) void upload(Array.from(event.dataTransfer.files)); }} onClick={() => fileInput.current?.click()}><Upload size={25} /><span>{tr('Chọn tệp tải lên', 'Choose files')}</span><small>{tr('Kéo và thả tệp vào đây', 'Drop files here')}</small></button></> : <><label>{tr('Tiêu đề', 'Title')}<input value={name} onChange={event => setName(event.target.value)} maxLength={255} disabled={busy} /></label><label>{inputMode === 'url' ? tr('Mỗi dòng một liên kết', 'One URL per line') : tr('Nội dung', 'Content')}<textarea value={sourceText} onChange={event => setSourceText(event.target.value)} disabled={busy} rows={6} /></label></>}
        <div><p className="mb-2 text-xs">{tr('Nhãn đích', 'Destination label')}</p><Select value={importCategory || '__auto__'} disabled={busy} onValueChange={value => setImportCategory(value === '__auto__' ? null : value)}><SelectTrigger aria-label={tr('Nhãn đích', 'Destination label')}><SelectValue /></SelectTrigger><SelectContent><SelectItem value="__auto__">{tr('Tự phân loại / Chưa gắn nhãn', 'Auto / Unlabelled')}</SelectItem>{cats.map(cat => <SelectItem key={cat.id} value={cat.id}>{cat.name}</SelectItem>)}</SelectContent></Select></div>
        {!importCategory && <label className="source-import-checkbox"><input type="checkbox" checked={autoLabel} disabled={busy} onChange={event => setAutoLabel(event.target.checked)} />{tr('AI tự phân loại sau khi tải', 'Categorize with AI after upload')}</label>}
        {busy && <p role="status">{queue.join(' · ') || tr('Đang xử lý…', 'Working…')}</p>}{inputMode !== 'file' && <button type="button" disabled={busy || !canWrite || !sourceText.trim()} onClick={importSource}>{tr('Thêm nguồn', 'Add sources')}</button>}
      </> : <form onSubmit={event => { event.preventDefault(); if (!canWrite || !name.trim()) return; void perform(async () => {
        if (modal?.kind === 'create') await apiClient.createCategory(workspaceId!, { name: name.trim(), description: description.trim() || undefined });
        if (modal?.kind === 'category') await apiClient.updateCategory(modal.category.id, { name: name.trim(), description: description.trim() });
        if (modal?.kind === 'rename') await apiClient.renameDocument(modal.document.id, name.trim());
      }, true); }}><label>{tr('Tên', 'Name')}<input autoFocus value={name} maxLength={255} required disabled={busy} onChange={event => setName(event.target.value)} data-source-name-input /></label>{modal?.kind !== 'rename' && <label>{tr('Mô tả', 'Description')}<textarea value={description} disabled={busy} rows={3} onChange={event => setDescription(event.target.value)} /></label>}<button type="submit" disabled={!canWrite || busy || !name.trim()} data-source-save>{busy ? tr('Đang lưu…', 'Saving…') : tr('Lưu', 'Save')}</button></form>}
    </PopoverContent></Popover>
    <Popover open={Boolean(confirm)} onOpenChange={open => { if (!open && !busy) setConfirm(null); }}><PopoverAnchor virtualRef={popoverAnchor} /><PopoverContent side={mobile ? 'bottom' : 'right'} align="start" sideOffset={12} collisionPadding={12} className="source-library-dialog source-library-popover" aria-labelledby="source-confirm-title" aria-describedby="source-confirm-description" onEscapeKeyDown={event => { if (busy) event.preventDefault(); }} onInteractOutside={event => { if (busy) event.preventDefault(); }}><h2 id="source-confirm-title">{confirm?.category ? tr('Xóa nhãn?', 'Delete label?') : `${tr('Xóa nguồn đã chọn', 'Delete selected sources')} (${confirm?.ids.length || 0})?`}</h2><p id="source-confirm-description" className="text-sm text-muted-foreground">{confirm?.category ? tr('Các tài liệu vẫn được giữ và trở thành chưa gắn nhãn.', 'Documents are kept and become unlabelled.') : tr('Xóa vĩnh viễn các nguồn này và dữ liệu chỉ mục của chúng. Không thể hoàn tác.', 'Permanently delete these sources and their indexes. This cannot be undone.')}</p>
      {!confirm?.category && <ul className="source-delete-list">{confirm?.ids.map(id => <li key={id}>{allDocs.find(doc => doc.id === id)?.name || id}</li>)}</ul>}
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}<div className="flex justify-end gap-2"><button type="button" disabled={busy} onClick={() => setConfirm(null)}>{tr('Hủy', 'Cancel')}</button><button type="button" className="source-confirm-delete" data-confirm-source-delete disabled={!canWrite || busy} onClick={confirmDelete}>{busy ? tr('Đang xóa…', 'Deleting…') : tr('Xóa', 'Delete')}</button></div>
    </PopoverContent></Popover>
  </section>;
}
