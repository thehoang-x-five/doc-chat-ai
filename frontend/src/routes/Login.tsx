// src/routes/Login.tsx
// Login page with Google login and forgot password OTP flow.
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  BrainCircuit,
  Eye,
  EyeOff,
  FileText,
  LibraryBig,
  Loader2,
  LockKeyhole,
  Languages,
  Mail,
  Moon,
  Network,
  SlidersHorizontal,
  Sun,
} from 'lucide-react';
import { useAuth, useAuthStore } from '@/lib/auth';
import { LOGOUT_REVOCATION_WARNING_KEY } from '@/lib/authStore';
import { useI18n, type Language } from '@/lib/i18n';
import { ForgotPasswordForm } from '@/components/auth/ForgotPasswordForm';
import { OtpVerificationModal } from '@/components/auth/OtpVerificationModal';
import RegisterForm from '@/components/auth/RegisterForm';
import { apiClient } from '@/lib/api';
import { translateErrorMessage } from '@/utils/error';
import { useToastQueue } from '@/hooks/useToastQueue';
import Toast from '@/components/common/Toast';

const authFeatureIcons = [BrainCircuit, FileText, LibraryBig, Network];

interface LoginProps {
  initialMode?: 'login' | 'register';
}

export default function Login({ initialMode = 'login' }: LoginProps) {
  const { language, setLanguage, t } = useI18n();
  const { login, isAuthenticated, bootstrapped, error, clearError } = useAuth();
  const bootstrap = useAuthStore((s) => s.bootstrap);
  const navigate = useNavigate();
  const location = useLocation();
  const { toasts, pushToast, removeToast } = useToastQueue();

  const [mode, setMode] = useState<'login' | 'forgot' | 'register'>(initialMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [localError, setLocalError] = useState('');
  const [localSuccess, setLocalSuccess] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isDark, setIsDark] = useState(() => document.documentElement.classList.contains('dark'));

  const [otpOpen, setOtpOpen] = useState(false);
  const [otpEmail, setOtpEmail] = useState('');
  const [pendingForgot, setPendingForgot] = useState<{
    email: string;
    newPassword: string;
  } | null>(null);
  const copy = t.auth;
  const authFeatures = [
    [copy.featureChatTitle, copy.featureChatDesc],
    [copy.featureFilesTitle, copy.featureFilesDesc],
    [copy.featureWorkspacesTitle, copy.featureWorkspacesDesc],
    [copy.featureMemoryTitle, copy.featureMemoryDesc],
  ] as const;
  const authPills = [copy.pillSummaries, copy.pillCompare, copy.pillExtract, copy.pillQuiz];

  const toggleLanguage = () => {
    const nextLanguage: Language = language === 'vi' ? 'en' : 'vi';
    setLanguage(nextLanguage);
  };

  const toggleTheme = () => {
    const nextIsDark = !isDark;
    document.documentElement.classList.toggle('dark', nextIsDark);
    setIsDark(nextIsDark);
  };

  const moveCursorToEnd = (event: React.SyntheticEvent<HTMLInputElement>) => {
    const input = event.currentTarget;
    window.requestAnimationFrame(() => {
      const end = input.value.length;
      try {
        if (input.selectionStart !== end || input.selectionEnd !== end) {
          input.setSelectionRange(end, end);
        }
      } catch {
        // Some input modes may not support selection ranges.
      }
    });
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
      setLocalError(decodeURIComponent(googleError));
    }
  }, [location.search]);

  useEffect(() => {
    setMode(initialMode);
    setLocalError('');
    setLocalSuccess('');
  }, [initialMode]);

  useEffect(() => {
    if (isAuthenticated) {
      const from = (location.state as any)?.from?.pathname || '/dashboard';
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, navigate, location]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError('');
    setLocalSuccess('');
    clearError();

    if (!email || !password) {
      setLocalError(copy.missingLogin);
      return;
    }

    setIsLoading(true);
    try {
      await login(email, password);
    } catch (err) {
      // Handled by global useAuth error state
    } finally {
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

  const handleGoogleLogin = () => {
    setLocalError('');
    clearError();
    window.location.href = apiClient.getGoogleLoginUrl();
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
    if (window.sessionStorage.getItem(LOGOUT_REVOCATION_WARNING_KEY) === '1') {
      window.sessionStorage.removeItem(LOGOUT_REVOCATION_WARNING_KEY);
      pushToast({ type: 'error', message: t.settings.logoutServerUnconfirmed });
    }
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
  const cardClass = isDark
    ? 'border-white/[0.07] bg-[#171820]/90 text-slate-100 shadow-black/40'
    : 'border-slate-200 bg-white/90 text-slate-950 shadow-slate-300/40';
  const labelClass = isDark ? 'text-slate-300' : 'text-slate-700';
  const mutedClass = isDark ? 'text-slate-400' : 'text-slate-500';
  const fieldClass = isDark
    ? 'border-white/[0.07] bg-white/[0.03] text-slate-100 focus-within:border-indigo-300/40'
    : 'border-slate-200 bg-slate-50/80 text-slate-900 focus-within:border-indigo-400/60';
  const inputClass = isDark
    ? 'placeholder:text-slate-600 selection:bg-transparent selection:text-inherit'
    : 'placeholder:text-slate-400 selection:bg-transparent selection:text-inherit';
  const iconClass = isDark ? 'text-slate-500' : 'text-slate-400';
  const subtleButtonClass = isDark
    ? 'border-white/[0.07] bg-white/[0.035] text-slate-100 hover:border-indigo-300/[0.22] hover:bg-white/[0.06]'
    : 'border-slate-200 bg-slate-50/80 text-slate-800 hover:border-indigo-300 hover:bg-white';
  const linkClass = isDark ? 'text-indigo-300 hover:text-indigo-200' : 'text-indigo-600 hover:text-indigo-500';

  return (
    <>
      <main className={`relative min-h-screen overflow-hidden transition-colors ${isDark ? 'bg-[#0b0d14] text-white' : 'bg-[#f6f8ff] text-slate-950'}`}>
        <div
          className={`absolute inset-0 transition-opacity ${
            isDark
              ? 'bg-[radial-gradient(circle_at_16%_12%,rgba(79,70,229,0.20),transparent_32%),radial-gradient(circle_at_44%_86%,rgba(20,184,166,0.14),transparent_34%),linear-gradient(135deg,rgba(15,23,42,0.78),rgba(11,13,20,0.96))]'
              : 'bg-[radial-gradient(circle_at_18%_16%,rgba(99,102,241,0.16),transparent_30%),radial-gradient(circle_at_44%_86%,rgba(20,184,166,0.12),transparent_34%),linear-gradient(135deg,rgba(255,255,255,0.96),rgba(232,238,255,0.92))]'
          }`}
        />
        <div className="absolute right-6 top-9 z-30 flex items-center gap-2 lg:right-10 lg:top-10">
          <button
            type="button"
            onClick={toggleTheme}
            className={`inline-flex h-9 items-center gap-2 rounded-full border px-3 text-xs font-semibold shadow-sm backdrop-blur transition ${
              isDark
                ? 'border-white/[0.08] bg-white/[0.04] text-slate-300 hover:bg-white/[0.07]'
                : 'border-slate-200 bg-white/80 text-slate-700 hover:bg-white'
            }`}
          >
            {isDark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            {isDark ? 'Light' : 'Dark'}
          </button>
          <button
            type="button"
            onClick={toggleLanguage}
            className={`inline-flex h-9 items-center gap-2 rounded-full border px-3 text-xs font-semibold shadow-sm backdrop-blur transition ${
              isDark
                ? 'border-white/[0.08] bg-white/[0.04] text-slate-300 hover:bg-white/[0.07]'
                : 'border-slate-200 bg-white/80 text-slate-700 hover:bg-white'
            }`}
          >
            <Languages className="h-3.5 w-3.5" />
            {language.toUpperCase()}
          </button>
        </div>

        <section className="relative z-10 grid h-screen grid-cols-1 gap-6 px-5 pb-6 pt-16 lg:grid-cols-[1.08fr_0.92fr] lg:px-12 lg:pb-8 lg:pt-8 xl:px-16">
          <div className="flex min-h-0 flex-col justify-between gap-5 lg:translate-x-6">
            <div className="flex items-center gap-4 lg:-translate-x-8 xl:-translate-x-12">
              <div className={`flex h-12 w-12 items-center justify-center rounded-2xl border text-base font-black shadow-2xl shadow-blue-500/10 ${
                isDark ? 'border-white/[0.07] bg-white/[0.055] text-indigo-200' : 'border-indigo-100 bg-white text-indigo-600'
              }`}>
                TV
              </div>
              <div>
                <div className={`text-base font-bold tracking-tight ${isDark ? 'text-slate-100' : 'text-slate-900'}`}>{t.app?.name || 'Trợ lý AI học tập cá nhân'}</div>
                <div className={`text-sm ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>{t.app?.description || 'Quản lý tri thức học tập cá nhân'}</div>
              </div>
            </div>

            <div className="max-w-4xl">
              <h1 className={`max-w-3xl text-3xl font-black leading-[1.2] tracking-tight md:text-4xl xl:text-[44px] ${isDark ? 'text-slate-100' : 'text-slate-950'}`}>
                {copy.heroA}
                <span className="block bg-gradient-to-r from-indigo-400 via-violet-400 to-teal-300 bg-clip-text text-transparent pb-2">
                  {copy.heroB}
                </span>
              </h1>
              <p className={`mt-3 max-w-2xl text-sm leading-6 ${isDark ? 'text-slate-400' : 'text-slate-600'}`}>
                {copy.heroDesc}
              </p>

              <div className="mt-5 grid max-w-4xl grid-cols-1 gap-3 sm:grid-cols-2">
                {authFeatures.map(([title, description], index) => {
                  const Icon = authFeatureIcons[index];
                  return (
                    <div
                      key={title}
                      className={`rounded-2xl border p-3.5 shadow-xl shadow-black/10 backdrop-blur transition ${
                        isDark
                          ? 'border-white/[0.055] bg-white/[0.03] hover:border-indigo-300/[0.16] hover:bg-white/[0.05]'
                          : 'border-slate-200 bg-white/70 hover:border-indigo-200 hover:bg-white'
                      }`}
                    >
                      <Icon className="mb-2.5 h-5 w-5 text-indigo-300" />
                      <h3 className={`text-sm font-semibold ${isDark ? 'text-slate-100' : 'text-slate-900'}`}>{title}</h3>
                      <p className={`mt-1.5 text-xs leading-5 ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>{description}</p>
                    </div>
                  );
                })}
              </div>

              <div className="mt-4 flex max-w-4xl flex-wrap gap-2">
                {authPills.map((item) => (
                  <span
                    key={item}
                    className={`rounded-full border px-3 py-1 text-xs font-medium ${
                      isDark ? 'border-white/[0.055] bg-white/[0.03] text-slate-300' : 'border-slate-200 bg-white/70 text-slate-600'
                    }`}
                  >
                    {item}
                  </span>
                ))}
              </div>
            </div>

            <div className={`hidden items-center gap-2 text-xs lg:flex lg:-translate-x-8 xl:-translate-x-12 ${isDark ? 'text-slate-500' : 'text-slate-500'}`}>
              <SlidersHorizontal className="h-4 w-4" />
              {copy.authFoot}
            </div>
          </div>

          <div className="flex min-h-0 items-center justify-center lg:justify-end">
            <div className={`w-full max-w-[430px] max-h-[82vh] lg:max-h-[calc(100vh-160px)] overflow-y-auto rounded-3xl border p-5 shadow-2xl backdrop-blur-xl lg:-translate-x-8 lg:translate-y-6 ${cardClass}`}>
              <div className="mb-5 text-center">
                <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 text-base font-black text-white shadow-lg shadow-indigo-500/25">
                  TV
                </div>
                <h2 className={`text-xl font-bold tracking-tight ${isDark ? 'text-slate-100' : 'text-slate-900'}`}>
                  {mode === 'login'
                    ? copy.loginTitle
                    : mode === 'forgot'
                      ? copy.forgotTitle
                      : copy.registerTitle}
                </h2>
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
                  moveCursorToEnd={moveCursorToEnd}
                  onSwitchToLogin={() => navigate('/login')}
                  pushToast={pushToast}
                />
              ) : mode === 'login' ? (
                <form className="space-y-4" onSubmit={handleLogin}>
                  <button
                    type="button"
                    onClick={handleGoogleLogin}
                    disabled={isLoading}
                    tabIndex={1}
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
                          onFocus={moveCursorToEnd}
                          onMouseUp={moveCursorToEnd}
                          onSelect={moveCursorToEnd}
                          tabIndex={2}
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
                          onFocus={moveCursorToEnd}
                          onMouseUp={moveCursorToEnd}
                          onSelect={moveCursorToEnd}
                          tabIndex={3}
                          className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
                          placeholder="••••••••"
                        />
                        <button
                          type="button"
                          onClick={() => setShowPassword((v) => !v)}
                          tabIndex={4}
                          className={`rounded-lg p-1.5 transition ${isDark ? 'text-slate-500 hover:bg-white/10 hover:text-slate-200' : 'text-slate-400 hover:bg-slate-100 hover:text-slate-700'}`}
                          aria-label={showPassword ? copy.hidePassword : copy.showPassword}
                        >
                          {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                        </button>
                      </span>
                    </label>
                  </div>

                  <div className="flex items-center justify-between gap-3 text-sm">
                    <label className={`inline-flex items-center gap-2 ${mutedClass}`}>
                      <input
                      type="checkbox"
                        tabIndex={5}
                        className="rounded border-slate-300 bg-transparent text-indigo-500 focus:ring-indigo-400/30"
                        defaultChecked
                      />
                      {copy.remember}
                    </label>
                    <button
                      type="button"
                      tabIndex={6}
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
                    tabIndex={7}
                    className="flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-indigo-500 to-violet-500 px-4 py-3.5 text-sm font-bold text-white shadow-lg shadow-indigo-500/25 transition hover:from-indigo-400 hover:to-violet-400 disabled:opacity-60"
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

              <p className={`mt-5 text-center text-xs leading-6 ${isDark ? 'text-slate-500' : 'text-slate-400'}`}>
                {copy.footer}
              </p>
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
