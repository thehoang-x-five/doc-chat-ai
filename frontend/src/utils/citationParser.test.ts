import assert from 'node:assert/strict';
import test from 'node:test';
import { parseCitations } from './citationParser.ts';

const sources = [
  { document_title: 'Calculus.pdf', display_index: 1, chunk_id: 'a', quote: 'A derivative is a rate of change.' },
  { document_title: 'Biology.pdf', display_index: 3, chunk_id: 'b', quote: 'A plant has leaves.' },
];

test('retrieval results without explicit attribution cannot fabricate citations', () => {
  const result = parseCitations('A derivative is a rate of change.', sources);
  assert.equal(result.citationMap.size, 0);
  assert.equal(result.parsedContent, 'A derivative is a rate of change.');
});

test('sparse source numbers never fall back to an unrelated array position', () => {
  const result = parseCitations('Claim [2]. Real claim [3].', sources);
  assert.equal(result.citationMap.size, 1);
  assert.equal(result.citationMap.get(1)?.citationData?.chunk_id, 'b');
  assert.equal(result.parsedContent, 'Claim . Real claim [1].');
});

test('unknown file titles cannot be matched by page alone', () => {
  const result = parseCitations('Claim [Unknown.pdf, page 1]', sources.map(s => ({ ...s, page_number: 1 })));
  assert.equal(result.citationMap.size, 0);
});

test('code, array indexes and numbered Markdown links are not sources', () => {
  for (const value of ['`array[1]`', '```js\narray[1]\n```', '[1](https://example.org)']) {
    const result = parseCitations(value, sources);
    assert.equal(result.citationMap.size, 0);
    assert.equal(result.parsedContent, value);
  }
});

test('grouped citations keep their source identity after first-appearance numbering', () => {
  const result = parseCitations('Claims [3; 1]. Again [3].', sources);
  assert.equal(result.citationMap.get(1)?.citationData?.chunk_id, 'b');
  assert.equal(result.citationMap.get(2)?.citationData?.chunk_id, 'a');
  assert.equal(result.parsedContent, 'Claims [1] [2]. Again [1].');
});

test('named and numbered citations cannot overwrite each others source identity', () => {
  const result = parseCitations('Plant [Biology.pdf, page 1]. Derivative [1].', sources);
  assert.equal(result.citationMap.get(1)?.citationData?.chunk_id, 'b');
  assert.equal(result.citationMap.get(2)?.citationData?.chunk_id, 'a');
});

test('literal masking markers and unbounded page ranges cannot corrupt or stall content', () => {
  const value = 'Marker @@CITATION_CODE_0@@ and `array[1]`.';
  assert.equal(parseCitations(value, sources).parsedContent, value);
  const result = parseCitations('Claim [Calculus.pdf, page 1-999999999]', sources);
  assert.deepEqual(result.citationMap.get(1)?.pageNumbers, []);
});
