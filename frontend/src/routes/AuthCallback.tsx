import { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuthStore } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';

const GOOGLE_LOGIN_NONCE_KEY = 'thedocai:google-login-nonce';

export default function AuthCallback() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const completeOAuthLogin = useAuthStore((s) => s.completeOAuthLogin);
  const { t } = useI18n();
  const [error, setError] = useState('');
  const exchangeStarted = useRef(false);

  useEffect(() => {
    if (exchangeStarted.current) return;
    exchangeStarted.current = true;
    const code = searchParams.get('code');
    if (code) window.history.replaceState(window.history.state, '', '/auth/callback');

    const browserNonce = window.sessionStorage.getItem(GOOGLE_LOGIN_NONCE_KEY);
    window.sessionStorage.removeItem(GOOGLE_LOGIN_NONCE_KEY);
    if (!code || !browserNonce) {
      useAuthStore.getState().clearLocalSession();
      setError(t.auth.googleLoginFailed);
      return;
    }

    completeOAuthLogin(code, browserNonce)
      .then(() => navigate('/dashboard', { replace: true }))
      .catch(() => setError(t.auth.googleLoginFailed));
  }, [completeOAuthLogin, navigate, searchParams, t.auth.googleLoginFailed]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-background via-background to-muted/40 px-4">
      <div className="w-full max-w-md rounded-2xl border border-border bg-card p-8 text-center shadow-lg">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-primary text-xl font-bold text-primary-foreground">
          TD
        </div>
        <h1 className="mt-5 text-xl font-semibold">{t.auth.googleFinishing}</h1>
        {error ? (
          <>
            <p className="mt-3 text-sm text-destructive">{error}</p>
            <button
              type="button"
              onClick={() => navigate('/login', { replace: true })}
              className="mt-5 rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:bg-primary/90"
            >
              {t.auth.backLogin}
            </button>
          </>
        ) : (
          <p className="mt-3 text-sm text-muted-foreground">{t.auth.googleWait}</p>
        )}
      </div>
    </div>
  );
}
