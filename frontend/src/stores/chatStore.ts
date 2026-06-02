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
  setSending: (conversationId: string, isSending: boolean) => void;
  clearSending: (conversationId: string) => void;
  setStream: (conversationId: string, content: string) => void;
  clearStream: (conversationId: string) => void;
  setProgress: (conversationId: string, progress: ChatProgress | null) => void;
  clearProgress: (conversationId: string) => void;
  setElapsed: (conversationId: string, elapsedSeconds: number) => void;
  clearElapsed: (conversationId: string) => void;
}

export const useChatStore = create<ChatStore>((set) => ({
  sendingMap: {},
  streamsMap: {},
  progressMap: {},
  elapsedMap: {},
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
  setElapsed: (conversationId, elapsedSeconds) =>
    set((state) => ({
      elapsedMap: { ...state.elapsedMap, [conversationId]: elapsedSeconds },
    })),
  clearElapsed: (conversationId) =>
    set((state) => {
      const { [conversationId]: _removed, ...rest } = state.elapsedMap;
      return { elapsedMap: rest };
    }),
}));
