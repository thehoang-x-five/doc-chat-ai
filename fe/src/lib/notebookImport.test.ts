import assert from 'node:assert/strict';
import test from 'node:test';
import { strToU8, zipSync } from 'fflate';
import { validateNoteDocx, wordTextToNote, NOTE_TEXT_LIMIT, NOTE_WORD_LIMIT } from './notebookImport.ts';

const entries = { '[Content_Types].xml': strToU8('<Types/>'), 'word/document.xml': strToU8('<document/>') };
test('Word import accepts bounded DOCX packages, not renamed text or ZIPs', () => {
  assert.doesNotThrow(() => validateNoteDocx(zipSync(entries)));
  assert.throws(() => validateNoteDocx(strToU8('not word')));
  assert.throws(() => validateNoteDocx(zipSync({ 'random.txt': strToU8('text') })));
  assert.throws(() => validateNoteDocx(new Uint8Array(NOTE_WORD_LIMIT + 1)));
});
test('Word import rejects macros, embedded objects, too many entries and bombs', () => {
  for (const name of ['word/vbaProject.bin', 'word/embeddings/file.bin', 'word/activeX/object.xml', '../bad.xml']) {
    assert.throws(() => validateNoteDocx(zipSync({ ...entries, [name]: strToU8('bad') })));
  }
  assert.throws(() => validateNoteDocx(zipSync({ ...entries, 'word/padding.xml': new Uint8Array(500000) })));
  assert.throws(() => validateNoteDocx(zipSync({ ...entries, ...Object.fromEntries(Array.from({ length: 201 }, (_, i) => [`${i}.xml`, strToU8('x')])) })));
});
test('Word text stays literal, preserves paragraphs and rejects empty or large output', () => {
  const result = wordTextToNote('Tiếng Việt\n\n<script>alert(1)</script>\n[x](javascript:bad)', 'Bài học.docx');
  assert.ok(result.startsWith('# Bài học\n\nTiếng Việt\n\n'));
  assert.ok(!result.includes('<script>') && !result.includes('[x]('));
  assert.throws(() => wordTextToNote('   ', 'blank.docx'));
  assert.throws(() => wordTextToNote('a\u0000b', 'bad.docx'));
  assert.throws(() => wordTextToNote('a'.repeat(NOTE_TEXT_LIMIT), 'large.docx'));
});
