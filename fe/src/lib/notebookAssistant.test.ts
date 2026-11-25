import assert from 'node:assert/strict';
import test from 'node:test';
import { createHash } from 'node:crypto';
import { isNotebookAssistantSaved, notebookAssistantNeedsConfirmation, notebookAssistantPageHash, notebookAssistantRequest, notebookAssistantScope, notebookAssistantTurnComplete, parseNotebookAssistantHistory, type NotebookAssistantRequest } from './notebookAssistant.ts';

const payload: NotebookAssistantRequest = {
  workspaceId: 'workspace', question: 'Follow up?', pageContent: '# Exact page\n\n**Text**', selection: '**Text**',
  model: 'chosen-model', outputLanguage: 'vi', expectedRevision: 4, idempotencyKey: 'turn-key',
};
const saved = { message_id: 'answer', user_message_id: 'question', revision: 5, page_hash: 'opaque-server-hash' };

test('explicit notebook image is bounded raster input and reload accepts real image citations', () => {
  const image = { data: 'YQ==', mimeType: 'image/png' };
  const request = notebookAssistantRequest({ ...payload, image });
  assert.equal(request.has_image, true);
  assert.equal(request.image_mime_type, image.mimeType);
  assert.equal(request.image_data, image.data);
  assert.throws(() => notebookAssistantRequest({ ...payload, image: { data: 'https://example.test/image', mimeType: 'image/png' } }));
  assert.throws(() => notebookAssistantRequest({ ...payload, image: { data: image.data, mimeType: 'image/svg+xml' } }));
  const history = { page_key: 'note-1', revision: 1, messages: [
    { id: 'user', role: 'user', content: 'Describe image', attached_image: 'data:image/png;base64,YQ==' },
    { id: 'assistant', role: 'assistant', content: 'Visible detail [1].', citations: [
      { modality: 'image', evidence_id: 'verified-image', document_title: 'User attached image', display_index: 1, document_id: null, chunk_id: null }] },
  ] };
  assert.equal(parseNotebookAssistantHistory(history, 'note-1'), history);
  assert.throws(() => parseNotebookAssistantHistory({ ...history, messages: [{ ...history.messages[0], attached_image: 'https://example.test/private.png' }] }, 'note-1'));
});

test('assistant scope includes principal, session, workspace and page without delimiter collisions', () => {
  const key = notebookAssistantScope('user', 2, 'workspace', 'note-1');
  assert.notEqual(key, notebookAssistantScope('other', 2, 'workspace', 'note-1'));
  assert.notEqual(key, notebookAssistantScope('user', 3, 'workspace', 'note-1'));
  assert.notEqual(key, notebookAssistantScope('user', 2, 'other', 'note-1'));
  assert.notEqual(key, notebookAssistantScope('user', 2, 'workspace', 'draft-uuid'));
  assert.notEqual(notebookAssistantScope('a:b', 2, 'c', 'note-1'), notebookAssistantScope('a', 2, 'b:c', 'note-1'));
});

test('assistant request matches the backend wire contract, preserving context and explicit model/language/CAS', () => {
  assert.deepEqual(notebookAssistantRequest(payload), {
    workspace_id: 'workspace', question: 'Follow up?', page_content: '# Exact page\n\n**Text**', selection: '**Text**',
    model: 'chosen-model', output_language: 'vi', expected_revision: 4, idempotency_key: 'turn-key',
  });
  assert.equal(notebookAssistantRequest({ ...payload, model: undefined, outputLanguage: 'en', expectedRevision: 0 }).model, undefined);
});

test('notebook sources are explicit and bounded, never an all-workspace fallback', () => {
  const id = '6572b09d-7672-43d1-805f-4da139164479';
  assert.equal('document_ids' in notebookAssistantRequest(payload), false);
  assert.equal('document_ids' in notebookAssistantRequest({ ...payload, documentIds: [] }), false);
  assert.deepEqual(notebookAssistantRequest({ ...payload, documentIds: [id] }).document_ids, [id]);
  for (const documentIds of [[id, id], ['foreign-id'], Array(21).fill(id)]) {
    assert.throws(() => notebookAssistantRequest({ ...payload, documentIds }));
  }
});

test('assistant rejects oversized context without silently truncating the source snapshot', () => {
  assert.doesNotThrow(() => notebookAssistantRequest({ ...payload, question: 'q'.repeat(900), pageContent: 'p'.repeat(60000), selection: 's'.repeat(20000) }));
  for (const patch of [{ question: 'q'.repeat(901) }, { pageContent: 'p'.repeat(60001) }, { selection: 's'.repeat(20001) }, { question: '  ' }, { expectedRevision: -1 }, { expectedRevision: 1.5 }, { idempotencyKey: '' }, { workspaceId: '' }]) {
    assert.throws(() => notebookAssistantRequest({ ...payload, ...patch }));
  }
});

test('history accepts ordered durable messages for the exact page, including empty revision zero', () => {
  const history = { page_key: 'note-7', revision: 5, messages: [
    { id: 'question', role: 'user', content: 'Follow up?' },
    { id: 'answer', role: 'assistant', content: 'Answer', model: 'chosen-model', provider: 'provider', page_hash: saved.page_hash, created_at: '2026-11-14T00:00:00Z' },
  ] };
  assert.equal(parseNotebookAssistantHistory(history, 'note-7'), history);
  assert.deepEqual(parseNotebookAssistantHistory({ page_key: 'draft-uuid', revision: 0, messages: [] }, 'draft-uuid').messages, []);
  assert.throws(() => parseNotebookAssistantHistory(history, 'note-8'));
  for (const revision of [-1, 0.5, null]) assert.throws(() => parseNotebookAssistantHistory({ ...history, revision }, 'note-7'));
  for (const messages of [[null], [{ id: 'a', role: 'system', content: 'private' }], [{ id: 'a', role: 'assistant', content: 4 }], [{ id: 'a', role: 'assistant', content: '', page_hash: 4 }], [history.messages[0], history.messages[0]]]) {
    assert.throws(() => parseNotebookAssistantHistory({ ...history, messages }, 'note-7'));
  }
});

test('saved receipt must carry both message IDs, an advancing revision and page hash', () => {
  assert.equal(isNotebookAssistantSaved(saved, 4), true);
  for (const patch of [{ message_id: '' }, { user_message_id: '' }, { revision: 4 }, { revision: -1 }, { revision: 5.5 }, { page_hash: '' }]) {
    assert.equal(isNotebookAssistantSaved({ ...saved, ...patch }, 4), false);
  }
  assert.equal(isNotebookAssistantSaved(null, 4), false);
});

test('partial tokens, done without saved, saved without done and errors never become completed answers', () => {
  assert.equal(notebookAssistantTurnComplete('Answer', saved, true, false), true);
  assert.equal(notebookAssistantTurnComplete('Answer', null, false, false), false);
  assert.equal(notebookAssistantTurnComplete('Answer', null, true, false), false);
  assert.equal(notebookAssistantTurnComplete('Answer', saved, false, false), false);
  assert.equal(notebookAssistantTurnComplete('Answer', saved, true, true), false);
  assert.equal(notebookAssistantTurnComplete('  ', saved, true, false), false);
});

test('insertion uses exact source snapshot or known hash; missing provenance conservatively confirms', () => {
  assert.equal(notebookAssistantNeedsConfirmation('page', { snapshot: 'page' }), false);
  assert.equal(notebookAssistantNeedsConfirmation('page\n', { snapshot: 'page' }), true);
  assert.equal(notebookAssistantNeedsConfirmation('', { snapshot: '' }), false);
  assert.equal(notebookAssistantNeedsConfirmation('changed', { snapshot: 'page', pageHash: 'hash' }, 'hash'), true);
  assert.equal(notebookAssistantNeedsConfirmation('page', { pageHash: 'same' }, 'same'), false);
  assert.equal(notebookAssistantNeedsConfirmation('page', { pageHash: 'old' }, 'new'), true);
  assert.equal(notebookAssistantNeedsConfirmation('page', { pageHash: 'opaque' }), true);
  assert.equal(notebookAssistantNeedsConfirmation('page'), true);
});

test('page hash matches backend SHA-256 of raw UTF-8 content, without Markdown/whitespace normalization', async () => {
  for (const page of ['', '# Page\n\nText  ', 'Tiếng Việt 😀\n', 'a\r\nb']) {
    assert.equal(await notebookAssistantPageHash(page), createHash('sha256').update(page, 'utf8').digest('hex'));
  }
  assert.notEqual(await notebookAssistantPageHash('a\r\nb'), await notebookAssistantPageHash('a\nb'));
});
