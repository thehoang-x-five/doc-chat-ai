import assert from 'node:assert/strict';
import test from 'node:test';
import { isResourceUnavailable } from './resourceAccess.ts';

test('access denial and deleted resources invalidate private cached content', () => {
  for (const status of [401, 403, 404, 410]) assert.equal(isResourceUnavailable({ status }), true);
});

test('offline and service failures are not proof of revoked access', () => {
  for (const error of [null, undefined, new TypeError('Failed to fetch'), { status: 429 }, { status: 503 }]) {
    assert.equal(isResourceUnavailable(error), false);
  }
});
