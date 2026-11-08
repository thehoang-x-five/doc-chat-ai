// src/routes/Login.tsx
// Login page with Google login and forgot password OTP flow.
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  BookOpen,
  Eye,
  EyeOff,
  Loader2,
  LockKeyhole,
  Languages,
  Mail,
  Moon,
  Sun,
} from 'lucide-react';
import { useAuth, useAuthStore } from '@/lib/auth';
import { LOGOUT_REVOCATION_WARNING_KEY, LOGOUT_REVOCATION_WARNING_EVENT } from '@/lib/authStore';
import { useI18n, type Language } from '@/lib/i18n';
import { ForgotPasswordForm } from '@/components/auth/ForgotPasswordForm';
import { OtpVerificationModal } from '@/components/auth/OtpVerificationModal';
import RegisterForm from '@/components/auth/RegisterForm';
import { apiClient } from '@/lib/api';
import { translateErrorMessage } from '@/utils/error';
import { useToastQueue } from '@/hooks/useToastQueue';
import Toast from '@/components/common/Toast';

const GOOGLE_LOGIN_NONCE_KEY = 'thedocai:google-login-nonce';

interface LoginProps {
  initialMode?: 'login' | 'register';
}

export default function Login({ initialMode = 'login' }: LoginProps) {
  const { language, setLanguage, t } = useI18n();
  const { login, isAuthenticated, bootstrapped, error, clearError } = useAuth();
  const bootstrap = useAuthStore((s) => s.bootstrap);
  const navigate = useNavigate();
  const location = useLocation();
  const googleLoginFailed = new URLSearchParams(location.search).has('google_error');
  const { toasts, pushToast, removeToast } = useToastQueue();

  const [mode, setMode] = useState<'login' | 'forgot' | 'register'>(initialMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [localError, setLocalError] = useState('');
  const [localSuccess, setLocalSuccess] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const submissionPending = useRef(false);
  const [isDark, setIsDark] = useState(() => document.documentElement.classList.contains('dark'));

  const [otpOpen, setOtpOpen] = useState(false);
  const [otpEmail, setOtpEmail] = useState('');
  const [pendingForgot, setPendingForgot] = useState<{
    email: string;
    newPassword: string;
  } | null>(null);
  const copy = t.auth;

  const toggleLanguage = () => {
    const nextLanguage: Language = language === 'vi' ? 'en' : 'vi';
    setLanguage(nextLanguage);
  };

  const toggleTheme = () => {
    const nextIsDark = !isDark;
    document.documentElement.classList.toggle('dark', nextIsDark);
    localStorage.setItem('theme', nextIsDark ? 'dark' : 'light');
    setIsDark(nextIsDark);
  };

  useEffect(() => {
    if (!bootstrapped) {
      bootstrap();
    }
  }, [bootstrapped, bootstrap]);

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const googleError = params.get('google_error');
    if (googleError) {
      setLocalError(googleError === 'google_not_configured' ? copy.googleNotConfigured : copy.googleLoginFailed);
    }
  }, [location.search, copy.googleLoginFailed, copy.googleNotConfigured]);

  useEffect(() => {
    setMode(initialMode);
    if (!new URLSearchParams(location.search).has('google_error')) setLocalError('');
    setLocalSuccess('');
  }, [initialMode, location.search]);

  useEffect(() => {
    if (bootstrapped && isAuthenticated && !googleLoginFailed) {
      const from = (location.state as any)?.from?.pathname || '/chat';
      navigate(from, { replace: true });
    }
  }, [bootstrapped, isAuthenticated, googleLoginFailed, navigate, location]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submissionPending.current) return;
    setLocalError('');
    setLocalSuccess('');
    clearError();

    if (!email || !password) {
      setLocalError(copy.missingLogin);
      return;
    }

    submissionPending.current = true;
    setIsLoading(true);
    try {
      await login(email, password);
      // An explicit successful login may leave a prior failed Google return.
      navigate((location.state as { from?: { pathname?: string } } | null)?.from?.pathname || '/chat', { replace: true });
    } catch (err) {
      // Handled by global useAuth error state
    } finally {
      submissionPending.current = false;
      setIsLoading(false);
    }
  };

  const handleForgot = (data: { email: string; newPassword: string; confirmPassword: string }) => {
    setLocalError('');
    setLocalSuccess('');

    if (!data.email) {
      setLocalError(copy.missingEmail);
      return;
    }
    if (!data.newPassword || !data.confirmPassword) {
      setLocalError(copy.missingNewPassword);
      return;
    }
    if (data.newPassword !== data.confirmPassword) {
      setLocalError(copy.passwordMismatch);
      return;
    }

    setPendingForgot({ email: data.email, newPassword: data.newPassword });
    setOtpEmail(data.email);
    setOtpOpen(true);
  };

  const handleGoogleLogin = async () => {
    setLocalError('');
    clearError();
    setIsLoading(true);
    try {
      const nonce = crypto.randomUUID() + crypto.randomUUID();
      const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(nonce));
      const nonceHash = Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('');
      sessionStorage.setItem(GOOGLE_LOGIN_NONCE_KEY, nonce);
      window.location.href = apiClient.getGoogleLoginUrl(nonceHash);
    } catch {
      setLocalError(copy.googleLoginFailed);
      setIsLoading(false);
    }
  };

  const handleOtpVerified = async (otp: string) => {
    if (!pendingForgot) return;

    setIsLoading(true);
    try {
      await apiClient.forgotPassword(pendingForgot.email, otp, pendingForgot.newPassword);
      setLocalError('');
      setMode('login');
      setOtpOpen(false);
      setPendingForgot(null);
      setLocalSuccess(copy.resetSuccess);
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : copy.resetFailed);
      setOtpOpen(false);
    } finally {
      setIsLoading(false);
    }
  };

  const displayError = localError || error;
  const lastShownErrorRef = useRef<string | null>(null);
  const lastShownSuccessRef = useRef<string | null>(null);

  useEffect(() => {
    const showRevocationWarning = () => {
      if (window.sessionStorage.getItem(LOGOUT_REVOCATION_WARNING_KEY) === '1') {
        window.sessionStorage.removeItem(LOGOUT_REVOCATION_WARNING_KEY);
        pushToast({ type: 'error', message: t.settings.logoutServerUnconfirmed });
      }
    };
    window.addEventListener(LOGOUT_REVOCATION_WARNING_EVENT, showRevocationWarning);
    showRevocationWarning();
    return () => window.removeEventListener(LOGOUT_REVOCATION_WARNING_EVENT, showRevocationWarning);
  }, [pushToast, t.settings.logoutServerUnconfirmed]);

  useEffect(() => {
    if (displayError && mode !== 'register') {
      if (lastShownErrorRef.current === displayError) {
        return;
      }
      lastShownErrorRef.current = displayError;
      pushToast({
        type: 'error',
        message: translateErrorMessage(displayError, language),
      });
      setLocalError('');
      clearError();
    } else if (!displayError) {
      lastShownErrorRef.current = null;
    }
  }, [displayError, mode, language, clearError, pushToast]);

  useEffect(() => {
    if (localSuccess) {
      if (lastShownSuccessRef.current === localSuccess) {
        return;
      }
      lastShownSuccessRef.current = localSuccess;
      pushToast({
        type: 'success',
        message: localSuccess,
      });
      setLocalSuccess('');
    } else {
      lastShownSuccessRef.current = null;
    }
  }, [localSuccess, pushToast]);
  const labelClass = 'text-foreground';
  const mutedClass = 'text-muted-foreground';
  const fieldClass = 'border-input bg-background text-foreground focus-within:border-ring';
  const inputClass = 'placeholder:text-muted-foreground';
  const iconClass = 'text-muted-foreground';
  const subtleButtonClass = 'border-border bg-background text-foreground hover:bg-muted';
  const linkClass = 'text-primary hover:underline';

  return (
    <>
      <main className="workspace-auth relative min-h-screen overflow-x-hidden bg-background text-foreground">
        <div className="absolute right-6 top-9 z-30 flex items-center gap-2 lg:right-10 lg:top-10">
          <button
            type="button"
            onClick={toggleTheme}
            className="inline-flex h-9 items-center gap-2 rounded-md px-3 text-xs text-muted-foreground transition hover:bg-muted"
          >
            {isDark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            {isDark ? copy.light : copy.dark}
          </button>
          <button
            type="button"
            onClick={toggleLanguage}
            className="inline-flex h-9 items-center gap-2 rounded-md px-3 text-xs text-muted-foreground transition hover:bg-muted"
          >
            <Languages className="h-3.5 w-3.5" />
            {language.toUpperCase()}
          </button>
        </div>

        <section className="mx-auto flex min-h-screen w-full max-w-[440px] items-center px-6 pb-12 pt-24">
          <div className="w-full min-w-0">
            <div className="w-full min-w-0">
              <div className="mb-5 text-center">
                <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center text-primary">
                  <BookOpen size={32} strokeWidth={1.5} />
                </div>
                <p className={`mb-1 text-xs font-semibold ${mutedClass}`}>TheDocAI</p>
                <h1 className="text-2xl font-medium text-foreground">
                  {mode === 'login'
                    ? copy.loginTitle
                    : mode === 'forgot'
                      ? copy.forgotTitle
                      : copy.registerTitle}
                </h1>
                <p className={`mt-1.5 text-sm ${mutedClass}`}>
                  {mode === 'login'
                    ? copy.loginSubtitle
                    : mode === 'forgot'
                      ? copy.forgotSubtitle
                      : copy.registerSubtitle}
                </p>
              </div>



              {mode === 'register' ? (
                <RegisterForm
                  isDark={isDark}
                  onSwitchToLogin={() => navigate('/login')}
                  pushToast={pushToast}
                />
              ) : mode === 'login' ? (
                <form className="space-y-4" onSubmit={handleLogin}>
                  <button
                    type="button"
                    onClick={handleGoogleLogin}
                    disabled={isLoading}
                    className={`flex w-full items-center justify-center gap-3 rounded-2xl border px-4 py-3 text-sm font-semibold transition disabled:opacity-50 ${subtleButtonClass}`}
                  >
                    <span className="flex h-6 w-6 items-center justify-center rounded-full bg-white text-sm font-bold text-[#4285f4]">
                      G
                    </span>
                    {copy.google}
                  </button>

                  <div className="relative">
                    <div className="absolute inset-0 flex items-center">
                      <span className="w-full border-t border-white/[0.07]" />
                    </div>
                    <div className="relative flex justify-center text-xs uppercase">
                      <span className={`px-3 ${isDark ? 'bg-[#171820] text-slate-500' : 'bg-white text-slate-400'}`}>{copy.divider}</span>
                    </div>
                  </div>

                  <div className="space-y-4">
                    <label className="block">
                      <span className={`text-sm font-medium ${labelClass}`}>{copy.email}</span>
                      <span className={`mt-2 flex items-center gap-3 rounded-2xl border px-4 py-3 transition ${fieldClass}`}>
                        <Mail className={`h-4 w-4 ${iconClass}`} />
                        <input
                          id="email"
                          type="email"
                          autoComplete="email"
                          required
                          value={email}
                          onChange={(e) => setEmail(e.target.value)}
                          className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
                          placeholder="you@example.com"
                        />
                      </span>
                    </label>

                    <label className="block">
                      <span className={`text-sm font-medium ${labelClass}`}>{copy.password}</span>
                      <span className={`mt-2 flex items-center gap-3 rounded-2xl border px-4 py-3 ${fieldClass}`}>
                        <LockKeyhole className={`h-4 w-4 ${iconClass}`} />
                        <input
                          id="password"
                          type={showPassword ? 'text' : 'password'}
                          autoComplete="current-password"
                          required
                          value={password}
                          onChange={(e) => setPassword(e.target.value)}
                          className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
                          placeholder="••••••••"
                        />
                        <button
                          type="button"
                          onClick={() => setShowPassword((v) => !v)}
                          className={`rounded-lg p-1.5 transition ${isDark ? 'text-slate-500 hover:bg-white/10 hover:text-slate-200' : 'text-slate-400 hover:bg-slate-100 hover:text-slate-700'}`}
                          aria-label={showPassword ? copy.hidePassword : copy.showPassword}
                        >
                          {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                        </button>
                      </span>
                    </label>
                  </div>

                  <div className="flex justify-end text-sm">
                    <button
                      type="button"
                      onClick={() => {
                        setMode('forgot');
                        setLocalError('');
                        setLocalSuccess('');
                      }}
                      className={`font-medium transition ${linkClass}`}
                    >
                      {copy.forgotPassword}
                    </button>
                  </div>

                  <button
                    type="submit"
                    disabled={isLoading}
                    className="flex h-11 w-full items-center justify-center gap-2 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground transition hover:bg-primary/90 disabled:opacity-60"
                  >
                    {isLoading && <Loader2 className="h-4 w-4 animate-spin" />}
                    {isLoading ? copy.signingIn : copy.signIn}
                  </button>

                  <p className={`text-center text-sm ${mutedClass}`}>
                    {copy.noAccount}{' '}
                    <Link to="/register" className={`font-semibold transition ${linkClass}`}>
                      {copy.signUp}
                    </Link>
                  </p>
                </form>
              ) : (
                <ForgotPasswordForm
                  isDark={isDark}
                  onSubmit={handleForgot}
                  onBackToLogin={() => {
                    setMode('login');
                    setLocalError('');
                    setLocalSuccess('');
                  }}
                  loading={isLoading}
                />
              )}

            </div>
          </div>
        </section>
      </main>

      <OtpVerificationModal
        open={otpOpen}
        email={otpEmail}
        purpose="forgot"
        onClose={() => {
          setOtpOpen(false);
          setPendingForgot(null);
        }}
        onVerified={handleOtpVerified}
      />
      <Toast toasts={toasts} removeToast={removeToast} />
    </>
  );
}
