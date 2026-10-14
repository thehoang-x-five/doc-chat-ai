import { create } from 'zustand';
import { createJSONStorage, persist } from 'zustand/middleware';

export interface TransformationsUiSnapshot {
  selectedModel: string;
  outputLanguage?: 'vi' | 'en';
  selectedDocumentIds: string[];
  selectedCategoryId: string | null;
  sourceSearch: string;
  manualText: string;
  activeAction: string;
  summaryLevel: string;
  instruction: string;
  count: number;
  mockExamChoiceCount: number;
  mockExamEssayCount: number;
  selectedOutputId: string | null;
}

interface TransformationsStore {
  workspaceState: Record<string, TransformationsUiSnapshot>;
  saveWorkspaceState: (workspaceId: string, snapshot: TransformationsUiSnapshot) => void;
}

export const useTransformationsStore = create<TransformationsStore>()(
  persist(
    (set) => ({
      workspaceState: {},
      saveWorkspaceState: (workspaceId, snapshot) =>
        set((state) => ({
          workspaceState: {
            ...state.workspaceState,
            [workspaceId]: snapshot,
          },
        })),
    }),
    {
      name: 'transformations-ui-session',
      storage: createJSONStorage(() => sessionStorage),
    }
  )
);
