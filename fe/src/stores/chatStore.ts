import { create } from 'zustand';

export interface ChatProgress {
  step: string;
  progress: number;
  message?: string;
}

export const globalAbortControllers = new Map<string, AbortController>();

interface ChatStore {
  sendingMap: Record<string, boolean>;
  streamsMap: Record<string, string>;
  progressMap: Record<string, ChatProgress | null>;
  elapsedMap: Record<string, number>;
  elapsedStartedAtMap: Record<string, number>;
  setSending: (conversationId: string, isSending: boolean) => void;
  clearSending: (conversationId: string) => void;
  setStream: (conversationId: string, content: string) => void;
  clearStream: (conversationId: string) => void;
  setProgress: (conversationId: string, progress: ChatProgress | null) => void;
  clearProgress: (conversationId: string) => void;
  startElapsed: (conversationId: string) => void;
  clearElapsed: (conversationId: string) => void;
}

let elapsedTicker: ReturnType<typeof setInterval> | null = null;

function stopElapsedTickerIfIdle() {
  if (!elapsedTicker) return;
  if (Object.keys(useChatStore.getState().elapsedStartedAtMap).length > 0) return;
  clearInterval(elapsedTicker);
  elapsedTicker = null;
}

function ensureElapsedTicker() {
  if (elapsedTicker) return;

  elapsedTicker = setInterval(() => {
    const state = useChatStore.getState();
    const startedEntries = Object.entries(state.elapsedStartedAtMap);
    if (startedEntries.length === 0) {
      stopElapsedTickerIfIdle();
      return;
    }

    const now = performance.now();
    const elapsedMap = { ...state.elapsedMap };
    startedEntries.forEach(([conversationId, startedAt]) => {
      elapsedMap[conversationId] = Math.max(0, Math.floor((now - startedAt) / 1000));
    });
    useChatStore.setState({ elapsedMap });
  }, 1000);
}

export const useChatStore = create<ChatStore>((set) => ({
  sendingMap: {},
  streamsMap: {},
  progressMap: {},
  elapsedMap: {},
  elapsedStartedAtMap: {},
  setSending: (conversationId, isSending) =>
    set((state) => ({
      sendingMap: { ...state.sendingMap, [conversationId]: isSending },
    })),
  clearSending: (conversationId) =>
    set((state) => {
      const { [conversationId]: _removed, ...rest } = state.sendingMap;
      return { sendingMap: rest };
    }),
  setStream: (conversationId, content) =>
    set((state) => ({
      streamsMap: { ...state.streamsMap, [conversationId]: content },
    })),
  clearStream: (conversationId) =>
    set((state) => {
      const { [conversationId]: _removed, ...rest } = state.streamsMap;
      return { streamsMap: rest };
    }),
  setProgress: (conversationId, progress) =>
    set((state) => ({
      progressMap: { ...state.progressMap, [conversationId]: progress },
    })),
  clearProgress: (conversationId) =>
    set((state) => {
      const { [conversationId]: _removed, ...rest } = state.progressMap;
      return { progressMap: rest };
    }),
  startElapsed: (conversationId) => {
    set((state) => ({
      elapsedMap: { ...state.elapsedMap, [conversationId]: 0 },
      elapsedStartedAtMap: {
        ...state.elapsedStartedAtMap,
        [conversationId]: performance.now(),
      },
    }));
    ensureElapsedTicker();
  },
  clearElapsed: (conversationId) => {
    set((state) => {
      const { [conversationId]: _removedElapsed, ...elapsedMap } = state.elapsedMap;
      const { [conversationId]: _removedStartedAt, ...elapsedStartedAtMap } = state.elapsedStartedAtMap;
      return { elapsedMap, elapsedStartedAtMap };
    });
    stopElapsedTickerIfIdle();
  },
}));
