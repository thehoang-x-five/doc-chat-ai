import assert from 'node:assert/strict';
import { test } from 'node:test';
import { getProviderDisplayStatus, type ProviderDisplayStatus, type ProviderStatusInput } from './providerStatus.ts';

const cases: [ProviderStatusInput, ProviderDisplayStatus][] = [
  [{ status: 'available' }, 'ready'],
  [{ status: 'listed' }, 'ready'],
  [{ status: 'key_verified' }, 'ready'],
  [{ status: 'missing_key' }, 'unconfigured'],
  [{ status: 'missing_configuration' }, 'unconfigured'],
  [{ status: 'no_account' }, 'unconfigured'],
  [{ status: 'no_quota', isValid: true }, 'limited'],
  [{ status: 'rate_limited' }, 'limited'],
  [{ status: 'payment_required' }, 'limited'],
  [{ status: 'upstream_unavailable' }, 'unavailable'],
  [{ status: 'listed_unverified', available: true }, 'unverified'],
  [{ status: 'invalid_key' }, 'unavailable'],
  [{ status: 'account_disabled' }, 'unavailable'],
  [{ status: 'model_access_denied' }, 'unavailable'],
  [{ status: 'model_not_listed' }, 'unavailable'],
  [{ status: 'unsupported_provider' }, 'unavailable'],
  [{ status: 'check_failed', isValid: true }, 'unverified'],
  [{ status: 'configured_unverified', available: true }, 'unverified'],
  [{ status: 'future_status', available: true }, 'unverified'],
  [{}, 'unverified'],
  [{ isValid: null }, 'unverified'],
  [{ isValid: false }, 'unavailable'],
  [{ isValid: true }, 'ready'],
  [{ available: true }, 'ready'],
  [{ available: false }, 'unverified'],
  [{ status: 'available', accessStatus: 'temporarily_denied' }, 'unavailable'],
  [{ status: 'available', accessStatus: 'verified_recently' }, 'ready'],
  [{ status: 'available', accessStatus: 'unverified' }, 'ready'],
  [{ status: 'listed', configured: false }, 'unconfigured'],
];

for (const [input, expected] of cases) {
  test(`${JSON.stringify(input)} -> ${expected}`, () => {
    assert.equal(getProviderDisplayStatus(input), expected);
  });
}
