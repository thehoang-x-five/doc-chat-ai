import type { AuthTokens, User } from './api';

export const AUTH_STORAGE_KEY = 'ocr-ink-auth';
export const TOKENS_REFRESHED_EVENT = 'thedocai:tokens-refreshed';

export function readStoredSession(storage: Storage = localStorage) {
  let saved: { user?: User; accessToken?: string; refreshToken?: string; accessTokenExpiresAt?: string } = {};
  try { saved = JSON.parse(storage.getItem(AUTH_STORAGE_KEY) || '{}') || {}; } catch { /* A damaged profile is not a session grant. */ }
  const accessToken = storage.getItem('accessToken') || saved.accessToken || null;
  const refreshToken = storage.getItem('refreshToken') || saved.refreshToken || null;
  return { user: saved.user || null, accessToken, refreshToken,
    accessTokenExpiresAt: accessToken === saved.accessToken ? saved.accessTokenExpiresAt || null : null };
}

export function writeStoredTokens(tokens: AuthTokens, user?: User, storage: Storage = localStorage) {
  const previous = readStoredSession(storage);
  const session = { user: user || previous.user, accessToken: tokens.accessToken, refreshToken: tokens.refreshToken,
    accessTokenExpiresAt: Number.isFinite(tokens.expiresIn) && tokens.expiresIn > 0 ? new Date(Date.now() + tokens.expiresIn * 1000).toISOString() : null };
  storage.setItem('accessToken', session.accessToken);
  storage.setItem('refreshToken', session.refreshToken);
  storage.setItem(AUTH_STORAGE_KEY, JSON.stringify(session));
  return session;
}

export function tokenSubject(token: string | null): string | null {
  try {
    const encoded = token?.split('.')[1];
    if (!encoded) return null;
    const payload = JSON.parse(atob(encoded.replace(/-/g, '+').replace(/_/g, '/')));
    return typeof payload.sub === 'string' ? payload.sub : null;
  } catch { return null; }
}

export function isTerminalAuthError(error: unknown): boolean {
  return Boolean(error && typeof error === 'object' && 'status' in error && (error.status === 401 || error.status === 403));
}
