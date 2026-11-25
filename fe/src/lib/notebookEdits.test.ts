import assert from 'node:assert/strict';
import test from 'node:test';
import { exactNoteAnchor, previewNoteProposal, type NoteProposal } from './notebookEdits.ts';

const text = 'A \u{1f642} old\n  child preserved';
const proposal: NoteProposal = { id: 'fixture', status: 'pending', operation: 'replace', anchor_version: 'page-codepoint:v1',
  ...exactNoteAnchor(text, 'old', 'replace'), original: 'old', replacement: 'new' };
test('codepoint anchors agree with Python without modifying child content', () => {
  assert.deepEqual(exactNoteAnchor(text, 'old', 'replace'), { start: 4, end: 7 });
  assert.equal(previewNoteProposal(text, proposal), 'A \u{1f642} new\n  child preserved');
});
test('ambiguous, missing, changed and invalid anchors fail closed', () => {
  assert.throws(() => exactNoteAnchor('same same', 'same', 'replace'), /AMBIGUOUS/);
  assert.throws(() => exactNoteAnchor(text, '', 'delete'), /MISSING/);
  assert.throws(() => previewNoteProposal('edited page', proposal), /ANCHOR_CHANGED/);
  assert.throws(() => previewNoteProposal(text, { ...proposal, start: -1 }), /ANCHOR/);
  assert.throws(() => previewNoteProposal(text, { ...proposal, start: .5 }), /ANCHOR/);
  assert.throws(() => previewNoteProposal(text, { ...proposal, anchor_version: undefined }), /ANCHOR/);
});
test('comment only records feedback, delete is exact, insert preserves all existing content', () => {
  assert.equal(previewNoteProposal(text, { ...proposal, operation: 'comment' }), text);
  assert.equal(previewNoteProposal(text, { ...proposal, operation: 'delete' }), 'A \u{1f642} \n  child preserved');
  assert.equal(previewNoteProposal(text, { ...proposal, ...exactNoteAnchor(text, '', 'insert'), original: '', operation: 'insert', replacement: '\nnew' }), text + '\nnew');
});
test('deleting the whole page and oversized edits cannot be previewed as valid', () => {
  assert.throws(() => previewNoteProposal(text, { ...proposal, start: 0, end: Array.from(text).length, original: text, operation: 'delete' }), /SIZE/);
  assert.throws(() => previewNoteProposal(text, { ...proposal, replacement: 'x'.repeat(60001) }), /SIZE/);
});
