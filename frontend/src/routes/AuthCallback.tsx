import { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuthStore } from '@/lib/auth';

export default function AuthCallback() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const completeOAuthLogin = useAuthStore((s) => s.completeOAuthLogin);
  const [error, setError] = useState('');
  const exchangeStarted = useRef(false);

  useEffect(() => {
    if (exchangeStarted.current) return;
    exchangeStarted.current = true;
    const code = searchParams.get('code');

    if (!code) {
      setError(searchParams.get('google_error') || 'Không nhận được token đăng nhập Google');
      return;
    }

    window.history.replaceState(window.history.state, '', '/auth/callback');
    completeOAuthLogin(code)
      .then(() => navigate('/dashboard', { replace: true }))
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Đăng nhập Google thất bại');
      });
  }, [completeOAuthLogin, navigate, searchParams]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-background via-background to-muted/40 px-4">
      <div className="w-full max-w-md rounded-2xl border border-border bg-card p-8 text-center shadow-lg">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-primary text-xl font-bold text-primary-foreground">
          TV
        </div>
        <h1 className="mt-5 text-xl font-semibold">Đang hoàn tất đăng nhập</h1>
        {error ? (
          <>
            <p className="mt-3 text-sm text-destructive">{error}</p>
            <button
              type="button"
              onClick={() => navigate('/login', { replace: true })}
              className="mt-5 rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:bg-primary/90"
            >
              Quay lại đăng nhập
            </button>
          </>
        ) : (
          <p className="mt-3 text-sm text-muted-foreground">Vui lòng chờ trong giây lát...</p>
        )}
      </div>
    </div>
  );
}
