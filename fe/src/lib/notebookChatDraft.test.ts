import assert from 'node:assert/strict';
import test from 'node:test';
import { NOTEBOOK_DRAFT_MAX_BYTES, notebookChatDraftKey, readNotebookChatDraft } from './notebookChatDraft.ts';

test('Chat notebook drafts are isolated by principal and workspace', () => {
  assert.notEqual(notebookChatDraftKey('user', 'one'), notebookChatDraftKey('user', 'two'));
  assert.notEqual(notebookChatDraftKey('one', 'ws'), notebookChatDraftKey('two', 'ws'));
  assert.notEqual(notebookChatDraftKey('a:b', 'c'), notebookChatDraftKey('a', 'b:c'));
});
test('drafts preserve exact Markdown without interpreting HTML or formulas', () => {
  const draft = '# Ghi chú\n\n**Ví dụ** $x^2$\n<script>not executed</script>';
  assert.equal(readNotebookChatDraft({ getItem: () => draft }, 'key'), draft);
});
test('unavailable or oversized draft storage cannot break Chat', () => {
  assert.equal(readNotebookChatDraft({ getItem: () => { throw new Error('Blocked'); } }, 'key'), '');
  assert.equal(readNotebookChatDraft({ getItem: () => null }, 'key'), '');
  assert.equal(readNotebookChatDraft({ getItem: () => 'ấ'.repeat(NOTEBOOK_DRAFT_MAX_BYTES) }, 'key'), '');
});
