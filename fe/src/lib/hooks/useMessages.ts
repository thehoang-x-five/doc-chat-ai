import { useQuery, useQueryClient } from '@tanstack/react-query';
import { QUERY_KEYS } from '../queryClient';
import { apiClient } from '@/lib/api';
import type { AgentEventEnvelope, AgentRunControl, ChatRuntimeMetadata } from '@/lib/api';
import { useAuthStore } from '@/lib/authStore';
import { isResourceUnavailable } from '../resourceAccess';
import { replayChatRunEvents } from '../chatTurnControl';
import { isCurrentSession, sessionGeneration } from '../sessionScope';

/** Both surfaces read the same authorized snapshot/cursor; reconnect never submits a turn. */
export function useChatRunControl(conversationId: string | null, workspaceId: string | null, enabled = true, discoverIdle = false) {
    const client = useQueryClient();
    const userId = useAuthStore(state => state.user?.id);
    const generation = sessionGeneration();
    const scope = `${userId || ''}:${workspaceId || ''}`;
    return useQuery({
        queryKey: ['agent-run-control', scope, conversationId],
        enabled: Boolean(enabled && userId && workspaceId && conversationId),
        queryFn: async () => {
            const current = () => isCurrentSession(generation);
            const runs = await apiClient.listConversationAgentRuns(conversationId!);
            if (!current()) throw new DOMException('Session changed', 'AbortError');
            if (runs.some(run => run.conversation_id !== conversationId)) throw new Error('Chat run scope changed');
            const run = runs[0];
            if (run) {
                const publication = run as AgentRunControl & { request_source?: string; edit_staged?: boolean };
                const active = ['running', 'queued', 'resume_queued'].includes(run.status);
                const newRequest = publication.request_source === 'new_message' && !publication.edit_staged;
                const matchesRun = (message: Message) => message.role === 'assistant'
                    && (message.id === run.response_message_id || message.messageMetadata?.agent_run_id === run.id);
                const cursorKey = ['chat-event-cursor', scope, generation, conversationId, run.id];
                const cached = client.getQueryData<Message[]>(QUERY_KEYS.messages(conversationId!)) || [];
                const previous = cached.some(matchesRun) ? client.getQueryData<number>(cursorKey) || 0 : 0;
                let appliedCursor = previous;
                let requestMissing = false;
                const applyEvents = (events: AgentEventEnvelope[]) => {
                    client.setQueryData<Message[]>(QUERY_KEYS.messages(conversationId!), old => {
                        const messages = old || [];
                        const last = messages[messages.length - 1];
                        requestMissing = !messages.some(message => message.role === 'user' && message.id === run.request_message_id);
                        // Only a committed, unanswered visible request can acquire a read-only run bubble.
                        const bootstrap = !messages.some(matchesRun) && active && newRequest && !run.response_message_id
                            && last?.role === 'user' && last.id === run.request_message_id
                            && !last.messageMetadata?.edit_staged && last.messageMetadata?.request_source !== 'edit_reprocess';
                        const next: Message[] = bootstrap ? [...messages, { id: `streaming-run-${run.id}`,
                            role: 'assistant', content: '', status: 'pending', isLocalStreaming: false,
                            createdAt: run.created_at, messageMetadata: { request_source: 'new_message',
                                request_message_id: run.request_message_id,
                                agent_run_id: run.id, agent_status: run.status } }] : messages;
                        return next.map(message => {
                            if (!matchesRun(message)) return message;
                            const metadata = message.messageMetadata || {};
                            const trace = new Map<string, AgentEventEnvelope>((metadata.agent_trace || [])
                                .map((event: AgentEventEnvelope) => [event.event_id, event]));
                            for (const event of events) trace.set(event.event_id, event);
                            const collaboration: NonNullable<ChatRuntimeMetadata['collaboration']> =
                                [...(metadata.collaboration || [])];
                            for (const event of events) {
                                const row = event.payload;
                                const author = row.author as Record<string, unknown> | undefined;
                                if (event.event_type === 'agent_message' && typeof row.id === 'string'
                                    && typeof row.content === 'string' && author && typeof author.id === 'string'
                                    && typeof author.name === 'string' && !collaboration.some(item => item.id === row.id)) {
                                    collaboration.push(row as unknown as NonNullable<ChatRuntimeMetadata['collaboration']>[number]);
                                }
                            }
                            appliedCursor = events[events.length - 1]?.sequence ?? appliedCursor;
                            const status: Message['status'] = message.id === `streaming-run-${run.id}`
                                ? run.status === 'cancelled' ? 'cancelled' : run.status === 'failed' ? 'error' : message.status
                                : message.status;
                            return { ...message, status, messageMetadata: { ...metadata, agent_run_id: run.id,
                                agent_status: run.status, collaboration,
                                agent_trace: [...trace.values()].sort((a, b) => a.sequence - b.sequence) } };
                        });
                    });
                };
                applyEvents([]);
                if (active && newRequest && requestMissing) {
                    void client.invalidateQueries({ queryKey: QUERY_KEYS.messages(conversationId!) }, { cancelRefetch: false });
                }
                const cursor = await replayChatRunEvents({ runId: run.id, afterSequence: previous, current,
                    fetchEvents: (id, after) => apiClient.getAgentRunEvents(id, after), onEvents: applyEvents });
                if (!current()) throw new DOMException('Session changed', 'AbortError');
                // History may not have loaded the matching bubble yet; replay it on the next read.
                client.setQueryData(cursorKey, appliedCursor);
                const awaitingResponse = run.response_message_id && !client.getQueryData<Message[]>(
                    QUERY_KEYS.messages(conversationId!))?.some(message => message.id === run.response_message_id);
                if (!active && (cursor !== previous || awaitingResponse)) {
                    void client.invalidateQueries({ queryKey: QUERY_KEYS.messages(conversationId!) });
                }
            }
            return runs;
        },
        retry: false, refetchOnMount: 'always', refetchOnReconnect: 'always',
        refetchIntervalInBackground: false,
        refetchInterval: query => isResourceUnavailable(query.state.error) ? false
            : query.state.data?.some(run => ['running', 'queued', 'resume_queued'].includes(run.status))
                ? 2000 : discoverIdle ? 5000 : false,
    });
}

export interface Message {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    citations?: any[];
    model?: string;
    displayModel?: string;
    latencyMs?: number;
    tokenUsage?: { prompt: number; completion: number };
    contextStats?: any;
    isImageResponse?: boolean;
    images?: string[];
    mode?: string;
    status?: 'pending' | 'saved' | 'error' | 'cancelled';
    isLocalStreaming?: boolean;
    paragraphCitations?: Record<string, number[]>;
    createdAt?: string;
    attachedImage?: string;
    messageMetadata?: Record<string, any>;
    quality?: Record<string, any>;
    qualityWarnings?: any[];
    toolCalls?: any[];
}

interface NormalizedMessage {
    id: string;
    conversationId: string;
    role: 'user' | 'assistant';
    content: string;
    createdAt: string;
    model?: string;
    displayModel?: string;
    latencyMs?: number;
    tokenUsage?: { prompt: number; completion: number };
    citations?: any[];
    contextStats?: any;
    paragraphCitations?: Record<string, number[]>;
    images?: string[];
    isImageResponse?: boolean;
    attachedImage?: string;
    messageMetadata?: Record<string, any>;
    mode?: string;
    quality?: Record<string, any>;
    qualityWarnings?: any[];
    toolCalls?: any[];
}

/**
 * Hook for fetching and caching messages for a conversation.
 * Messages are cached and shown instantly when switching conversations.
 */
export function useMessages(conversationId: string | null) {
    const queryClient = useQueryClient();

    // Get from localStorage for initial data
    const getStoredMessages = (convId: string): Message[] | undefined => {
        try {
            const key = `messages_${useAuthStore.getState().user?.id || 'anonymous'}_${convId}`;
            const stored = localStorage.getItem(key);
            return stored ? JSON.parse(stored) : undefined;
        } catch {
            return undefined;
        }
    };

    // Save to localStorage
    const saveToStorage = (convId: string, messages: Message[]) => {
        try {
            const key = `messages_${useAuthStore.getState().user?.id || 'anonymous'}_${convId}`;
            localStorage.setItem(key, JSON.stringify(messages));
        } catch (e) {
            console.warn('Failed to save messages to localStorage:', e);
        }
    };

    const query = useQuery({
        queryKey: QUERY_KEYS.messages(conversationId || ''),
        queryFn: async (): Promise<Message[]> => {
            if (!conversationId) {
                return [];
            }
            let msgs: NormalizedMessage[];
            try {
                msgs = await apiClient.getMessages(conversationId, { includeCitations: true });
            } catch (error) {
                if (isResourceUnavailable(error)) {
                    localStorage.removeItem(`messages_${useAuthStore.getState().user?.id || 'anonymous'}_${conversationId}`);
                    queryClient.setQueryData(QUERY_KEYS.messages(conversationId), []);
                }
                throw error;
            }
            const mapped = msgs.map((m: NormalizedMessage) => ({
                id: m.id,
                role: m.role,
                content: m.content,
                citations: m.citations,
                model: m.model,
                displayModel: m.displayModel,
                latencyMs: m.latencyMs,
                tokenUsage: m.tokenUsage,
                contextStats: m.contextStats,
                paragraphCitations: m.paragraphCitations,
                createdAt: m.createdAt,
                images: m.images,
                isImageResponse: m.isImageResponse,
                attachedImage: m.attachedImage,
                messageMetadata: m.messageMetadata,
                mode: m.mode,
                quality: m.quality,
                qualityWarnings: m.qualityWarnings,
                toolCalls: m.toolCalls || m.messageMetadata?.tool_calls,
            }));
            const cached = queryClient.getQueryData<Message[]>(QUERY_KEYS.messages(conversationId)) || [];
            for (const serverMessage of mapped) {
                const localMatch = cached.find((message) =>
                    message.id === serverMessage.id || isSameMessage(serverMessage, message)
                );
                if (localMatch?.displayModel) {
                    serverMessage.displayModel = localMatch.displayModel;
                }
            }
            const optimistic = cached.filter((message) => {
                if (String(message.id).startsWith('streaming-run-')) {
                    const requestId = message.messageMetadata?.request_message_id;
                    const last = mapped[mapped.length - 1];
                    if (!requestId || last?.role !== 'user' || last.id !== requestId) return false;
                }
                const isLocalOnly =
                    String(message.id).startsWith('temp-') ||
                    String(message.id).startsWith('streaming-') ||
                    message.status === 'pending' ||
                    message.isLocalStreaming;

                if (!isLocalOnly) return false;

                const existsOnServer = mapped.some((serverMessage) =>
                    serverMessage.id === message.id || isSameMessage(serverMessage, message)
                );

                return !existsOnServer;
            });
            const merged = mergeMessages(mapped, optimistic);
            // Save to localStorage for offline access
            saveToStorage(conversationId, merged);
            return merged;
        },
        enabled: Boolean(conversationId),
        // Use localStorage data as initial placeholder for instant display
        placeholderData: () => conversationId ? getStoredMessages(conversationId) : undefined,
        staleTime: 30_000,
        gcTime: 10 * 60_000,
        refetchOnWindowFocus: false,
        refetchOnReconnect: true,
        retry: (attempt, error) => !isResourceUnavailable(error) && attempt < 2,
    });

    // Optimistic update: add message to cache before API response
    const addOptimisticMessage = (message: Message) => {
        const key = conversationId || '';
        queryClient.setQueryData(
            QUERY_KEYS.messages(key),
            (old: Message[] | undefined) => {
                const merged = [...(old || []), message];
                if (conversationId) saveToStorage(conversationId, merged);
                return merged;
            }
        );
    };

    // Update a message in cache (e.g., streaming content)
    const updateMessage = (messageId: string, updates: Partial<Message>) => {
        const key = conversationId || '';
        queryClient.setQueryData(
            QUERY_KEYS.messages(key),
            (old: Message[] | undefined) => {
                const merged = old?.map(m => m.id === messageId ? { ...m, ...updates } : m) || [];
                if (conversationId) saveToStorage(conversationId, merged);
                return merged;
            }
        );
    };

    // Replace all messages (after final API response)
    const setMessages = (messages: Message[]) => {
        const key = conversationId || '';
        queryClient.setQueryData(
            QUERY_KEYS.messages(key),
            messages
        );
        if (conversationId) saveToStorage(conversationId, messages);
    };

    // Clear messages from cache
    const clearMessages = () => {
        const key = conversationId || '';
        queryClient.setQueryData(
            QUERY_KEYS.messages(key),
            []
        );
        if (conversationId) localStorage.removeItem(`messages_${useAuthStore.getState().user?.id || 'anonymous'}_${conversationId}`);
    };

    // Invalidate cache to force refetch
    const invalidate = () => {
        queryClient.invalidateQueries({
            queryKey: QUERY_KEYS.messages(conversationId || ''),
        });
    };

    return {
        messages: isResourceUnavailable(query.error) ? [] : query.data || [],
        isLoading: query.isLoading,
        isFetching: query.isFetching,
        error: query.error,
        refetch: query.refetch,
        // Optimistic update helpers
        addOptimisticMessage,
        updateMessage,
        setMessages,
        clearMessages,
        invalidate,
    };
}

function mergeMessages(serverMessages: Message[], localMessages: Message[]): Message[] {
    const result = [...serverMessages];
    for (const local of localMessages) {
        const sameIdIndex = result.findIndex((message) => message.id === local.id);
        if (sameIdIndex >= 0) {
            result[sameIdIndex] = {
                ...result[sameIdIndex],
                paragraphCitations: result[sameIdIndex].paragraphCitations || local.paragraphCitations,
                citations: result[sameIdIndex].citations?.length ? result[sameIdIndex].citations : local.citations,
                status: result[sameIdIndex].status || local.status,
                displayModel: result[sameIdIndex].displayModel || local.displayModel,
            };
        } else if (!result.some((message) => isSameMessage(message, local))) {
            result.push(local);
        }
    }
    return result.sort((a, b) => getMessageTime(a) - getMessageTime(b));
}

function isSameMessage(a: Message, b: Message): boolean {
    if (a.role !== b.role) return false;
    const aRun = a.messageMetadata?.agent_run_id;
    const bRun = b.messageMetadata?.agent_run_id;
    if (aRun && bRun && aRun !== bRun) return false;
    if (aRun && aRun === bRun && (a.id === `streaming-run-${aRun}` || b.id === `streaming-run-${bRun}`)) return true;
    const content = normalizeContent(a.content);
    return Boolean(content) && content === normalizeContent(b.content);
}

function normalizeContent(content: string): string {
    return content.replace(/\s+/g, ' ').trim();
}

function getMessageTime(message: Message): number {
    if (message.isLocalStreaming || String(message.id).startsWith('streaming-')) {
        return Number.MAX_SAFE_INTEGER;
    }
    if (message.createdAt) {
        const time = Date.parse(message.createdAt);
        if (!Number.isNaN(time)) return time;
    }
    if (message.id && String(message.id).startsWith('temp-')) {
        const timestamp = Number(String(message.id).substring(5));
        if (Number.isFinite(timestamp)) return timestamp;
    }
    const numericId = Number(message.id);
    return Number.isFinite(numericId) ? numericId : 0;
}
