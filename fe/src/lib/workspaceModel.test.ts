import assert from 'node:assert/strict';
import test from 'node:test';
import { sourceIds, toggleSource, sameWorkspace, workspaceNavigation, studyChatUrl, memorySettingsUrl } from './workspaceModel.ts';
import { scopedStudyLaunch } from './workspaceStudy.ts';
import { advanceSession, assertCurrentSession, isCurrentSession, sessionGeneration } from './sessionScope.ts';

test('all sources omits document_ids, rather than sending an empty selection', () => assert.equal(sourceIds({ kind: 'all' }), undefined));
test('explicit empty selection is not widened to all documents', () => assert.deepEqual(sourceIds({ kind: 'selected', ids: [] }), []));
test('deselecting from all snapshots the ready source IDs', () => assert.deepEqual(toggleSource({ kind: 'all' }, 'a', ['a', 'b']), { kind: 'selected', ids: ['b'] }));
test('individual source toggles retain other selected sources', () => assert.deepEqual(toggleSource({ kind: 'selected', ids: ['a'] }, 'b', ['a', 'b']), { kind: 'selected', ids: ['a', 'b'] }));
test('source payload is a copy, not live UI state', () => {
  const selection = { kind: 'selected' as const, ids: ['a'] };
  const payload = sourceIds(selection)!;
  selection.ids.push('b');
  assert.deepEqual(payload, ['a']);
});
test('reader refuses a different workspace or absent scope', () => {
  assert.equal(sameWorkspace('a', 'b'), false);
  assert.equal(sameWorkspace('a', null), false);
  assert.equal(sameWorkspace('a', 'a'), true);
});
test('primary navigation exposes four working areas, not redundant management pages', () => assert.deepEqual(workspaceNavigation.map(item => item.path), ['/chat', '/knowledge', '/notebook', '/learning']));
test('old Study links retain run identity and action in the chat dock', () => {
  const url = new URL(studyChatUrl('?tab=quiz&run=a&section=products'), 'http://fixture.invalid');
  assert.equal(url.pathname, '/chat');
  assert.equal(url.searchParams.get('study'), '1');
  assert.equal(url.searchParams.get('run'), 'a');
  assert.equal(url.searchParams.get('tab'), 'quiz');
  assert.equal(url.searchParams.has('section'), false);
});
test('old memory links distinguish study notes from long term memory', () => {
  assert.equal(memorySettingsUrl(true), '/notebook');
  assert.equal(memorySettingsUrl(false), '/chat?memory=1');
});
test('Study launch snapshots explicit empty source selection without broadening it', () => {
  const launch = { workspaceId: 'a', documentIds: [] as string[], model: 'manual' };
  const snapshot = scopedStudyLaunch(launch, 'a');
  launch.documentIds.push('later');
  assert.deepEqual(snapshot?.documentIds, []);
  assert.equal(snapshot?.model, 'manual');
});
test('Study launch cannot borrow another workspace selection or model', () => {
  assert.equal(scopedStudyLaunch({ workspaceId: 'a', documentIds: ['a'], model: 'manual' }, 'b'), undefined);
  assert.equal(scopedStudyLaunch(undefined, 'a'), undefined);
});
test('session fence rejects obsolete completions, not the current session', () => {
  const generation = sessionGeneration();
  assert.doesNotThrow(() => assertCurrentSession(generation));
  advanceSession();
  assert.equal(isCurrentSession(generation), false);
  assert.throws(() => assertCurrentSession(generation), { name: 'AbortError' });
});
