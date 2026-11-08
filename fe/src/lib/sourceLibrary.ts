import type { Category, Document } from './api';
import type { SourceSelection } from './workspaceModel';

export const isSourceReady = (doc: Pick<Document, 'status'>) => ['READY', 'READY_BASIC', 'READY_ENRICHED', 'indexed'].includes(doc.status);
export const sourceBusy = (doc: Pick<Document, 'status' | 'processingStep'>) => ['NEW', 'UPLOADING', 'INDEXING', 'pending', 'processing'].includes(doc.status)
  || (doc.status === 'READY_BASIC' && /ENRICHMENT/i.test(doc.processingStep || '') && /QUEUED|RETRYING|LOADING|PREPARING|INITIALIZING|BUILDING/i.test(doc.processingStep || ''));
export function sourceStatus(doc: Pick<Document, 'status' | 'processingStep'>): 'enriched' | 'enriching' | 'ready' | 'processing' | 'failed' | 'archived' | 'queued' {
  if (doc.status === 'READY_ENRICHED') return 'enriched';
  if (doc.status === 'READY_BASIC' && sourceBusy(doc)) return 'enriching';
  if (doc.status === 'READY_BASIC' && /ENRICHMENT.*(FAILED|SKIPPED)|STRICT_NEO4J/i.test(doc.processingStep || '')) return 'failed';
  if (isSourceReady(doc)) return 'ready';
  if (doc.status === 'FAILED' || doc.status === 'error' || doc.status === 'CANCELED') return 'failed';
  if (doc.status === 'ARCHIVED') return 'archived';
  if (doc.status === 'INDEXING' || doc.status === 'processing') return 'processing';
  return 'queued';
}
export const normalizeSourceSearch = (value: string) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();
export function sourceProgress(doc: Pick<Document, 'processingProgress'>): number | undefined {
  const value = doc.processingProgress;
  return typeof value === 'number' && Number.isFinite(value) ? Math.max(0, Math.min(100, value)) : undefined;
}
export function sourceGroups(documents: Document[], categories: Category[]) {
  const ids = new Set(categories.map(row => row.id));
  return { categories: categories.map(category => ({ category, documents: documents.filter(doc => doc.categoryId === category.id) })),
    unlabelled: documents.filter(doc => !doc.categoryId || !ids.has(doc.categoryId)) };
}
export function selectSourceGroup(selection: SourceSelection, ids: string[], readyIds: string[]): SourceSelection {
  const allowed = ids.filter(id => readyIds.includes(id));
  const selected = new Set(selection.kind === 'all' ? readyIds : selection.ids.filter(id => readyIds.includes(id)));
  const remove = allowed.length > 0 && allowed.every(id => selected.has(id));
  for (const id of allowed) { if (remove) selected.delete(id); else selected.add(id); }
  return { kind: 'selected', ids: [...selected] };
}
