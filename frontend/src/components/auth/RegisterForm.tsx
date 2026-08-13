import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Loader2, Mail, UserRound } from 'lucide-react';
import { useAuth, useAuthStore } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { translateErrorMessage } from '@/utils/error';

interface RegisterFormProps {
  isDark?: boolean;
  onSwitchToLogin?: () => void;
  moveCursorToEnd?: (event: React.SyntheticEvent<HTMLInputElement>) => void;
  pushToast: (toast: any) => void;
}

export default function RegisterForm({ isDark = true, onSwitchToLogin, moveCursorToEnd, pushToast }: RegisterFormProps) {
  const { t, language } = useI18n();
  const { register, isAuthenticated, bootstrapped, error, clearError } = useAuth();
  const bootstrap = useAuthStore((s) => s.bootstrap);
  const navigate = useNavigate();
  const location = useLocation();

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [localError, setLocalError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const copy = t.auth;

  const keepCursorAtEnd = (event: React.SyntheticEvent<HTMLInputElement>) => {
    moveCursorToEnd?.(event);
  };

  useEffect(() => {
    if (!bootstrapped) {
      bootstrap();
    }
  }, [bootstrapped, bootstrap]);

  useEffect(() => {
    if (isAuthenticated) {
      const from = (location.state as any)?.from?.pathname || '/dashboard';
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, navigate, location]);

  const displayError = localError || error;
  const lastShownErrorRef = useRef<string | null>(null);

  useEffect(() => {
    if (displayError) {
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
    } else {
      lastShownErrorRef.current = null;
    }
  }, [displayError, language, clearError, pushToast]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError('');
    clearError();

    if (password !== confirmPassword) {
      setLocalError(copy.passwordMismatch);
      return;
    }

    if (password.length < 8) {
      setLocalError(copy.passwordTooShort);
      return;
    }

    setIsLoading(true);
    try {
      await register(email, password, name);
    } catch (err) {
      // Handled by global useAuth error state
    } finally {
      setIsLoading(false);
    }
  };
  const labelClass = isDark ? 'text-slate-300' : 'text-slate-700';
  const mutedClass = isDark ? 'text-slate-400' : 'text-slate-500';
  const fieldClass = isDark
    ? 'border-white/[0.07] bg-white/[0.03] text-slate-100 focus-within:border-indigo-300/40'
    : 'border-slate-200 bg-slate-50/80 text-slate-900 focus-within:border-indigo-400/60';
  const inputClass = isDark
    ? 'placeholder:text-slate-600 selection:bg-transparent selection:text-inherit'
    : 'placeholder:text-slate-400 selection:bg-transparent selection:text-inherit';
  const iconClass = isDark ? 'text-slate-500' : 'text-slate-400';
  const iconButtonClass = isDark
    ? 'text-slate-500 hover:bg-white/10 hover:text-slate-200'
    : 'text-slate-400 hover:bg-slate-100 hover:text-slate-700';
  const linkClass = isDark ? 'text-indigo-300 hover:text-indigo-200' : 'text-indigo-600 hover:text-indigo-500';

  return (
    <>
      <form className="space-y-3.5" onSubmit={handleSubmit}>

        <label className="block">
          <span className={`text-sm font-medium ${labelClass}`}>{copy.name}</span>
          <span className={`mt-2 flex items-center gap-3 rounded-2xl border px-4 py-2.5 transition ${fieldClass}`}>
            <UserRound className={`h-4 w-4 ${iconClass}`} />
            <input
              id="name"
              type="text"
              autoComplete="name"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              onFocus={keepCursorAtEnd}
              onMouseUp={keepCursorAtEnd}
              onSelect={keepCursorAtEnd}
              tabIndex={1}
              className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
              placeholder={copy.namePlaceholder}
            />
          </span>
        </label>

        <label className="block">
          <span className={`text-sm font-medium ${labelClass}`}>{copy.email}</span>
          <span className={`mt-2 flex items-center gap-3 rounded-2xl border px-4 py-2.5 transition ${fieldClass}`}>
            <Mail className={`h-4 w-4 ${iconClass}`} />
            <input
              id="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onFocus={keepCursorAtEnd}
              onMouseUp={keepCursorAtEnd}
              onSelect={keepCursorAtEnd}
              tabIndex={2}
              className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
              placeholder="you@example.com"
            />
          </span>
        </label>

        <label className="block">
          <span className={`text-sm font-medium ${labelClass}`}>{copy.password}</span>
          <span className={`mt-2 flex items-center gap-3 rounded-2xl border px-4 py-2.5 transition ${fieldClass}`}>
            <input
              id="password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onFocus={keepCursorAtEnd}
              onMouseUp={keepCursorAtEnd}
              onSelect={keepCursorAtEnd}
              tabIndex={3}
              className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
              placeholder="••••••••"
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              tabIndex={4}
              className={`rounded-lg p-1.5 transition ${iconButtonClass}`}
              aria-label={showPassword ? copy.hidePassword : copy.showPassword}
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </span>
        </label>

        <label className="block">
          <span className={`text-sm font-medium ${labelClass}`}>{copy.confirmPassword}</span>
          <span className={`mt-2 flex items-center gap-3 rounded-2xl border px-4 py-2.5 transition ${fieldClass}`}>
            <input
              id="confirmPassword"
              type={showConfirmPassword ? 'text' : 'password'}
              autoComplete="new-password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              onFocus={keepCursorAtEnd}
              onMouseUp={keepCursorAtEnd}
              onSelect={keepCursorAtEnd}
              tabIndex={5}
              className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
              placeholder="••••••••"
            />
            <button
              type="button"
              onClick={() => setShowConfirmPassword((v) => !v)}
              tabIndex={6}
              className={`rounded-lg p-1.5 transition ${iconButtonClass}`}
              aria-label={showConfirmPassword ? copy.hidePassword : copy.showPassword}
            >
              {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </span>
        </label>

        <button
          type="submit"
          disabled={isLoading}
          tabIndex={7}
          className="flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-indigo-500 to-violet-500 px-4 py-3 text-sm font-bold text-white shadow-lg shadow-indigo-500/25 transition hover:from-indigo-400 hover:to-violet-400 disabled:opacity-60"
        >
          {isLoading && <Loader2 className="h-4 w-4 animate-spin" />}
          {isLoading ? copy.registering : copy.signUp}
        </button>

        <p className={`text-center text-sm ${mutedClass}`}>
          {copy.hasAccount}{' '}
          {onSwitchToLogin ? (
            <button
              type="button"
              tabIndex={8}
              onClick={onSwitchToLogin}
              className={`font-semibold transition ${linkClass}`}
            >
              {copy.signIn}
            </button>
          ) : (
            <Link to="/login" tabIndex={8} className={`font-semibold transition ${linkClass}`}>
              {copy.signIn}
            </Link>
          )}
        </p>
      </form>
    </>
  );
}
