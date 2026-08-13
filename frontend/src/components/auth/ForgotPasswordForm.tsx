import { useState } from 'react';
import { Eye, EyeOff, Loader2 } from 'lucide-react';
import { useI18n } from '@/lib/i18n';

interface ForgotPasswordFormProps {
  isDark?: boolean;
  onSubmit: (data: { email: string; newPassword: string; confirmPassword: string }) => void;
  onBackToLogin: () => void;
  loading?: boolean;
}

export function ForgotPasswordForm({ isDark = true, onSubmit, onBackToLogin, loading }: ForgotPasswordFormProps) {
  const { t } = useI18n();
  const [email, setEmail] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({ email, newPassword, confirmPassword });
  };

  const copy = t.auth;
  const labelClass = isDark ? 'text-slate-300' : 'text-slate-700';
  const mutedClass = isDark ? 'text-slate-400' : 'text-slate-500';
  const fieldClass = isDark
    ? 'border-white/[0.07] bg-white/[0.03] text-slate-100 focus-within:border-indigo-300/40'
    : 'border-slate-200 bg-slate-50/80 text-slate-900 focus-within:border-indigo-400/60';
  const inputClass = isDark
    ? 'placeholder:text-slate-600 selection:bg-transparent selection:text-inherit'
    : 'placeholder:text-slate-400 selection:bg-transparent selection:text-inherit';
  const iconButtonClass = isDark
    ? 'text-slate-500 hover:bg-white/10 hover:text-slate-200'
    : 'text-slate-400 hover:bg-slate-100 hover:text-slate-700';
  const linkClass = isDark ? 'text-indigo-300 hover:text-indigo-200' : 'text-indigo-600 hover:text-indigo-500';

  const moveCursorToEnd = (event: React.SyntheticEvent<HTMLInputElement>) => {
    const input = event.currentTarget;
    window.requestAnimationFrame(() => {
      const end = input.value.length;
      try {
        input.setSelectionRange(end, end);
      } catch {
        // Ignore unsupported selection range modes.
      }
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <label className="block">
        <span className={`text-sm font-medium ${labelClass}`}>{copy.email}</span>
        <input
          id="email-forgot"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onFocus={moveCursorToEnd}
          onMouseUp={moveCursorToEnd}
          onSelect={moveCursorToEnd}
          tabIndex={1}
          className={`mt-2 w-full rounded-2xl border px-4 py-3 text-sm outline-none transition ${fieldClass} ${inputClass}`}
          placeholder="you@example.com"
        />
      </label>

      <label className="block">
        <span className={`text-sm font-medium ${labelClass}`}>{copy.newPassword}</span>
        <span className={`mt-2 flex items-center gap-2 rounded-2xl border px-4 py-3 transition ${fieldClass}`}>
          <input
            id="new-password"
            type={showNewPassword ? 'text' : 'password'}
            autoComplete="new-password"
            required
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            onFocus={moveCursorToEnd}
            onMouseUp={moveCursorToEnd}
            onSelect={moveCursorToEnd}
            tabIndex={2}
            className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
            placeholder="••••••••"
          />
          <button
            type="button"
            onClick={() => setShowNewPassword((v) => !v)}
            tabIndex={3}
            className={`rounded-lg p-1.5 transition ${iconButtonClass}`}
            aria-label={showNewPassword ? copy.hidePassword : copy.showPassword}
          >
            {showNewPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </span>
      </label>

      <label className="block">
        <span className={`text-sm font-medium ${labelClass}`}>{copy.confirmPassword}</span>
        <span className={`mt-2 flex items-center gap-2 rounded-2xl border px-4 py-3 transition ${fieldClass}`}>
          <input
            id="confirm-password"
            type={showConfirmPassword ? 'text' : 'password'}
            autoComplete="new-password"
            required
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            onFocus={moveCursorToEnd}
            onMouseUp={moveCursorToEnd}
            onSelect={moveCursorToEnd}
            tabIndex={4}
            className={`w-full bg-transparent text-sm outline-none ${inputClass}`}
            placeholder="••••••••"
          />
          <button
            type="button"
            onClick={() => setShowConfirmPassword((v) => !v)}
            tabIndex={5}
            className={`rounded-lg p-1.5 transition ${iconButtonClass}`}
            aria-label={showConfirmPassword ? copy.hidePassword : copy.showPassword}
          >
            {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </span>
      </label>

      <button
        type="submit"
        disabled={loading}
        tabIndex={6}
        className="flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-indigo-500 to-violet-500 px-4 py-3 text-sm font-bold text-white shadow-lg shadow-indigo-500/25 transition hover:from-indigo-400 hover:to-violet-400 disabled:opacity-60"
      >
        {loading && <Loader2 className="h-4 w-4 animate-spin" />}
        {loading ? copy.processing : copy.sendOtp}
      </button>

      <div className="flex items-center justify-center gap-2 pt-1">
        <span className={`text-sm ${mutedClass}`}>{copy.backLogin}</span>
        <button
          type="button"
          onClick={onBackToLogin}
          tabIndex={7}
          className={`text-sm font-semibold transition ${linkClass}`}
        >
          {copy.signIn}
        </button>
      </div>
    </form>
  );
}
