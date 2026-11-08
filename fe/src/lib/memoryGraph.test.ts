import assert from 'node:assert/strict';
import test from 'node:test';
import { buildMemoryGraph, memoryNeighbours, remainingMemorySelection } from './memoryGraph.ts';

test('memory graph retains typed identity, direction and exact predicates', () => {
  const graph = buildMemoryGraph([
    { subjectName: 'Ada', subjectType: 'person', predicate: 'studies', objectName: 'Graphs', objectType: 'concept' },
    { subjectName: 'Ada', subjectType: 'person', predicate: 'studies', objectName: 'Graphs', objectType: 'concept' },
    { subjectName: 'Ada', subjectType: 'concept', predicate: 'related_to', objectName: 'Graphs', objectType: 'concept' },
    { subjectName: ' ', predicate: 'bad', objectName: 'Invalid' },
  ]);
  assert.equal(graph.nodes.length, 3);
  assert.equal(graph.edges.length, 2);
  assert.equal(graph.nodes.filter(n => n.label === 'Ada').length, 2);
  assert.equal(graph.edges[0].predicate, 'studies');
  const selected = graph.nodes.find(n => n.label === 'Ada' && n.type === 'person')!;
  assert.equal(memoryNeighbours(graph.edges, selected.id)?.size, 2);
  assert.equal(memoryNeighbours(graph.edges, null), null);
});

test('graph coordinates are deterministic, finite and inside fitted bounds', () => {
  const triples = Array.from({ length: 150 }, (_, i) => ({ subjectName: 'User', predicate: 'likes', objectName: `Topic ${i}` }));
  const a = buildMemoryGraph(triples), b = buildMemoryGraph(triples);
  assert.deepEqual(a, b);
  for (const n of a.nodes) {
    assert(Number.isFinite(n.x) && Number.isFinite(n.y));
    assert(Math.hypot(n.x, n.y) < a.radius);
  }
  assert.equal(buildMemoryGraph([]).nodes.length, 0);
});

test('self links remain real edges; no extra entity nodes are invented', () => {
  const graph = buildMemoryGraph([{ subjectName: 'A', predicate: 'knows', objectName: 'A' }]);
  assert.equal(graph.nodes.length, 1);
  assert.equal(graph.edges.length, 1);
  assert.equal(graph.nodes[0].degree, 1);
});

test('partial deletion only clears acknowledged IDs and keeps failed selection', () => {
  assert.deepEqual(remainingMemorySelection([1, 2, 3], [2, 99]), [1, 3]);
  assert.deepEqual(remainingMemorySelection([1], []), [1]);
  assert.deepEqual(remainingMemorySelection([1], [1]), []);
});
