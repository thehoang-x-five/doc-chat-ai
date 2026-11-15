export interface NotebookAssistantMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  model?: string | null;
  provider?: string | null;
  page_hash?: string;
  created_at?: string;
}

export interface NotebookAssistantHistory {
  page_key: string;
  revision: number;
  messages: NotebookAssistantMessage[];
}

export interface NotebookAssistantSaved {
  message_id: string;
  user_message_id: string;
  revision: number;
  page_hash: string;
}

export interface NotebookAssistantRequest {
  workspaceId: string;
  question: string;
  pageContent: string;
  selection: string;
  model?: string;
  outputLanguage: 'vi' | 'en';
  expectedRevision: number;
  idempotencyKey: string;
}

export function notebookAssistantScope(principal: string, generation: number, workspace: string, page: string) {
  return JSON.stringify([principal, generation, workspace, page]);
}

export async function notebookAssistantPageHash(content: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(content));
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
}

export function notebookAssistantRequest(payload: NotebookAssistantRequest) {
  if (!payload.workspaceId || !payload.idempotencyKey || !Number.isSafeInteger(payload.expectedRevision) || payload.expectedRevision < 0) throw new Error('Invalid notebook assistant scope or revision.');
  if (!payload.question.trim() || payload.question.length > 900) throw new Error('Question must contain 1-900 characters.');
  if (payload.pageContent.length > 60000) throw new Error('Page exceeds 60,000 characters. Split the page before sending.');
  if (payload.selection.length > 20000) throw new Error('Selection exceeds 20,000 characters. Select a shorter passage.');
  if (!['vi', 'en'].includes(payload.outputLanguage)) throw new Error('Invalid output language.');
  return {
    workspace_id: payload.workspaceId, question: payload.question, page_content: payload.pageContent,
    selection: payload.selection, model: payload.model, output_language: payload.outputLanguage,
    expected_revision: payload.expectedRevision, idempotency_key: payload.idempotencyKey,
  };
}

export function parseNotebookAssistantHistory(value: unknown, pageKey: string): NotebookAssistantHistory {
  const data = value as NotebookAssistantHistory | null;
  if (!data || data.page_key !== pageKey || !Number.isSafeInteger(data.revision) || data.revision < 0 || !Array.isArray(data.messages)) throw new Error('Invalid notebook assistant history.');
  const ids = new Set<string>();
  for (const message of data.messages) {
    if (!message || typeof message.id !== 'string' || !message.id || ids.has(message.id)
      || !['user', 'assistant'].includes(message.role) || typeof message.content !== 'string'
      || ['model', 'provider', 'page_hash', 'created_at'].some(key => {
        const field = message[key as keyof NotebookAssistantMessage];
        return field !== undefined && field !== null && typeof field !== 'string';
      })) throw new Error('Invalid notebook assistant message.');
    ids.add(message.id);
  }
  return data;
}

export function isNotebookAssistantSaved(value: unknown, expectedRevision: number): value is NotebookAssistantSaved {
  const saved = value as NotebookAssistantSaved | null;
  return Boolean(saved && typeof saved.message_id === 'string' && saved.message_id
    && typeof saved.user_message_id === 'string' && saved.user_message_id
    && Number.isSafeInteger(saved.revision) && saved.revision > expectedRevision
    && typeof saved.page_hash === 'string' && saved.page_hash);
}

export function notebookAssistantTurnComplete(content: string, saved: NotebookAssistantSaved | null, done: boolean, failed: boolean) {
  return Boolean(content.trim() && saved && done && !failed);
}

// Hashes from older histories need not use the current hash format. Unknown provenance always asks.
export function notebookAssistantNeedsConfirmation(current: string, source?: { snapshot?: string; pageHash?: string }, currentHash?: string) {
  if (source?.snapshot !== undefined) return current !== source.snapshot;
  return !source?.pageHash || !currentHash || source.pageHash !== currentHash;
}
