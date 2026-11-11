import { useAuthStore } from './authStore';
import { queryClient } from './queryClient';
import { advanceSession } from './sessionScope';
import { globalAbortControllers, useChatStore } from '@/stores/chatStore';
import { useBubbleStore } from '@/stores/bubbleStore';
import { useTransformationsStore } from '@/stores/transformationsStore';
import { readStoredSession, tokenSubject, TOKENS_REFRESHED_EVENT } from './authSessionStorage';

export function installSessionBoundary() {
  const refreshed = () => {
    const state = useAuthStore.getState();
    const saved = readStoredSession();
    if (state.user?.id && saved.user?.id === state.user.id && tokenSubject(saved.accessToken) === state.user.id) {
      useAuthStore.setState({ accessToken: saved.accessToken, refreshToken: saved.refreshToken,
        accessTokenExpiresAt: saved.accessTokenExpiresAt });
    }
  };
  window.addEventListener(TOKENS_REFRESHED_EVENT, refreshed);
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
    if (event.storageArea !== localStorage || (event.key !== null && event.key !== 'ocr-ink-auth')) return;
    const state = useAuthStore.getState();
    if (!state.user && !state.accessToken) return;
    let sameToken = false;
    try { sameToken = Boolean(event.newValue && JSON.parse(event.newValue).accessToken === state.accessToken); }
    catch { /* Invalid cross-tab auth is not a session grant. */ }
    const saved = readStoredSession();
    const sameRotation = state.user?.id && saved.user?.id === state.user.id
      && tokenSubject(saved.accessToken) === state.user.id && tokenSubject(state.accessToken) === state.user.id;
    if (!sameToken && !sameRotation) {
      // Detach this tab without revoking or erasing the other tab's new login.
      // A storage payload is not a verified identity; do not adopt its user.
      useAuthStore.getState().clearLocalSession(true);
    }
  };
  window.addEventListener('storage', storageChanged);
  return () => { unsubscribe(); window.removeEventListener('storage', storageChanged); window.removeEventListener(TOKENS_REFRESHED_EVENT, refreshed); };
}
