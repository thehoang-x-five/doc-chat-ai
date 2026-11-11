import assert from 'node:assert/strict';
import test from 'node:test';
import { agentColor, agentInitials } from './agentIdentity.ts';

test('Agent fallback identity stays deterministic across history reloads', () => {
  const agent = { id: 'actor-beta', name: 'Beta independent' };
  assert.equal(agentColor(agent), agentColor({ ...agent }));
  assert.equal(agentInitials(agent.name), 'BI');
  assert.equal(agentInitials('  '), 'A');
  assert.equal(agentInitials('Thế Hoàng'), 'TH');
});

test('only validated color tokens can override the identity palette', () => {
  const agent = { id: 'actor-alpha', name: 'Alpha' };
  assert.equal(agentColor({ ...agent, appearance: { color: '#0369a1' } }), '#0369a1');
  for (const color of ['red', 'url(https://example.invalid)', '#abcdef;background:red']) {
    assert.equal(agentColor({ ...agent, appearance: { color } }), agentColor(agent));
  }
});
