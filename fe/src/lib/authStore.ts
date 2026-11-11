// src/lib/authStore.ts
// Auth store using Zustand - similar to my-patients pattern
import { create } from 'zustand';
import { apiClient, type User } from './api';
import { advanceSession, isCurrentSession, sessionGeneration } from './sessionScope';
import { AUTH_STORAGE_KEY, readStoredSession, isTerminalAuthError } from './authSessionStorage';

let profileReloadSequence = 0;
export const LOGOUT_REVOCATION_WARNING_KEY = 'thedocai:logout-revocation-failed';
export const LOGOUT_REVOCATION_WARNING_EVENT = 'thedocai:logout-revocation-warning';

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  accessTokenExpiresAt: string | null;
  bootstrapped: boolean;
  loading: boolean;
  error: string | null;
  refreshing: boolean;
  refreshPromise: Promise<void> | null; // Track ongoing refresh
}

interface AuthActions {
  bootstrap: () => Promise<void>;
  login: (email: string, password: string) => Promise<User>;
  register: (email: string, password: string, name: string) => Promise<User>;
  completeOAuthLogin: (code: string, browserNonce: string) => Promise<User>;
  logout: (reportFailure?: boolean) => Promise<void>;
  refresh: () => Promise<void>;
  reloadUser: () => Promise<User | null>;
  handleUnauthorized: () => Promise<void>;
  clearError: () => void;
  clearLocalSession: (preserveStorage?: boolean) => void;
}

type AuthStore = AuthState & AuthActions;

function loadStoredAuth(): Partial<AuthState> {
  if (typeof window === 'undefined') {
    return { user: null, accessToken: null, refreshToken: null, accessTokenExpiresAt: null };
  }

  try {
    return readStoredSession();
  } catch {
    return { user: null, accessToken: null, refreshToken: null, accessTokenExpiresAt: null };
  }
}

function saveStoredAuth(auth: Partial<AuthState>) {
  if (typeof window === 'undefined') return;

  try {
    if (!auth || !auth.accessToken) {
      window.localStorage.removeItem(AUTH_STORAGE_KEY);
      return;
    }

    window.localStorage.setItem(
      AUTH_STORAGE_KEY,
      JSON.stringify({
        user: auth.user || null,
        accessToken: auth.accessToken,
        refreshToken: auth.refreshToken || null,
        accessTokenExpiresAt: auth.accessTokenExpiresAt || null,
      })
    );
  } catch {
    // ignore
  }
}

export const useAuthStore = create<AuthStore>((set, get) => ({
  user: null,
  accessToken: null,
  refreshToken: null,
  accessTokenExpiresAt: null,
  bootstrapped: false,
  loading: false,
  error: null,
  refreshing: false,
  refreshPromise: null,

  async bootstrap() {
    if (get().bootstrapped || get().loading) return;
    
    console.log('[AuthStore] Bootstrapping...');
    const stored = loadStoredAuth();
    
    if (!stored.accessToken && !stored.refreshToken) {
      saveStoredAuth({});
      set({
        user: null,
        accessToken: null,
        refreshToken: null,
        accessTokenExpiresAt: null,
        bootstrapped: true,
        loading: false,
        error: null,
        refreshing: false,
        refreshPromise: null,
      });
      console.log('[AuthStore] Bootstrap complete - no valid token');
      return;
    }

    const generation = sessionGeneration();
    set({ loading: true, error: null });
    try {
      // An expired access token may still have a valid rotating refresh token.
      // Verify identity on the server before rendering private cached content.
      const user = await apiClient.getMe();
      if (!isCurrentSession(generation)) return;
      const tokens = readStoredSession();
      const auth = { ...tokens, user };
      saveStoredAuth(auth);
      set({ ...auth, bootstrapped: true, loading: false, error: null });
    } catch (error) {
      if (!isCurrentSession(generation)) return;
      if (isTerminalAuthError(error)) get().clearLocalSession();
      else set({ loading: false, error: error instanceof Error ? error.message : 'Unable to restore session' });
    }
  },

  async login(email: string, password: string) {
    set({ loading: true, error: null });

    try {
      const user = await apiClient.login(email, password);
      
      // Get tokens from apiClient (it stores them internally)
      const accessToken = localStorage.getItem('accessToken');
      const refreshToken = localStorage.getItem('refreshToken');
      
      const authState = {
        user,
        accessToken,
        refreshToken,
        accessTokenExpiresAt: readStoredSession().accessTokenExpiresAt,
      };

      saveStoredAuth(authState);
      set({
        ...authState,
        bootstrapped: true,
        loading: false,
        error: null,
      });

      return user;
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Đăng nhập thất bại';
      set({ loading: false, error: msg });
      throw err;
    }
  },

  async register(email: string, password: string, name: string) {
    set({ loading: true, error: null });

    try {
      await apiClient.register(email, password, name);
      const user = await apiClient.login(email, password);
      
      const accessToken = localStorage.getItem('accessToken');
      const refreshToken = localStorage.getItem('refreshToken');
      
      const authState = {
        user,
        accessToken,
        refreshToken,
        accessTokenExpiresAt: readStoredSession().accessTokenExpiresAt,
      };

      saveStoredAuth(authState);
      set({
        ...authState,
        bootstrapped: true,
        loading: false,
        error: null,
      });

      return user;
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Đăng ký thất bại';
      set({ loading: false, error: msg });
      throw err;
    }
  },

  async completeOAuthLogin(code: string, browserNonce: string) {
    set({ loading: true, error: null });

    try {
      const user = await apiClient.completeOAuthLogin(code, browserNonce);
      const authState = {
        user,
        accessToken: localStorage.getItem('accessToken'),
        refreshToken: localStorage.getItem('refreshToken'),
        accessTokenExpiresAt: readStoredSession().accessTokenExpiresAt,
      };

      saveStoredAuth(authState);
      set({
        ...authState,
        bootstrapped: true,
        loading: false,
        error: null,
      });

      return user;
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Đăng nhập Google thất bại';
      get().clearLocalSession();
      set({ error: msg });
      throw err;
    }
  },

  async refresh() {
    const generation = sessionGeneration();
    try {
      console.log('[AuthStore] Attempting to refresh token...');
      // apiClient handles refresh internally
      const user = await apiClient.getMe();
      if (!isCurrentSession(generation)) return;
      const accessToken = localStorage.getItem('accessToken');
      const refreshToken = localStorage.getItem('refreshToken');
      
      const authState = {
        user,
        accessToken,
        refreshToken,
        accessTokenExpiresAt: readStoredSession().accessTokenExpiresAt,
      };

      saveStoredAuth(authState);
      set(authState);
      console.log('[AuthStore] Token refresh successful');
    } catch (error) {
      if (!isCurrentSession(generation)) return;
      // Transport failures are retryable, not evidence of an invalid session.
      console.error('[AuthStore] Token refresh failed:', error);
      if (isTerminalAuthError(error)) get().clearLocalSession();
      throw error;
    }
  },

  async reloadUser() {
    const token = get().accessToken || localStorage.getItem('accessToken');
    const userId = get().user?.id;
    if (!token) return null;
    const sequence = ++profileReloadSequence;
    const isCurrent = () => sequence === profileReloadSequence
      && get().accessToken === token && get().user?.id === userId;
    let user: User;
    try {
      user = await apiClient.getMe();
    } catch (error) {
      if (!isCurrent()) return null;
      throw error;
    }
    if (!isCurrent() || (userId && user.id !== userId)) return null;
    const authState = {
      user,
      accessToken: localStorage.getItem('accessToken'),
      refreshToken: localStorage.getItem('refreshToken'),
      accessTokenExpiresAt: readStoredSession().accessTokenExpiresAt,
    };
    saveStoredAuth(authState);
    set(authState);
    return user;
  },

  async handleUnauthorized() {
    const generation = sessionGeneration();
    const { bootstrapped, accessToken, refreshing, refreshPromise } = get();

    // Chưa bootstrap xong hoặc đã không có token thì bỏ qua
    if (!bootstrapped || !accessToken) {
      // Nếu đã bootstrap xong mà không có token -> đảm bảo đã logout
      return;
    }
    
    // Nếu đang có refresh đang chạy, chờ nó xong thay vì tạo mới
    if (refreshing && refreshPromise) {
      console.log('[AuthStore] Refresh already in progress, waiting...');
      try {
        await refreshPromise;
        return;
      } catch {
        // Refresh failed, will logout below
      }
    }

    console.log('[AuthStore] Handling unauthorized - attempting refresh');
    set({ refreshing: true });

    // Create refresh promise
    const promise = (async () => {
      try {
        // Thử refresh token
        await get().refresh();
        if (!isCurrentSession(generation)) return;
        const { accessToken: newToken } = get();
        
        // Nếu refresh thành công nhưng không có token mới -> logout ngay
        if (!newToken) {
          console.warn('[AuthStore] Refresh succeeded but no new token - logging out');
          await get().logout();
        }
      } catch (error) {
        if (!isCurrentSession(generation)) return;
        if (isTerminalAuthError(error)) get().clearLocalSession();
        else set({ error: error instanceof Error ? error.message : 'Session check unavailable' });
      } finally {
        if (isCurrentSession(generation)) set({ refreshing: false, refreshPromise: null });
      }
    })();

    set({ refreshPromise: promise });
    await promise;
  },

  async logout(reportFailure = false) {
    console.log('[AuthStore] Logging out...');
    set({
      user: null,
      accessToken: null,
      refreshToken: null,
      accessTokenExpiresAt: null,
      loading: false,
      error: null,
      bootstrapped: true,
      refreshing: false,
      refreshPromise: null,
    });
    saveStoredAuth({});
    let revoked = false;
    try {
      await apiClient.logout();
      revoked = true;
      console.log('[AuthStore] Backend logout successful');
    } catch (error) {
      console.warn('[AuthStore] Backend logout not confirmed:', error);
    } finally {
      if (reportFailure && typeof window !== 'undefined') {
        if (revoked) window.sessionStorage.removeItem(LOGOUT_REVOCATION_WARNING_KEY);
        else {
          window.sessionStorage.setItem(LOGOUT_REVOCATION_WARNING_KEY, '1');
          window.dispatchEvent(new Event(LOGOUT_REVOCATION_WARNING_EVENT));
        }
      }
    }
  },

  clearError() {
    set({ error: null });
  },

  clearLocalSession(preserveStorage = false) {
    advanceSession();
    apiClient.clearTokens(preserveStorage);
    if (!preserveStorage) saveStoredAuth({});
    set({ user: null, accessToken: null, refreshToken: null, accessTokenExpiresAt: null,
      bootstrapped: true, loading: false, error: null, refreshing: false, refreshPromise: null });
  },
}));
