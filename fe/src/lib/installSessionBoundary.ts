import { useAuthStore } from './authStore';
import { queryClient } from './queryClient';
import { advanceSession } from './sessionScope';
import { globalAbortControllers, useChatStore } from '@/stores/chatStore';
import { useBubbleStore } from '@/stores/bubbleStore';
import { useTransformationsStore } from '@/stores/transformationsStore';

export function installSessionBoundary() {
  const unsubscribe = useAuthStore.subscribe((state, previous) => {
    if (state.user?.id === previous.user?.id) return;
    advanceSession();
    for (const controller of globalAbortControllers.values()) controller.abort();
    globalAbortControllers.clear();
    const chat = useChatStore.getState();
    Object.keys(chat.elapsedStartedAtMap).forEach(chat.clearElapsed);
    useChatStore.setState({ sendingMap: {}, streamsMap: {}, progressMap: {}, elapsedMap: {}, elapsedStartedAtMap: {} });
    useBubbleStore.getState().closeBubble();
    void queryClient.cancelQueries();
    queryClient.clear();
    if (previous.user?.id) {
      useTransformationsStore.setState({ workspaceState: {} });
      for (const storage of [localStorage, sessionStorage]) {
        const privateKeys = Array.from({ length: storage.length }, (_, index) => storage.key(index)!).filter(key => /^(messages_|msg_img_|chat-ui:|lastConversationId:|transformations-ui-session$|currentWorkspaceId$|ocr_ink_download_history$)/.test(key));
        privateKeys.forEach(key => storage.removeItem(key));
      }
    }
  });
  const storageChanged = (event: StorageEvent) => {
    if (event.key === 'ocr-ink-auth' && !event.newValue) useAuthStore.getState().clearLocalSession();
  };
  window.addEventListener('storage', storageChanged);
  return () => { unsubscribe(); window.removeEventListener('storage', storageChanged); };
}
