import test from 'node:test';
import assert from 'node:assert/strict';
import { publicSourceUrl, sourcePolicyLabel } from './sourcePolicy.ts';
import type { SourcePolicy } from './api';

const policy: SourcePolicy = { version: 'shared-evidence:v1', state: 'supported', basis: 'sources', next_action: 'answer' };
test('source labels never turn support counts into accuracy percentages', () => {
  for (const state of ['supported', 'partial', 'missing', 'conflict', 'unavailable', 'error'] as const) {
    const label = sourcePolicyLabel({ ...policy, state }, true);
    assert.ok(label.length > 0 && !label.includes('%'));
  }
  assert.match(sourcePolicyLabel({ ...policy, basis: 'background' }, false), /Not source verified/);
});
test('only non-credentialed HTTPS sources are clickable', () => {
  assert.equal(publicSourceUrl('https://example.com/paper'), 'https://example.com/paper');
  for (const value of ['javascript:alert(1)', 'http://example.com', 'https://user:secret@example.com', 'data:text/html,test', 'bad url']) {
    assert.equal(publicSourceUrl(value), undefined);
  }
});
