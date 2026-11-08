export type StudyLaunch = {
  workspaceId: string;
  documentIds: string[];
  model: string;
  conversationId?: string;
};

export type StudyViewState = { hasTabs: boolean; active: boolean };

export type StudyActivity = { id: string; kind: string; title?: string };

export function scopedStudyLaunch(launch: StudyLaunch | undefined, workspaceId: string): StudyLaunch | undefined {
  if (!launch || launch.workspaceId !== workspaceId) return undefined;
  return { ...launch, documentIds: [...launch.documentIds] };
}
