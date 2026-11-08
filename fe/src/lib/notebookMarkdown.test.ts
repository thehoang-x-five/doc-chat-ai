import test from 'node:test';
import assert from 'node:assert/strict';
import { joinNoteMarkdown, splitNoteMarkdown } from './notebookMarkdown.ts';

test('opening a note preserves its exact original Markdown', () => {
  for (const source of ['# Tiêu đề\r\n\r\n**Nội dung**\r\n', '# Title', 'Legacy text\n\n- item', '\uFEFF# Title\nbody', '']) {
    const note = splitNoteMarkdown(source);
    assert.equal(joinNoteMarkdown(note, note.title, note.body), source);
  }
});
test('title-only edits preserve the original body', () => {
  const note = splitNoteMarkdown('# Old\n\n- unchanged\n  - child\n');
  assert.equal(joinNoteMarkdown(note, 'New', note.body), '# New\n\n- unchanged\n  - child\n');
});
test('body edits keep untouched title formatting and line ending', () => {
  const note = splitNoteMarkdown('# **Original**\r\nbody');
  assert.equal(joinNoteMarkdown(note, note.title, 'new body'), '# **Original**\r\nnew body');
});
test('legacy notes without a leading H1 remain body-only until a title is authored', () => {
  const note = splitNoteMarkdown('Text\n# Heading later');
  assert.equal(note.title, '');
  assert.equal(joinNoteMarkdown(note, '', note.body), 'Text\n# Heading later');
  assert.equal(joinNoteMarkdown(note, 'Page', note.body), '# Page\n\nText\n# Heading later');
});
test('page titles stay on one line and can be removed without losing body', () => {
  const note = splitNoteMarkdown('# Old\nBody');
  assert.equal(joinNoteMarkdown(note, 'A\nB', 'Body'), '# A B\n\nBody');
  assert.equal(joinNoteMarkdown(note, '', 'Body'), 'Body');
});
