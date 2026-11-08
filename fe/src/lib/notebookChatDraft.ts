export const NOTEBOOK_DRAFT_MAX_BYTES = 120_000;

export function notebookChatDraftKey(userId: string, workspaceId: string): string {
  return `thedocai:notebook-chat-draft:v1:${encodeURIComponent(userId)}:${encodeURIComponent(workspaceId)}`;
}

export function readNotebookChatDraft(storage: Pick<Storage, 'getItem'>, key: string): string {
  try {
    const draft = storage.getItem(key) || '';
    return new TextEncoder().encode(draft).length <= NOTEBOOK_DRAFT_MAX_BYTES ? draft : '';
  } catch { return ''; }
}
