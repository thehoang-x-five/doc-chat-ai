import { useRef, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { apiClient, type Conversation } from '@/lib/api';
import { QUERY_KEYS, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { useChatStore } from '@/stores/chatStore';
import { useBubbleStore } from '@/stores/bubbleStore';

export const CONVERSATIONS_REMOVED_EVENT = 'workspace-conversations-removed';

export function useConversationActions(workspaceId: string | null) {
  const client = useQueryClient();
  const lock = useRef(false);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<{ workspaceId: string; message: string } | null>(null);
  const execute = async (ids: string[], operation: () => Promise<unknown>, removed = false, deleted = false) => {
    if (!workspaceId || !ids.length || lock.current || ids.some(id => useChatStore.getState().sendingMap[id])) return false;
    const scope = workspaceId;
    const generation = sessionGeneration();
    lock.current = true;
    setBusy(true);
    setFailure(null);
    try {
      await operation();
      if (!isCurrentSession(generation)) return false;
      if (removed) {
        const bubble = useBubbleStore.getState();
        if (bubble.workspaceId === scope && ids.includes(bubble.conversationId || '')) bubble.closeBubble();
        for (const archived of [false, true]) client.setQueryData<Conversation[]>(QUERY_KEYS.conversations(scope, archived), current => current?.filter(row => !ids.includes(row.id)));
        if (deleted) for (const id of ids) {
          client.removeQueries({ queryKey: QUERY_KEYS.messages(id) });
          client.removeQueries({ queryKey: QUERY_KEYS.conversation(id) });
        }
        const lastKey = `lastConversationId:${scope}`;
        if (ids.includes(localStorage.getItem(lastKey) || '')) localStorage.removeItem(lastKey);
        window.dispatchEvent(new CustomEvent(CONVERSATIONS_REMOVED_EVENT, { detail: { workspaceId: scope, ids } }));
      }
      await client.invalidateQueries({ queryKey: ['conversations', scope] });
      window.dispatchEvent(new CustomEvent(WORKSPACE_DATA_CHANGED_EVENT, { detail: { workspaceId: scope, domains: ['conversations'] } }));
      return true;
    } catch (cause) {
      if (isCurrentSession(generation)) setFailure({ workspaceId: scope, message: cause instanceof Error ? cause.message : 'Request failed' });
      return false;
    } finally { lock.current = false; setBusy(false); }
  };
  return {
    busy, error: failure?.workspaceId === workspaceId ? failure.message : '',
    pin: (row: Conversation) => execute([row.id], () => apiClient.togglePinConversation(row.id, !row.isPinned)),
    // Restore keeps the open conversation; only archiving removes it from use.
    archive: (row: Conversation) => execute([row.id], () => apiClient.toggleArchiveConversation(row.id, !row.isArchived), !row.isArchived),
    note: (row: Conversation, text: string) => execute([row.id], () => apiClient.updateConversationNote(row.id, text.trim() || null)),
    remove: (ids: string[]) => execute(ids, () => ids.length === 1 ? apiClient.deleteConversation(ids[0]) : apiClient.deleteConversations(ids), true, true),
  };
}
