import assert from 'node:assert/strict';
import { test } from 'node:test';
import { NOTE_COVERS, NOTE_ICONS, normalizeNoteAppearance, noteAppearanceKey, noteDisplay, readNoteAppearances } from './noteAppearance.ts';

test('appearance only accepts allowlisted icons and solid colors', () => {
  assert.deepEqual(normalizeNoteAppearance({ cover: 'url(https://example.invalid/track)', icon: '<img onerror=alert(1)>' }), {});
  assert.deepEqual(normalizeNoteAppearance({ cover: NOTE_COVERS[0], icon: NOTE_ICONS[0], content: 'not presentation' }), { cover: NOTE_COVERS[0], icon: NOTE_ICONS[0] });
  assert.deepEqual(normalizeNoteAppearance(null), {});
});
test('appearance keys isolate workspace and principal', () => {
  assert.notEqual(noteAppearanceKey('a', 'b'), noteAppearanceKey('b', 'a'));
  assert.notEqual(noteAppearanceKey('a:b', 'c'), noteAppearanceKey('a', 'b:c'));
});
test('invalid local storage never breaks notebook', () => {
  for (const raw of ['null', '[1]', 'invalid']) assert.deepEqual(readNoteAppearances({ getItem: () => raw }, 'test'), {});
  assert.deepEqual(readNoteAppearances({ getItem: () => { throw new Error('unavailable'); } }, 'test'), {});
  assert.deepEqual(readNoteAppearances({ getItem: () => JSON.stringify({ 12: { icon: NOTE_ICONS[0] }, bad: { cover: NOTE_COVERS[0] } }) }, 'test'), { 12: { icon: NOTE_ICONS[0] } });
});
test('card previews do not rewrite source and tolerate empty titles', () => {
  assert.deepEqual(noteDisplay('# Test\r\n\r\n**Hello** [world](https://example.invalid)', 'Untitled'), { title: 'Test', preview: 'Hello world' });
  assert.deepEqual(noteDisplay('', 'Untitled'), { title: 'Untitled', preview: '' });
});
