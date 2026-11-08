import assert from 'node:assert/strict';
import test from 'node:test';
import { isSourceReady, sourceBusy, sourceGroups, sourceStatus, sourceProgress, normalizeSourceSearch, selectSourceGroup } from './sourceLibrary.ts';
import type { Document, Category } from './api';

const doc = (status: Document['status'], step = '', categoryId?: string) => ({ id: status + step, status, processingStep: step, categoryId }) as Document;
test('enrichment status is not invented from generic readiness', () => {
  assert.equal(sourceStatus(doc('READY_BASIC')), 'ready');
  assert.equal(sourceStatus(doc('READY_ENRICHED')), 'enriched');
  assert.equal(sourceStatus(doc('READY_BASIC', 'ENRICHMENT_QUEUED')), 'enriching');
  assert.equal(sourceStatus(doc('READY_BASIC', 'ENRICHMENT_FAILED')), 'failed');
  assert.equal(sourceStatus(doc('ARCHIVED')), 'archived');
  assert.equal(sourceStatus(doc('INDEXING')), 'processing');
});
test('basic evidence remains selectable while graph enrichment is pending', () => {
  const basic = doc('READY_BASIC', 'STRICT_NEO4J enrichment queued');
  assert.equal(isSourceReady(basic), true);
  assert.equal(sourceBusy(basic), true);
  assert.equal(isSourceReady(doc('FAILED')), false);
});
test('deleted or unknown label IDs render as unlabelled', () => {
  const documents = [doc('READY', '', 'known'), doc('READY_BASIC', '', 'deleted'), doc('NEW')];
  const result = sourceGroups(documents, [{ id: 'known' }] as Category[]);
  assert.deepEqual(result.categories[0].documents, [documents[0]]);
  assert.deepEqual(result.unlabelled, documents.slice(1));
});
test('group checkbox changes explicit source selection without hidden category filters', () => {
  assert.deepEqual(selectSourceGroup({ kind: 'all' }, ['a', 'not-ready'], ['a', 'b']), { kind: 'selected', ids: ['b'] });
  assert.deepEqual(selectSourceGroup({ kind: 'selected', ids: ['b'] }, ['a', 'not-ready'], ['a', 'b']), { kind: 'selected', ids: ['b', 'a'] });
  assert.deepEqual(selectSourceGroup({ kind: 'selected', ids: [] }, [], ['a']), { kind: 'selected', ids: [] });
});
test('Vietnamese label search is accent insensitive, including D-stroke', () => {
  assert.equal(normalizeSourceSearch('Đồ án & Quản lý'), 'do an & quan ly');
});
test('progress uses finite backend values, clamps ranges and keeps unknown indeterminate', () => {
  assert.equal(sourceProgress({ processingProgress: 65 }), 65);
  assert.equal(sourceProgress({ processingProgress: -5 }), 0);
  assert.equal(sourceProgress({ processingProgress: 150 }), 100);
  for (const value of [undefined, NaN, Infinity]) assert.equal(sourceProgress({ processingProgress: value }), undefined);
});
