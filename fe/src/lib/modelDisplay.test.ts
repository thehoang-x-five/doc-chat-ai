import assert from 'node:assert/strict';
import test from 'node:test';
import type { AIModel } from './api.ts';
import { getCapacityNotice, getDisplayModels, getModelDisplayName, getSelectedModel, getSelectedModelName } from './modelDisplay.ts';

const makeModel = (id: string, upstreamId = id, provider = 'cloudcode'): AIModel => ({
  id,
  displayId: id,
  upstreamId,
  isAlias: id !== upstreamId,
  name: id,
  provider,
  type: 'thinking',
  available: true,
});

test('uses the exact upstream model when the same provider reports both routes', () => {
  const alias = makeModel('gemini-3.1-pro-high', 'gemini-pro-agent');
  const direct = makeModel('gemini-pro-agent');
  const models = [alias, direct];

  assert.deepEqual(getDisplayModels(models), [direct]);
  assert.equal(getSelectedModel(alias.id, models), direct);
});

test('keeps aliases without a direct row and never matches a different provider', () => {
  const alias = makeModel('legacy-route', 'real-route');
  const otherProvider = makeModel('real-route', 'real-route', 'gemini');
  const models = [alias, otherProvider];

  assert.deepEqual(getDisplayModels(models), models);
  assert.equal(getSelectedModel(alias.id, models), alias);
  assert.equal(getSelectedModel('missing', models), undefined);
});

test('removes only the redundant provider suffix from a model name', () => {
  assert.equal(getModelDisplayName({ ...makeModel('id'), name: 'Gemini Flash (CloudCode)' }), 'Gemini Flash');
  assert.equal(getModelDisplayName({ ...makeModel('id', 'id', 'stability'), name: 'Stable Diffusion XL (Stability AI)' }), 'Stable Diffusion XL');
  assert.equal(getModelDisplayName({ ...makeModel('id'), name: 'Claude Opus (Thinking)' }), 'Claude Opus (Thinking)');
  assert.equal(getSelectedModelName('id', [{ ...makeModel('id'), name: 'Gemini Flash (CloudCode)' }]), 'Gemini Flash');
});

test('free-tier copy never invents remaining quota or marks paid-only models free', () => {
  assert.equal(getCapacityNotice(makeModel('model', 'model', 'groq')), 'freeTierAvailable');
  assert.equal(getCapacityNotice(makeModel('model', 'model', 'stability')), 'accountLimit');
  assert.equal(getCapacityNotice(makeModel('openrouter/free', 'openrouter/free', 'openrouter')), 'freeTierAvailable');
  assert.equal(getCapacityNotice(makeModel('@cf/qwen/qwen3-30b-a3b-fp8', '@cf/qwen/qwen3-30b-a3b-fp8', 'cloudflare')), 'freeTierAvailable');
  assert.equal(getCapacityNotice(makeModel('@cf/zai-org/glm-5.3', '@cf/zai-org/glm-5.3', 'cloudflare')), 'accountLimit');
  assert.equal(getCapacityNotice(makeModel('gemini-3.6-flash', 'gemini-3.6-flash', 'gemini')), 'freeTierAvailable');
  assert.equal(getCapacityNotice(makeModel('stable-diffusion-xl', 'stable-diffusion-xl', 'stability')), 'accountLimit');
  assert.equal(getCapacityNotice({ ...makeModel('model', 'model', 'groq'), availabilityStatus: 'no_quota' }), 'quotaExhausted');
  assert.equal(getCapacityNotice({ ...makeModel('model', 'model', 'groq'), quota: 0, quotaKind: 'daily_requests' }), 'quotaExhausted');
  assert.equal(getCapacityNotice({ ...makeModel('model', 'model', 'cloudflare'), quota: 0, quotaKind: 'free_allowance' }), 'freeAllowanceExhausted');
  assert.equal(getCapacityNotice({ ...makeModel('model', 'model', 'groq'), quota: 25, quotaKind: 'daily_requests' }), undefined);
  assert.equal(getCapacityNotice({ ...makeModel('model', 'model', 'groq'), available: false, availabilityStatus: 'check_failed' }), 'accountLimit');
});
