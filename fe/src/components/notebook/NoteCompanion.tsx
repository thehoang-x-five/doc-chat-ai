// Interaction design inspired by DeepTutor NoteCompanion.tsx (Apache-2.0).
// Uses TheDocAI's persisted notebook assistant and shared Chat stream transport.
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type MutableRefObject } from 'react';
import { AlignLeft, ArrowDownToLine, ArrowUp, Check, Copy, FilePenLine, FileText, FolderOpen, ImagePlus, Lightbulb, ListPlus, Loader2, MessageSquare, MessageSquarePlus, MoreHorizontal, PenLine, RefreshCw, RotateCcw, ShieldCheck, SlidersHorizontal, Sparkles, Square, Trash2, X } from 'lucide-react';
import { useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient, ApiRequestError, type NotebookAssistantHistory, type NotebookAssistantMessage } from '@/lib/api';
import { notebookAssistantNeedsConfirmation, notebookAssistantPageHash, notebookAssistantScope } from '@/lib/notebookAssistant';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { getDisplayModels, getModelDisplayName } from '@/lib/modelDisplay';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { MessageContent } from '@/components/chat/MessageContent';
import { DocumentExportMenu, DocumentFileLinks } from '@/components/chat/DocumentExportMenu';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import { NoteStudyTasks } from './NoteStudyTasks';
import { editableImageAttachment } from '@/lib/surfaceCapabilities';
import { GeneratedFilesPanel } from '@/components/chat/GeneratedFilesPanel';
import { fileAnswerAvailable } from '@/lib/generatedFiles';
import { NoteEditProposals } from './NoteEditProposals';
import type { NoteThread } from '@/lib/notebookEdits';

type Props = { markdown: string; selection: string; onInsert: (text: string) => void; onClose: () => void; disabled: boolean; pageKey: string;
  savedMarkdown?: string; onPageApplied?: (before: string, after: string) => void; onPageApplying?: (busy: boolean) => void };
type SessionIdentity = { workspaceId: string | null; principal: string; language: 'vi' | 'en'; generation: number; scope: string; scopeRef: MutableRefObject<string> };
type ThreadControls = { threadId?: string; threads: NoteThread[]; threadsError: boolean; threadsBusy: boolean; hasMoreThreads: boolean;
  onMoreThreads: () => void; onRetryThreads: () => void; onThread: (id: string) => void; onCreateThread: () => void;
  modelValue: string; onModelChange: (value: string) => void; outputLanguageValue: 'vi' | 'en'; onOutputLanguageChange: (value: 'vi' | 'en') => void };
type Operation = { controller: AbortController; cancelled?: boolean };
type Pending = { question: string; content: string; model?: string; provider?: string };
type Source = { snapshot?: string; pageHash?: string };

export function NoteCompanion(props: Props) {
  const { workspaceId } = useWorkspace();
  const { user } = useAuth();
  const { language } = useI18n();
  const generation = sessionGeneration();
  const scope = notebookAssistantScope(user?.id || '', generation, workspaceId || '', props.pageKey);
  const scopeRef = useRef(scope); scopeRef.current = scope;
  return <NoteCompanionPage key={scope} {...props} workspaceId={workspaceId} principal={user?.id || ''} language={language} generation={generation} scope={scope} scopeRef={scopeRef} />;
}

function NoteCompanionPage(props: Props & SessionIdentity) {
  const { workspaceId, pageKey, principal, generation, scope, scopeRef, language } = props;
  const [threadId, setThreadId] = useState<string>();
  const [modelValue, onModelChange] = useState('auto');
  const [outputLanguageValue, onOutputLanguageChange] = useState<'vi' | 'en'>(language);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState('');
  const alive = useRef(true);
  const creation = useRef<{ key: string; controller: AbortController } | null>(null);
  const retryKey = useRef<string | null>(null);
  const query = useInfiniteQuery({ queryKey: ['notebook-threads', scope], initialPageParam: 0,
    queryFn: ({ pageParam, signal }) => apiClient.listNotebookThreads(pageKey, workspaceId!, pageParam, signal),
    getNextPageParam: last => last.next_offset ?? undefined,
    enabled: Boolean(principal && workspaceId && pageKey.startsWith('note-')), retry: false });
  const current = () => alive.current && scopeRef.current === scope && isCurrentSession(generation);
  useEffect(() => { alive.current = true; return () => { alive.current = false; creation.current?.controller.abort(); }; }, []);
  const create = async () => {
    if (!current() || !workspaceId || creation.current || !pageKey.startsWith('note-')) return;
    const operation = { key: retryKey.current || crypto.randomUUID(), controller: new AbortController() };
    retryKey.current = operation.key; creation.current = operation; setCreating(true); setError('');
    try {
      const row = await apiClient.createNotebookThread(pageKey, workspaceId, operation.key, '', operation.controller.signal);
      if (!current() || operation.controller.signal.aborted) return;
      retryKey.current = null; setThreadId(row.id); void query.refetch();
    } catch (failure) { if (current() && !operation.controller.signal.aborted) setError(failure instanceof Error ? failure.message : String(failure)); }
    finally { if (creation.current === operation) { creation.current = null; if (current()) setCreating(false); } }
  };
  return <><NoteCompanionSession key={`${scope}:${threadId || 'default'}`} {...props} disabled={props.disabled || creating}
    threadId={threadId} threads={query.isError ? [] : query.data?.pages.flatMap(page => page.items) || []}
    threadsError={query.isError} threadsBusy={query.isFetching} hasMoreThreads={Boolean(query.hasNextPage)}
    onMoreThreads={() => void query.fetchNextPage()} onRetryThreads={() => void query.refetch()}
    onThread={id => setThreadId(id === 'default' ? undefined : id)} onCreateThread={() => void create()}
    modelValue={modelValue} onModelChange={onModelChange} outputLanguageValue={outputLanguageValue} onOutputLanguageChange={onOutputLanguageChange} />
    {error && <div role="alert" className="absolute bottom-0 right-0 z-30 max-w-full break-words bg-background p-3 text-xs text-destructive">{error}</div>}</>;
}

function NoteCompanionSession({ markdown, selection, onInsert, onClose, disabled, pageKey, workspaceId, principal, language, generation, scope, scopeRef,
  savedMarkdown, onPageApplied, onPageApplying, threadId, threads, threadsError, threadsBusy, hasMoreThreads, onMoreThreads, onRetryThreads, onThread, onCreateThread,
  modelValue: model, onModelChange: setModel, outputLanguageValue: outputLanguage, onOutputLanguageChange: setOutputLanguage }: Props & SessionIdentity & ThreadControls) {
  const vi = language === 'vi';
  const client = useQueryClient();
  const [threadIntent, setThreadIntent] = useState<string | null>(null);
  const [proposalMessage, setProposalMessage] = useState<NotebookAssistantMessage | null>(null);
  const { documents } = useWorkspace();
  const [sourceIds, setSourceIds] = useState<string[]>([]);
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const availableSources = documents.filter(doc => ['READY', 'READY_BASIC', 'READY_ENRICHED', 'INDEXED'].includes(doc.status));
  const [input, setInput] = useState('');
  const [image, setImage] = useState<ReturnType<typeof editableImageAttachment>>(null);
  const imageInput = useRef<HTMLInputElement>(null);
  const [history, setHistory] = useState<NotebookAssistantHistory | null>(null);
  const [historyReady, setHistoryReady] = useState(false);
  const [pending, setPending] = useState<Pending | null>(null);
  const [busy, setBusy] = useState<'loading' | 'sending' | 'resetting' | 'editing' | null>('loading');
  const [error, setError] = useState('');
  const [progress, setProgress] = useState('');
  const [copied, setCopied] = useState<string | null>(null);
  const [inserted, setInserted] = useState<Set<string>>(() => new Set());
  const [confirmation, setConfirmation] = useState<{ id: string; snapshot: string; changedAgain?: boolean } | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [filesOpen, setFilesOpen] = useState(false);
  const [resetOpen, setResetOpen] = useState(false);
  const [pageHash, setPageHash] = useState<{ snapshot: string; hash: string } | null>(null);
  const owner = useRef<Operation | null>(null);
  const alive = useRef(false);
  const sources = useRef(new Map<string, Source>());
  const scroll = useRef<HTMLDivElement>(null);
  const currentMarkdown = useRef(markdown); currentMarkdown.current = markdown;
  const current = useCallback(() => alive.current && scopeRef.current === scope && isCurrentSession(generation), [generation, scope, scopeRef]);
  const valid = (operation: Operation) => current() && owner.current === operation && !operation.controller.signal.aborted;

  useLayoutEffect(() => {
    alive.current = true;
    return () => { alive.current = false; owner.current?.controller.abort(); owner.current = null; };
  }, []);

  const loadHistory = useCallback(async (notice = '') => {
    if (!current() || owner.current) return;
    if (!workspaceId || !principal) { setBusy(null); return; }
    const operation = { controller: new AbortController() };
    owner.current = operation;
    setBusy('loading'); setHistoryReady(false); setError(notice);
    try {
      const result = await apiClient.getNotebookAssistantHistory(pageKey, workspaceId, operation.controller.signal, threadId);
      if (current() && owner.current === operation && !operation.controller.signal.aborted) {
        setHistory(result); setHistoryReady(true);
        sources.current = new Map(result.messages.map(message => [message.id, sources.current.get(message.id) || { pageHash: message.page_hash }]));
      }
    } catch (failure) {
      if (current() && owner.current === operation && !operation.controller.signal.aborted) {
        if (failure instanceof ApiRequestError && [401, 403, 404].includes(failure.status)) {
          setHistory(null); sources.current.clear(); setInserted(new Set()); setConfirmation(null);
        }
        setError([notice, failure instanceof Error ? failure.message : String(failure)].filter(Boolean).join(' '));
      }
    } finally {
      if (current() && owner.current === operation) { owner.current = null; setBusy(null); }
    }
  }, [current, pageKey, principal, workspaceId, threadId]);
  useEffect(() => { void loadHistory(); }, [loadHistory]);
  useEffect(() => { scroll.current?.scrollTo({ top: scroll.current.scrollHeight }); }, [history?.messages.length, pending?.content]);
  useEffect(() => {
    let active = true;
    void notebookAssistantPageHash(markdown).then(hash => {
      if (active && current()) setPageHash({ snapshot: markdown, hash });
    }).catch(() => { if (active && current()) setPageHash(null); });
    return () => { active = false; };
  }, [current, markdown]);

  const models = useQuery({
    queryKey: ['models', 'notebook-assistant', scope], queryFn: () => apiClient.getModels(),
    enabled: Boolean(settingsOpen && principal && workspaceId),
  });
  const textModels = getDisplayModels((models.data || []).filter(item => item.type === 'text'));
  const selectedModel = textModels.find(item => item.id === model);
  const modelLabel = model === 'auto' ? (vi ? 'Tự động' : 'Auto') : selectedModel ? getModelDisplayName(selectedModel) : model;
  const modelUnavailable = model !== 'auto' && !selectedModel?.available;
  const blocked = disabled || Boolean(busy) || !historyReady || !principal || !workspaceId;

  const send = async (question: string) => {
    if (!question.trim() || blocked || owner.current || !history || !workspaceId || !current()) return;
    if (modelUnavailable) { setError(vi ? 'Mô hình đã chọn không khả dụng. Hãy chọn lại.' : 'The selected model is unavailable. Choose another model.'); return; }
    const operation: Operation = { controller: new AbortController() };
    const snapshot = currentMarkdown.current;
    owner.current = operation;
    setBusy('sending'); setError(''); setProgress(''); setInput(question); setConfirmation(null);
    setPending({ question, content: '' });
    let content = '', usedModel: string | undefined, provider: string | undefined;
    try {
      const saved = await apiClient.streamNotebookAssistant(pageKey, {
        workspaceId, question: question.trim(), pageContent: snapshot, selection,
        threadId,
        model: model === 'auto' ? undefined : model, outputLanguage,
        expectedRevision: history.revision, idempotencyKey: crypto.randomUUID(), documentIds: sourceIds,
        image: image ? { data: image.data, mimeType: image.mimeType } : undefined,
      }, {
        signal: operation.controller.signal,
        onToken: token => { if (valid(operation)) { content += token; setPending({ question, content, model: usedModel, provider }); } },
        onReplaceResponse: replacement => { if (valid(operation)) { content = replacement; setPending({ question, content, model: usedModel, provider }); } },
        onProgress: (step, _value, message) => { if (valid(operation)) setProgress(message || step); },
        onMetadata: metadata => {
          if (valid(operation)) { usedModel = metadata.model; provider = metadata.provider; setPending({ question, content, model: usedModel, provider }); }
        },
      });
      if (!valid(operation)) return;
      sources.current.set(saved.message_id, { snapshot, pageHash: saved.page_hash });
      setPending(null); setInput(''); setImage(null);
      // Reload the authoritative saved citations, never reconstruct them from streamed prose.
      owner.current = null;
      await loadHistory();
    } catch (failure) {
      if (!current() || owner.current !== operation) return;
      const notice = operation.cancelled
        ? (vi ? 'Đã hủy chờ trên máy này. Nhà cung cấp có thể vẫn đang xử lý.' : 'Waiting cancelled locally. Provider execution may continue.')
        : failure instanceof ApiRequestError && failure.status === 409
          ? (vi ? 'Lịch sử đã thay đổi. Câu hỏi được giữ lại; hãy gửi lại khi sẵn sàng.' : 'History changed elsewhere. Your question is retained; send again explicitly when ready.')
          : (failure instanceof Error ? failure.message : String(failure));
      setPending(null); owner.current = null;
      await loadHistory(notice);
    } finally {
      if (current() && owner.current === operation) { owner.current = null; setBusy(null); }
    }
  };

  const stop = () => {
    if (busy !== 'sending' || !owner.current || !current()) return;
    owner.current.cancelled = true;
    owner.current.controller.abort();
  };

  const reset = async () => {
    if (blocked || owner.current || !history || !workspaceId || !current()) return;
    const operation = { controller: new AbortController() };
    owner.current = operation; setBusy('resetting'); setError(''); setResetOpen(false); setConfirmation(null);
    try {
      const result = await apiClient.resetNotebookAssistantHistory(pageKey, workspaceId, history.revision, operation.controller.signal, threadId);
      if (valid(operation)) { setHistory(result); sources.current.clear(); setInserted(new Set()); setCopied(null); setImage(null); setProposalMessage(null);
        void client.invalidateQueries({ queryKey: ['notebook-proposals', scope, threadId || 'default'] }); }
    } catch (failure) {
      if (!current() || owner.current !== operation) return;
      const notice = failure instanceof ApiRequestError && failure.status === 409
        ? (vi ? 'Lịch sử đã thay đổi. Đã giữ cuộc trao đổi; hãy kiểm tra trước khi xóa.' : 'History changed elsewhere. Conversation retained; review it before resetting again.')
        : (failure instanceof Error ? failure.message : String(failure));
      owner.current = null;
      await loadHistory(notice);
    } finally {
      if (current() && owner.current === operation) { owner.current = null; setBusy(null); }
    }
  };

  const insert = (message: NotebookAssistantMessage) => {
    if (!current() || blocked || owner.current || inserted.has(message.id) || message.role !== 'assistant' || !message.content.trim()) return;
    try {
      onInsert(message.content);
      setInserted(previous => new Set([...previous, message.id])); setConfirmation(null);
    } catch (failure) { setError(failure instanceof Error ? failure.message : String(failure)); }
  };
  const requestInsert = (message: NotebookAssistantMessage) => {
    if (blocked || owner.current || !current()) return;
    if (notebookAssistantNeedsConfirmation(currentMarkdown.current, sources.current.get(message.id), pageHash?.snapshot === currentMarkdown.current ? pageHash.hash : undefined)) {
      setConfirmation({ id: message.id, snapshot: currentMarkdown.current });
    } else insert(message);
  };
  const copy = async (message: NotebookAssistantMessage) => {
    try { await navigator.clipboard.writeText(message.content); if (current()) setCopied(message.id); }
    catch { if (current()) setError(vi ? 'Không thể sao chép.' : 'Could not copy.'); }
  };
  const actions = [
    { Icon: PenLine, label: vi ? 'Viết tiếp tại đây' : 'Continue writing here', prompt: vi ? 'Viết tiếp đoạn đang chọn, hoặc viết tiếp trang nếu không chọn đoạn.' : 'Continue the selected passage, or continue the page if none is selected.' },
    { Icon: Lightbulb, label: vi ? 'Giải thích đoạn này' : 'Explain this part', prompt: vi ? 'Giải thích dễ hiểu đoạn đang chọn, hoặc ý chính của trang.' : 'Explain the selected passage, or the main idea of this page.' },
    { Icon: ShieldCheck, label: vi ? 'Rà soát thông tin' : 'Review the facts', prompt: vi ? 'Rà soát các khẳng định, chỉ ra điều chưa có nguồn hoặc có thể sai. Phân biệt nhận xét với thông tin đã được kiểm chứng.' : 'Review claims and flag missing support or possible errors. Distinguish suggestions from verified facts.' },
    { Icon: AlignLeft, label: vi ? 'Tóm tắt trang này' : 'Summarize this page', prompt: vi ? 'Tóm tắt trang này thành các ý chính, không thêm thông tin ngoài trang.' : 'Summarize this page into key points without adding outside information.' },
  ];
  const title = vi ? 'Trợ lý Sổ tay' : 'Notebook assistant';
  const changeThread = (id: string) => {
    if (blocked) return;
    if (input.trim() || image) { setThreadIntent(id); return; }
    if (id === 'new') onCreateThread(); else onThread(id);
  };
  const cancelLabel = vi ? 'Dừng chờ (chỉ hủy trên máy này)' : 'Stop waiting (local cancellation)';
  const renderMessage = (message: NotebookAssistantMessage) => <section key={message.id} className="note-companion-reply" data-note-message={message.id} data-source-page-hash={message.page_hash}>
    {message.role === 'user' ? <div className="note-companion-question">{message.attached_image && <img src={message.attached_image} alt={vi ? 'Ảnh đính kèm' : 'Attached image'} className="mb-2 max-h-48 w-full object-contain" />}<MessageContent content={message.content} /></div> : <>
      {(message.model || message.provider) && <p className="note-companion-metadata">{[message.model, message.provider].filter(Boolean).join(' · ')}</p>}
      {message.quality?.source_unavailable === true
        ? <p role="status" className="note-assistant-status">{vi ? 'Nguồn đối chiếu của phản hồi cũ không còn khả dụng.' : 'The reference source for this earlier reply is no longer available.'}</p>
        : <MessageContent content={message.content} citations={message.citations} />}
      {fileAnswerAvailable({ quality: message.quality }) && <DocumentFileLinks files={message.document_files} error={message.document_file_error} vi={vi} />}
      {message.content.trim() && <div className="note-companion-reply-actions"><button type="button" disabled={blocked || inserted.has(message.id)} onClick={() => requestInsert(message)} title={inserted.has(message.id) ? (vi ? 'Đã chèn' : 'Inserted') : (vi ? 'Chèn vào trang' : 'Insert into page')} aria-label={inserted.has(message.id) ? (vi ? 'Đã chèn' : 'Inserted') : (vi ? 'Chèn vào trang' : 'Insert into page')}>{inserted.has(message.id) ? <Check size={14} /> : <ArrowDownToLine size={14} />}</button><button type="button" onClick={() => void copy(message)} title={vi ? 'Sao chép' : 'Copy'} aria-label={vi ? 'Sao chép' : 'Copy'}>{copied === message.id ? <Check size={14} /> : <Copy size={14} />}</button>{fileAnswerAvailable({ quality: message.quality }) && <><button type="button" data-note-suggest disabled={blocked || !pageKey.startsWith('note-')} onClick={() => setProposalMessage(message)} title={vi ? 'Đề xuất sửa' : 'Propose edit'} aria-label={vi ? 'Đề xuất sửa' : 'Propose edit'}><FilePenLine size={14} /></button><DocumentExportMenu workspaceId={workspaceId} messageId={message.id} pageKey={pageKey} vi={vi} /></>}</div>}
    </>}
  </section>;

  return <aside className="note-companion relative" data-note-companion aria-label={title}>
    <div className={filesOpen ? 'hidden' : 'contents'}>
    <header className="reader-toolbar chat-panel-header"><Sparkles size={17} className="text-primary" /><h2 title={title}>{title}</h2>
      {pageKey.startsWith('note-') && <button type="button" data-note-thread-new className="workspace-icon-button" disabled={blocked} onClick={() => changeThread('new')} title={vi ? 'Tạo hội thoại mới' : 'New conversation'} aria-label={vi ? 'Tạo hội thoại mới' : 'New conversation'}><MessageSquarePlus size={16} /></button>}
      <DropdownMenu><DropdownMenuTrigger asChild><button type="button" data-note-menu className="workspace-icon-button" disabled={!workspaceId || !principal} title={vi ? 'Tùy chọn hội thoại' : 'Conversation options'} aria-label={vi ? 'Tùy chọn hội thoại' : 'Conversation options'}><MoreHorizontal size={16} /></button></DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="min-w-48 text-xs">
          <DropdownMenuItem data-note-files className="gap-2 text-xs" onSelect={() => setFilesOpen(true)}><FolderOpen size={14} />{vi ? 'Tệp của trang' : 'Page files'}</DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem disabled={blocked || !history?.messages.length} className="gap-2 text-xs text-destructive focus:text-destructive" onSelect={() => setResetOpen(true)} aria-label={vi ? 'Xóa lịch sử luồng này' : 'Reset this conversation'}><Trash2 size={14} />{vi ? 'Xóa lịch sử hội thoại' : 'Reset conversation'}</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <button type="button" className="workspace-icon-button" onClick={onClose} title={vi ? 'Đóng trợ lý' : 'Close assistant'} aria-label={vi ? 'Đóng trợ lý' : 'Close assistant'}><X size={16} /></button>
    </header>
    {pageKey.startsWith('note-') && <div className="note-thread-toolbar" data-note-thread-toolbar>
      <Select value={threadId || 'default'} onValueChange={changeThread} disabled={blocked}>
        <SelectTrigger className="h-8 min-w-0 flex-1 text-xs" aria-label={vi ? 'Hội thoại của trang' : 'Page conversations'}><SelectValue /></SelectTrigger>
        <SelectContent className="note-assistant-options"><SelectItem value="default">{vi ? 'Hội thoại mặc định' : 'Default conversation'}</SelectItem>
          {threads.filter(item => !item.is_default).map((item, index) => <SelectItem key={item.id} value={item.id}>{item.title || `${vi ? 'Trao đổi' : 'Conversation'} ${index + 1}`}</SelectItem>)}
          {threadId && !threads.some(item => item.id === threadId) && <SelectItem value={threadId}>{vi ? 'Hội thoại đang mở' : 'Current conversation'}</SelectItem>}
        </SelectContent>
      </Select>
      {threadsError && <button type="button" className="workspace-icon-button" disabled={disabled || threadsBusy || Boolean(busy)} onClick={onRetryThreads} title={vi ? 'Tải lại hội thoại' : 'Retry conversations'} aria-label={vi ? 'Tải lại hội thoại' : 'Retry conversations'}><RefreshCw size={14} /></button>}
      {hasMoreThreads && <button type="button" className="workspace-icon-button" disabled={blocked || threadsBusy} onClick={onMoreThreads} title={vi ? 'Tải thêm hội thoại' : 'More conversations'} aria-label={vi ? 'Tải thêm hội thoại' : 'More conversations'}><ListPlus size={14} /></button>}
    </div>}
    <div className="note-companion-scroll" ref={scroll} aria-busy={Boolean(busy)}>
      {selection && <blockquote data-note-selection>{selection}</blockquote>}
      {busy === 'loading' && <p role="status" className="note-assistant-status"><Loader2 size={14} className="animate-spin" />{vi ? 'Đang tải lịch sử...' : 'Loading history...'}</p>}
      {!principal || !workspaceId ? <p role="status">{vi ? 'Chọn không gian làm việc để tiếp tục.' : 'Select a workspace to continue.'}</p> : null}
      {historyReady && !history?.messages.length && !pending && <div className="note-companion-actions">{actions.map(({ Icon, label, prompt }) => <button type="button" key={label} disabled={blocked || !markdown.trim()} onClick={() => void send(prompt)}><Icon size={16} />{label}</button>)}</div>}
      {history?.messages.map(renderMessage)}
      {workspaceId && historyReady && <NoteEditProposals workspaceId={workspaceId} pageKey={pageKey} threadId={threadId} scope={scope}
        markdown={markdown} savedMarkdown={savedMarkdown} selection={selection} message={proposalMessage} disabled={blocked} vi={vi} current={current}
        onDismiss={() => setProposalMessage(null)} onApplied={onPageApplied}
        onApplying={value => { onPageApplying?.(value); if (current()) setBusy(value ? 'editing' : null); }} />}
      {pending && <section className="note-companion-reply" data-note-pending><div className="note-companion-question"><MessageContent content={pending.question} /></div><p className="note-companion-metadata">{[pending.model, pending.provider].filter(Boolean).join(' · ')}</p>{pending.content && <MessageContent content={pending.content} />}<p role="status" className="note-assistant-status"><Loader2 size={14} className="animate-spin" />{progress || (vi ? 'Đang viết...' : 'Writing...')}</p></section>}
      {busy === 'resetting' && <p role="status">{vi ? 'Đang xóa lịch sử...' : 'Resetting history...'}</p>}
      {error && <div className="note-assistant-error" role="alert"><p>{error}</p><button type="button" disabled={Boolean(busy)} onClick={() => void loadHistory()}><RotateCcw size={14} />{vi ? 'Tải lại lịch sử' : 'Reload history'}</button></div>}
      <NoteStudyTasks markdown={markdown} pageKey={pageKey} disabled={disabled || Boolean(busy)} />
    </div>
    <form className="note-companion-composer" onSubmit={event => { event.preventDefault(); void send(input); }}>
      {image && <div className="relative min-w-0"><img data-note-image-preview src={image.preview} alt={vi ? 'Ảnh đính kèm' : 'Attached image'} className="max-h-32 w-full object-contain" /><button type="button" className="workspace-icon-button absolute right-0 top-0" disabled={blocked} title={vi ? 'Bỏ ảnh' : 'Remove image'} aria-label={vi ? 'Bỏ ảnh' : 'Remove image'} onClick={() => setImage(null)}><X size={14} /></button></div>}
      <input ref={imageInput} data-note-image-input type="file" accept="image/png,image/jpeg,image/webp,image/gif" className="hidden" onChange={event => {
        const file = event.target.files?.[0]; event.target.value = '';
        if (!file || blocked) return;
        if (!['image/png', 'image/jpeg', 'image/webp', 'image/gif'].includes(file.type) || file.size > 10 * 1024 * 1024) {
          setError(vi ? 'Chọn ảnh PNG, JPEG, WebP hoặc GIF tối đa10 MB.' : 'Choose PNG, JPEG, WebP or GIF up to10 MB.'); return;
        }
        const reader = new FileReader();
        reader.onload = () => { if (current()) { const value = editableImageAttachment(String(reader.result)); if (value) { setImage(value); setError(''); } } };
        reader.onerror = () => { if (current()) setError(vi ? 'Không đọc được ảnh.' : 'Could not read the image.'); };
        reader.readAsDataURL(file);
      }} />
      <textarea aria-label={vi ? 'Nhắn trợ lý Sổ tay' : 'Message notebook assistant'} placeholder={vi ? 'Hỏi về trang này...' : 'Ask about this page...'} value={input} onChange={event => setInput(event.target.value)} disabled={disabled || busy === 'sending' || busy === 'resetting'} rows={3} maxLength={900} />
      <div className="note-companion-toolbar" data-note-composer-tools>
      <button type="button" data-note-image-add className="workspace-icon-button" disabled={blocked} title={vi ? 'Đính kèm ảnh' : 'Attach image'} aria-label={vi ? 'Đính kèm ảnh' : 'Attach image'} onClick={() => imageInput.current?.click()}><ImagePlus size={15} /></button>
      <Popover open={sourcesOpen} onOpenChange={setSourcesOpen}><PopoverTrigger asChild><button type="button" className="note-assistant-settings-button" disabled={blocked} title={vi ? 'Học liệu đối chiếu' : 'Reference sources'} aria-label={vi ? 'Học liệu đối chiếu' : 'Reference sources'}><FileText size={15} /><span>{vi ? 'Học liệu' : 'Sources'}{sourceIds.length ? ` (${sourceIds.length})` : ''}</span></button></PopoverTrigger><PopoverContent side="top" align="start" className="note-assistant-popover">
        <fieldset className="max-h-64 space-y-2 overflow-y-auto text-xs"><legend>{vi ? 'Học liệu đối chiếu' : 'Reference sources'}</legend>{availableSources.map(doc => <label key={doc.id} className="flex min-w-0 items-start gap-2"><input type="checkbox" checked={sourceIds.includes(doc.id)} disabled={blocked || (!sourceIds.includes(doc.id) && sourceIds.length >= 20)} onChange={() => setSourceIds(ids => ids.includes(doc.id) ? ids.filter(id => id !== doc.id) : [...ids, doc.id])} /><span className="min-w-0 break-words">{doc.name}</span></label>)}{sourceIds.filter(id => !availableSources.some(doc => doc.id === id)).map(id => <button key={id} type="button" disabled={blocked} onClick={() => setSourceIds(ids => ids.filter(value => value !== id))}><X size={14} />{vi ? 'Bỏ nguồn không còn khả dụng' : 'Remove unavailable source'}</button>)}</fieldset>
      </PopoverContent></Popover>
      <Popover open={settingsOpen} onOpenChange={setSettingsOpen}><PopoverTrigger asChild><button type="button" className="note-assistant-settings-button note-companion-model" disabled={Boolean(busy)} title={vi ? 'Mô hình và ngôn ngữ' : 'Model and language'} aria-label={vi ? 'Mô hình và ngôn ngữ' : 'Model and language'}><SlidersHorizontal size={15} /><span>{modelLabel}</span><span>{outputLanguage.toUpperCase()}</span></button></PopoverTrigger><PopoverContent side="top" align="start" className="note-assistant-popover">
        <div className="note-study-setting"><label id="note-assistant-model-label">{vi ? 'Mô hình' : 'Model'}</label><Select value={model} onValueChange={setModel} disabled={Boolean(busy)}><SelectTrigger aria-labelledby="note-assistant-model-label"><SelectValue /></SelectTrigger><SelectContent className="note-assistant-options" collisionPadding={12}><SelectItem value="auto">{vi ? 'Tự động' : 'Auto'}</SelectItem>{model !== 'auto' && !textModels.some(item => item.id === model) && <SelectItem value={model} disabled>{model}</SelectItem>}{textModels.map(item => <SelectItem key={item.id} value={item.id} disabled={!item.available}>{getModelDisplayName(item)} ({item.provider})</SelectItem>)}</SelectContent></Select></div>
        {models.isLoading && <p role="status">{vi ? 'Đang tải mô hình...' : 'Loading models...'}</p>}
        {models.isError && <p role="alert">{vi ? 'Không tải được mô hình.' : 'Could not load models.'} <button type="button" onClick={() => void models.refetch()} aria-label={vi ? 'Thử tải lại mô hình' : 'Retry models'} title={vi ? 'Thử tải lại mô hình' : 'Retry models'}><RotateCcw size={14} /></button></p>}
        {modelUnavailable && <p role="alert">{vi ? 'Mô hình đã chọn không khả dụng.' : 'The selected model is unavailable.'}</p>}
        <div className="note-study-setting"><label id="note-assistant-language-label">{vi ? 'Ngôn ngữ trả lời' : 'Response language'}</label><Select value={outputLanguage} onValueChange={(value: 'vi' | 'en') => setOutputLanguage(value)} disabled={Boolean(busy)}><SelectTrigger aria-labelledby="note-assistant-language-label"><SelectValue /></SelectTrigger><SelectContent className="note-assistant-options" collisionPadding={12}><SelectItem value="vi">Tiếng Việt</SelectItem><SelectItem value="en">English</SelectItem></SelectContent></Select></div>
      </PopoverContent></Popover>
      {busy === 'sending' ? <button type="button" onClick={stop} title={cancelLabel} aria-label={cancelLabel}><Square size={15} /></button> : <button type="submit" disabled={blocked || !input.trim() || modelUnavailable} title={vi ? 'Gửi yêu cầu' : 'Send request'} aria-label={vi ? 'Gửi yêu cầu' : 'Send request'}><ArrowUp size={17} /></button>}</div>
    </form>
    <AlertDialog open={Boolean(confirmation)} onOpenChange={open => { if (!open) setConfirmation(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Chèn vào trang hiện tại?' : 'Insert into the current page?'}</AlertDialogTitle><AlertDialogDescription>{confirmation?.changedAgain
      ? (vi ? 'Trang lại thay đổi. Kiểm tra và xác nhận chèn một lần nữa.' : 'The page changed again. Review it and confirm insertion again.')
      : (vi ? 'Trang đã thay đổi hoặc không thể xác nhận bản gốc của câu trả lời. Nội dung chỉ được chèn khi bạn xác nhận.' : 'The page changed, or the original answer snapshot cannot be confirmed. Confirm insertion into the current page.')}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Hủy' : 'Cancel'}</AlertDialogCancel><AlertDialogAction disabled={blocked} onClick={event => {
        event.preventDefault();
        if (!confirmation || !current()) return;
        if (confirmation.snapshot !== currentMarkdown.current) { setConfirmation({ ...confirmation, snapshot: currentMarkdown.current, changedAgain: true }); return; }
        const message = history?.messages.find(item => item.id === confirmation.id);
        if (message) insert(message);
      }}>{vi ? 'Chèn vào trang' : 'Insert into page'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
    </div>
    {filesOpen && workspaceId && <div className="absolute inset-0 z-20 flex bg-background"><GeneratedFilesPanel workspaceId={workspaceId} pageKey={pageKey} vi={vi} onClose={() => setFilesOpen(false)} /></div>}
    <AlertDialog open={resetOpen} onOpenChange={setResetOpen}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Xóa lịch sử hội thoại?' : 'Reset conversation?'}</AlertDialogTitle><AlertDialogDescription>{vi ? 'Xóa tin nhắn và đề xuất của hội thoại này. Các hội thoại khác và nội dung trang được giữ nguyên.' : 'Clear messages and proposals in this conversation. Other conversations and page content are retained.'}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Giữ lại' : 'Keep'}</AlertDialogCancel><AlertDialogAction disabled={blocked} className="bg-destructive text-destructive-foreground hover:bg-destructive/90" onClick={() => void reset()}><Trash2 size={14} />{vi ? 'Xóa lịch sử' : 'Reset history'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
    <AlertDialog open={threadIntent !== null} onOpenChange={open => { if (!open) setThreadIntent(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Chuyển hội thoại?' : 'Switch conversation?'}</AlertDialogTitle><AlertDialogDescription>{vi ? 'Câu hỏi và ảnh chưa gửi trong ô soạn sẽ bị bỏ. Trang Sổ tay không thay đổi.' : 'The unsent question and image will be discarded. The notebook page is unchanged.'}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Giữ lại' : 'Keep'}</AlertDialogCancel><AlertDialogAction disabled={blocked} onClick={() => { const intent = threadIntent; setThreadIntent(null); if (intent === 'new') onCreateThread(); else if (intent) onThread(intent); }}>{vi ? 'Chuyển' : 'Switch'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </aside>;
}
