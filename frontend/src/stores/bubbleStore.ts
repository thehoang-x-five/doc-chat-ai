import { create } from 'zustand';

export type BubbleMode = 'rag_only' | 'hybrid' | 'llm_only';

interface BubbleState {
  // Core state
  conversationId: string | null;
  workspaceId: string | null;
  conversationTitle: string;
  isOpen: boolean;
  isMinimized: boolean;

  // Settings inherited from conversation
  model: string;
  mode: BubbleMode;

  // Actions
  openBubble: (params: {
    conversationId: string;
    workspaceId: string;
    title?: string;
    model?: string;
    mode?: BubbleMode;
  }) => void;
  closeBubble: () => void;
  toggleMinimize: () => void;
  setMinimized: (minimized: boolean) => void;
}

export const useBubbleStore = create<BubbleState>((set) => ({
  conversationId: null,
  workspaceId: null,
  conversationTitle: 'Chat',
  isOpen: false,
  isMinimized: false,
  model: 'auto',
  mode: 'hybrid',

  openBubble: ({ conversationId, workspaceId, title, model, mode }) =>
    set({
      conversationId,
      workspaceId,
      conversationTitle: title || 'Chat',
      isOpen: true,
      isMinimized: false,
      model: model || 'auto',
      mode: (mode as BubbleMode) || 'hybrid',
    }),

  closeBubble: () =>
    set({
      isOpen: false,
      isMinimized: false,
      conversationId: null,
      workspaceId: null,
    }),

  toggleMinimize: () =>
    set((state) => ({ isMinimized: !state.isMinimized })),

  setMinimized: (minimized) =>
    set({ isMinimized: minimized }),
}));
