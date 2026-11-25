/**
 * FloatingChatBubble — Global floating chat widget that persists across all pages.
 *
 * Opens a mini-chat window for a specific conversation, inheriting model settings.
 * Uses the same streaming API and message hooks as the main Chat page.
 */
import { useState, useEffect, useRef, useCallback } from 'react';
import { X, Minus, Send, Loader2, Square, MessageSquare, FolderOpen } from 'lucide-react';
import { useBubbleStore } from '@/stores/bubbleStore';
import { useChatStore, globalAbortControllers } from '@/stores/chatStore';
import { useChatRunControl, useMessages, type Message } from '@/lib/hooks/useMessages';
import { apiClient, type ChatStreamOptions, type Conversation } from '@/lib/api';
import { invalidateToolSideEffects, queryClient, QUERY_KEYS } from '@/lib/queryClient';
import { MessageContent } from '@/components/chat/MessageContent';
import { DocumentFileLinks, DocumentExportMenu } from '@/components/chat/DocumentExportMenu';
import { fileAnswerAvailable } from '@/lib/generatedFiles';
import { GeneratedFilesPanel } from './GeneratedFilesPanel';
import { StudyRunStatusCard } from '@/components/study/StudyRunStatusCard';
import { ToolEvidencePopover } from '@/components/chat/ToolEvidencePopover';
import { VoiceMicButton } from '@/components/chat/VoiceMicButton';
import { useTranslation } from '@/lib/i18n';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { beginChatTurn, executeChatTurn, stopChatTurn } from '@/lib/chatTurnControl';
import { ActorWaitReply } from '@/components/agents/ActorWaitReply';

export function FloatingChatBubble() {
  const t = useTranslation();
  const {
    conversationId,
    workspaceId,
    conversationTitle,
    isOpen,
    isMinimized,
    model,
    closeBubble,
    toggleMinimize,
  } = useBubbleStore();

  const {
    sendingMap,
    streamsMap,
    progressMap,
    setSending,
    clearSending,
    setStream,
    clearStream,
    setProgress,
    clearProgress,
    startElapsed,
    clearElapsed,
  } = useChatStore();

  const [input, setInput] = useState('');
  const [filesOpen, setFilesOpen] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [stopError, setStopError] = useState(false);
  const bubbleScope = [workspaceId, conversationId, sessionGeneration()].join(':');
  const activeBubbleScope = useRef(bubbleScope);
  activeBubbleScope.current = bubbleScope;
  useEffect(() => { setStopError(false); setStopping(false); }, [conversationId, workspaceId]);
  useEffect(() => { setFilesOpen(false); }, [workspaceId, conversationId]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const streamedContentRef = useRef('');
  const preVoiceInputRef = useRef('');

  // Load messages for active conversation
  const {
    messages: rawMessages,
    isLoading: messagesLoading,
  } = useMessages(conversationId);

  const messages = rawMessages;
  const runControl = useChatRunControl(conversationId, workspaceId, isOpen);
  const isStreaming = conversationId ? Boolean(sendingMap[conversationId])
    || Boolean(runControl.data?.some(run => ['running', 'queued', 'resume_queued'].includes(run.status))) : false;
  const streamProgress = conversationId ? progressMap[conversationId] || null : null;

  // Auto-scroll when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming, streamsMap]);

  // Focus input when bubble opens
  useEffect(() => {
    if (isOpen && !isMinimized) {
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [isOpen, isMinimized]);

  const stopGeneration = useCallback(async () => {
    if (!conversationId || stopping) return;
    const generation = sessionGeneration();
    const startedScope = bubbleScope;
    const visible = () => isCurrentSession(generation) && activeBubbleScope.current === startedScope;
    const transport = globalAbortControllers.get(conversationId);
    setStopping(true); setStopError(false);
    try {
      const outcome = await stopChatTurn({ scope: `${generation}:${conversationId}`,
        conversationId, transport, transports: globalAbortControllers, current: () => isCurrentSession(generation),
        discover: true, listRuns: id => apiClient.listConversationAgentRuns(id), stopRun: id => apiClient.stopAgentRun(id) });
      if (outcome === 'stale') return;
      if (outcome === 'completed') void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.messages(conversationId) });
    } catch { if (visible()) setStopError(true); return; }
    finally { if (visible()) setStopping(false); }
    clearSending(conversationId);
    clearProgress(conversationId);
    clearStream(conversationId);
    clearElapsed(conversationId);

    // Update pending placeholder message — show partial content or "Đã dừng"
    const stoppedContent = (visible() ? streamedContentRef.current : '') || (t.chat?.stoppedGenerating || '⏹ Đã dừng tạo phản hồi.');
    queryClient.setQueryData(
      QUERY_KEYS.messages(conversationId),
      (old: Message[] | undefined) =>
        old?.map(m =>
          m.status === 'pending'
            ? { ...m, content: m.content || stoppedContent, status: 'cancelled', isLocalStreaming: false }
            : m
        ) || []
    );
    if (visible()) streamedContentRef.current = '';
  }, [conversationId, bubbleScope, stopping, clearSending, clearProgress, clearStream, clearElapsed, t]);

  const handleSend = useCallback(async () => {
    const requestGeneration = sessionGeneration();
    const text = input.trim();
    if (!text || !conversationId || !workspaceId || isStreaming || stopping) return;
    // Optimistic user message
    const userMsg: Message = {
      id: `temp-${crypto.randomUUID()}`,
      role: 'user',
      content: text,
    };

    await queryClient.cancelQueries({ queryKey: QUERY_KEYS.messages(conversationId) });
    const turn = beginChatTurn({ conversationId, workspaceId,
      current: () => isCurrentSession(requestGeneration), transports: globalAbortControllers });
    if (!turn) return;
    if (activeBubbleScope.current === bubbleScope) { setInput(''); setStopError(false); }
    queryClient.setQueryData(
      QUERY_KEYS.messages(conversationId),
      (old: Message[] | undefined) => [...(old || []), userMsg]
    );

    // Start streaming
    streamedContentRef.current = '';
    const streamController = turn.controller;
    setSending(conversationId, true);
    setStream(conversationId, '');
    setProgress(conversationId, { step: 'starting', progress: 0, message: t.chat?.thinking || 'Đang suy nghĩ...' });
    startElapsed(conversationId);

    // Placeholder assistant message
    const assistantMsgId = `streaming-${crypto.randomUUID()}`;
    queryClient.setQueryData(
      QUERY_KEYS.messages(conversationId),
      (old: Message[] | undefined) => [...(old || []), {
        id: assistantMsgId,
        role: 'assistant',
        content: '',
        status: 'pending',
      }]
    );

    let savedConfirmed = false;
    let streamedContent = '';
    try {
      const streamOptions: ChatStreamOptions & { workspaceId: string } = {
        workspaceId,
        model: model === 'auto' ? undefined : model,
        imageGenerationMode: false,
        onProgress: (step, progress, message) => {
          if (!streamedContentRef.current) {
            setProgress(conversationId, { step, progress, message: message || `${step}... ${progress}%` });
          }
        },
        onToken: (token) => {
          clearProgress(conversationId);
          streamedContent += token;
          if (activeBubbleScope.current === bubbleScope) streamedContentRef.current = streamedContent;
          setStream(conversationId, streamedContent);
          queryClient.setQueryData(
            QUERY_KEYS.messages(conversationId),
            (old: Message[] | undefined) =>
              old?.map(m => m.id === assistantMsgId ? { ...m, content: streamedContent } : m) || []
          );
        },
        onMetadata: (metadata) => {
          invalidateToolSideEffects(workspaceId, metadata.tool_calls);
          queryClient.setQueryData(
            QUERY_KEYS.messages(conversationId),
            (old: Message[] | undefined) =>
              old?.map(m => m.id === assistantMsgId ? {
                ...m,
                model: metadata.model || '',
                citations: metadata.citations || [],
                messageMetadata: metadata,
                toolCalls: metadata.tool_calls,
              } : m) || []
          );
        },
        onSaved: (messageId, _savedConversationId, savedConversationTitle) => {
          savedConfirmed = true;
          queryClient.setQueryData(
            QUERY_KEYS.messages(conversationId),
            (old: Message[] | undefined) =>
              old?.map(m => m.id === assistantMsgId ? { ...m, id: messageId, status: 'saved' } : m) || []
          );
          if (savedConversationTitle) {
            if (activeBubbleScope.current === bubbleScope) useBubbleStore.setState({ conversationTitle: savedConversationTitle });
            for (const includeArchived of [false, true]) {
              queryClient.setQueryData(
                QUERY_KEYS.conversations(workspaceId, includeArchived),
                (old: Conversation[] | undefined) => old?.map(conversation =>
                  conversation.id === conversationId
                    ? { ...conversation, title: savedConversationTitle }
                    : conversation
                ) || []
              );
            }
          }
        },
        onError: (message) => {
          queryClient.setQueryData(
            QUERY_KEYS.messages(conversationId),
            (old: Message[] | undefined) =>
              old?.map(m => m.id === assistantMsgId ? { ...m, content: `${t.chat?.errorPrefix || 'Lỗi'}: ${message}`, status: 'error' } : m) || []
          );
        },
        onDone: () => {
          // Stream complete
        },
        signal: streamController.signal,
      };

      await executeChatTurn(turn, apiClient, text, streamOptions);
    } catch (err: unknown) {
      if (!turn.canFinalize()) return;
      const errorName = err instanceof Error ? err.name : '';
      const errorMessage = err instanceof Error ? err.message : String(err);
      if (errorName !== 'AbortError') {
        console.error('Bubble stream error:', err);
        queryClient.setQueryData(
          QUERY_KEYS.messages(conversationId),
          (old: Message[] | undefined) =>
            old?.map(m => m.id === assistantMsgId ? { ...m, content: `${t.chat?.errorPrefix || 'Lỗi'}: ${errorMessage}`, status: 'error' } : m) || []
        );
      }
    } finally {
      if (turn.canFinalize()) {
      clearSending(conversationId);
      clearStream(conversationId);
      clearProgress(conversationId);
      clearElapsed(conversationId);
      // Keep optimistic user/error messages when the backend failed before SAVED.
      if (savedConfirmed) {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.messages(conversationId) });
      }
      }
      turn.finish();
    }
  }, [input, conversationId, workspaceId, bubbleScope, isStreaming, stopping, model, setSending, clearSending, setStream, clearStream, setProgress, clearProgress, startElapsed, clearElapsed, t]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (!isOpen || !conversationId) return null;

  // Minimized state — compact bar
  if (isMinimized) {
    return (
      <div
        className="fixed bottom-6 right-6 z-[9999] flex items-center gap-2 rounded-2xl border border-border bg-card/95 backdrop-blur-md shadow-2xl px-4 py-2.5 cursor-pointer select-none transition-all duration-300 hover:shadow-3xl"
        style={{ boxShadow: '0 20px 60px -12px rgba(0,0,0,0.25)' }}
        onClick={() => toggleMinimize()}
      >
        <span className="text-sm">💬</span>
        <span className="text-sm font-semibold text-foreground truncate max-w-[160px]">
          {conversationTitle}
        </span>
        {isStreaming && (
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75" />
            <span className="relative inline-flex rounded-full h-2 w-2 bg-primary" />
          </span>
        )}
        <button
          onClick={(e) => { e.stopPropagation(); closeBubble(); }}
          className="p-0.5 text-muted-foreground hover:text-destructive rounded transition"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
    );
  }

  // Full bubble
  return (
    <div
      data-floating-chat
      className="fixed bottom-4 right-4 z-[9999] flex flex-col rounded-md border border-border bg-card shadow-lg overflow-hidden resize min-w-[240px] min-h-[240px] max-w-[520px] max-h-[calc(100dvh-48px)]"
      style={{
        width: 'min(400px, calc(100vw - 32px))',
        height: 480,
      }}
    >
      {/* ===== Header ===== */}
      <div className={filesOpen ? 'hidden' : 'contents'}>
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-border flex-shrink-0">
        <div className="flex items-center gap-2 min-w-0">
          <MessageSquare className="h-4 w-4 shrink-0 text-muted-foreground" />
          <div className="min-w-0">
            <p className="text-xs font-normal truncate text-foreground leading-tight" data-floating-chat-title>
              {conversationTitle}
            </p>
            {model !== 'auto' && <p className="text-xs text-muted-foreground/80">{model}</p>}
          </div>
        </div>

        <div className="flex items-center gap-0.5">
          <button type="button" className="p-1.5 text-muted-foreground hover:text-foreground" data-floating-files disabled={!workspaceId} title="Tệp" aria-label="Tệp" onClick={() => setFilesOpen(true)}><FolderOpen size={15} /></button>
          <button
            onClick={toggleMinimize}
            className="p-1.5 text-muted-foreground hover:text-foreground rounded-lg transition hover:bg-muted"
            title={t.chat?.minimize || 'Thu nhỏ'}
          >
            <Minus className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={closeBubble}
            className="p-1.5 text-muted-foreground hover:text-destructive rounded-lg transition hover:bg-destructive/10"
            title={t.common?.close || t.chat?.close || 'Đóng'}
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* ===== Messages Area ===== */}
      <div className="flex-1 overflow-y-auto px-3 py-2 space-y-2.5 scrollbar-thin">
        {messagesLoading && messages.length === 0 && (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
          </div>
        )}

        {!messagesLoading && messages.length === 0 && (
          <div className="flex flex-col items-center justify-center py-10 text-center">
            <span className="text-2xl mb-2">💬</span>
            <p className="text-sm text-muted-foreground">{t.chat?.startConversation || 'Bắt đầu trò chuyện...'}</p>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              data-floating-message-role={msg.role}
              className={`max-w-[85%] min-w-0 rounded-2xl px-3 py-2 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-muted text-foreground rounded-br-md'
                  : 'bg-muted/60 text-foreground rounded-bl-md'
              }`}
            >
              {msg.role === 'assistant' && msg.status === 'pending' && !msg.content ? (
                <div className="flex items-center gap-1.5">
                  {streamProgress ? (
                    <span className="text-xs text-muted-foreground animate-pulse">
                      {streamProgress.message || (t.chat?.thinking || 'Đang suy nghĩ...')}
                    </span>
                  ) : (
                    <>
                      <Loader2 className="w-3 h-3 animate-spin" />
                      <span className="text-xs text-muted-foreground">{t.chat?.thinking || 'Đang suy nghĩ...'}</span>
                    </>
                  )}
                </div>
              ) : (
                <div className="prose prose-sm dark:prose-invert max-w-none [&_p]:m-0 [&_ul]:m-0 [&_ol]:m-0 [&_li]:m-0 text-sm">
                  <MessageContent content={msg.content} />
                  {msg.role === 'assistant' && msg.status === 'saved' && workspaceId && conversationId && fileAnswerAvailable(msg.messageMetadata) && <><DocumentFileLinks files={msg.messageMetadata?.document_files} error={msg.messageMetadata?.document_file_error} vi /><DocumentExportMenu workspaceId={workspaceId} conversationId={conversationId} messageId={msg.id} vi /></>}
                  <StudyRunStatusCard toolCalls={msg.toolCalls || msg.messageMetadata?.tool_calls} compact />
                  <ToolEvidencePopover toolCalls={msg.toolCalls || msg.messageMetadata?.tool_calls} compact />
                  {msg.role === 'assistant' && <ActorWaitReply value={msg.messageMetadata?.actor_wait} messageId={msg.id} vi
                    onComplete={() => queryClient.invalidateQueries({ queryKey: QUERY_KEYS.messages(conversationId) })} />}
                </div>
              )}
            </div>
          </div>
        ))}

        <div ref={messagesEndRef} />
      </div>

      {/* ===== Input Area ===== */}
      <div className="flex-shrink-0 border-t border-border bg-card/80 p-2.5">
        {stopError && <p role="alert" className="mb-2 text-xs text-destructive">Chưa xác nhận được lệnh dừng. Hãy thử lại.</p>}
        <div className="flex items-end gap-1.5">
          <VoiceMicButton
            onTranscript={(text) => {
              const finalVal = preVoiceInputRef.current ? `${preVoiceInputRef.current} ${text}` : text;
              setInput(finalVal);
              preVoiceInputRef.current = finalVal;
            }}
            onInterimTranscript={(text) => {
              setInput(preVoiceInputRef.current ? `${preVoiceInputRef.current} ${text}` : text);
            }}
            disabled={isStreaming}
            className="flex-shrink-0"
          />
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => {
              setInput(e.target.value);
              preVoiceInputRef.current = e.target.value;
            }}
            onKeyDown={handleKeyDown}
            placeholder={t.chat?.placeholderBubble || 'Nhập tin nhắn...'}
            rows={1}
            className="flex-1 resize-none rounded-xl border border-border bg-background px-3 py-2 text-sm outline-none focus:border-primary/50 focus:ring-1 focus:ring-primary/20 transition max-h-[80px] overflow-y-auto"
            disabled={isStreaming}
            style={{ minHeight: '36px' }}
          />
          {isStreaming ? (
            <button
              onClick={stopGeneration}
              data-floating-stop
              disabled={stopping}
              className="flex-shrink-0 p-2 rounded-xl bg-destructive/10 text-destructive hover:bg-destructive/20 transition"
              title={t.chat?.stop || 'Dừng'}
            >
              {stopping ? <Loader2 className="w-4 h-4 animate-spin" /> : <Square className="w-4 h-4" />}
            </button>
          ) : (
            <button
              onClick={handleSend}
              disabled={!input.trim()}
              className="flex-shrink-0 p-2 rounded-xl bg-primary text-primary-foreground hover:bg-primary/90 transition disabled:opacity-40 disabled:cursor-not-allowed"
              title={t.chat?.send || 'Gửi'}
            >
              <Send className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>
      </div>
      {filesOpen && workspaceId && <div className="absolute inset-0 z-20 flex bg-background"><GeneratedFilesPanel key={workspaceId} workspaceId={workspaceId} vi onClose={() => setFilesOpen(false)} /></div>}
    </div>
  );
}
