import assert from 'node:assert/strict';
import test from 'node:test';
import { AUTH_STORAGE_KEY, isTerminalAuthError, readStoredSession, tokenSubject, writeStoredTokens } from './authSessionStorage.ts';

function storage() {
  const values = new Map<string, string>();
  return { getItem: (key: string) => values.get(key) ?? null, setItem: (key: string, value: string) => { values.set(key, value); }, removeItem: (key: string) => { values.delete(key); } } as Storage;
}
const identity = { id: 'review-user', email: 'review@example.test', name: 'Review', role: 'user', createdAt: '' } as const;

test('refresh rotation persists the same pair in both legacy keys and the reload record', () => {
  const data = storage();
  data.setItem(AUTH_STORAGE_KEY, JSON.stringify({ user: identity, accessToken: 'old', refreshToken: 'old-refresh' }));
  writeStoredTokens({ accessToken: 'new', refreshToken: 'new-refresh', expiresIn: 900, tokenType: 'bearer' }, identity, data);
  const saved = readStoredSession(data);
  assert.equal(saved.accessToken, 'new'); assert.equal(saved.refreshToken, 'new-refresh');
  assert.equal(JSON.parse(data.getItem(AUTH_STORAGE_KEY)!).accessToken, 'new');
  assert.equal(saved.user?.id, identity.id);
  assert.ok(new Date(saved.accessTokenExpiresAt!).getTime() > Date.now());
});

test('reload recovers a newer rotated pair without using stale expiration metadata', () => {
  const data = storage();
  data.setItem(AUTH_STORAGE_KEY, JSON.stringify({ user: identity, accessToken: 'old', refreshToken: 'old-refresh', accessTokenExpiresAt: '2000-01-01' }));
  data.setItem('accessToken', 'new'); data.setItem('refreshToken', 'new-refresh');
  assert.equal(readStoredSession(data).accessToken, 'new');
  assert.equal(readStoredSession(data).accessTokenExpiresAt, null);
});

test('expired access metadata does not erase a refresh credential during reload', () => {
  const data = storage();
  data.setItem(AUTH_STORAGE_KEY, JSON.stringify({ user: identity, accessToken: 'expired', refreshToken: 'valid-refresh', accessTokenExpiresAt: '2000-01-01' }));
  assert.equal(readStoredSession(data).refreshToken, 'valid-refresh');
  assert.ok(data.getItem(AUTH_STORAGE_KEY));
});

test('only definitive auth rejection is terminal; outage, rate limiting and cancellation retain the session', () => {
  for (const status of [401, 403]) assert.equal(isTerminalAuthError({ status }), true);
  for (const error of [{ status: 503 }, { status: 429 }, new Error('offline'), new DOMException('Changed', 'AbortError')]) assert.equal(isTerminalAuthError(error), false);
});

test('token subject comparison is only a rotation binding, never a signature verification', () => {
  assert.equal(tokenSubject(`header.${btoa(JSON.stringify({ sub: 'review-user' }))}.signature`), 'review-user');
  for (const token of [null, '', 'invalid', 'header.!!!.signature']) assert.equal(tokenSubject(token), null);
});
