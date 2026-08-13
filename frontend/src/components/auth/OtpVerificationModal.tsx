import { useEffect, useRef, useState } from 'react';
import { Loader2, X } from 'lucide-react';
import { apiClient } from '@/lib/api';
import { useI18n } from '@/lib/i18n';

interface OtpVerificationModalProps {
  open: boolean;
  email: string;
  purpose: 'forgot' | 'change';
  onVerified: (otp: string) => void;
  onClose: () => void;
}

export function OtpVerificationModal({
  open,
  email,
  purpose,
  onVerified,
  onClose,
}: OtpVerificationModalProps) {
  const [digits, setDigits] = useState<string[]>(Array(6).fill(''));
  const inputsRef = useRef<(HTMLInputElement | null)[]>([]);
  const [requesting, setRequesting] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [expiresLeft, setExpiresLeft] = useState<number | null>(null);
  const [cooldownLeft, setCooldownLeft] = useState<number | null>(null);
  const [attemptsLeft, setAttemptsLeft] = useState<number | null>(null);
  const [lockedOrExpired, setLockedOrExpired] = useState(false);
  const { language } = useI18n();
  const [isDark, setIsDark] = useState(() => {
    if (typeof window !== 'undefined') {
      return document.documentElement.classList.contains('dark');
    }
    return true;
  });

  useEffect(() => {
    if (!open) return;
    setIsDark(document.documentElement.classList.contains('dark'));
  }, [open]);

  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const displayEmail = email?.trim() || (language === 'vi' ? 'email của bạn' : 'your email');
  const intentId = purpose === 'change' ? 'password_change' : 'password_reset';

  useEffect(() => {
    if (!open) {
      setDigits(Array(6).fill(''));
      setExpiresLeft(null);
      setCooldownLeft(null);
      setAttemptsLeft(null);
      setLockedOrExpired(false);
      setMessage('');
      setError('');
      return;
    }

    setRequesting(true);
    setMessage('');
    setError('');
    setAttemptsLeft(null);
    setLockedOrExpired(false);

    apiClient.requestOtp(email, intentId)
      .then((res) => {
        setMessage(
          res.message ||
            (res.alreadySent
              ? (language === 'vi' ? 'OTP đã được gửi, vui lòng dùng mã đã nhận.' : 'OTP has been sent, please use the code received.')
              : (language === 'vi' ? 'Đã gửi mã OTP đến email của bạn.' : 'OTP code has been sent to your email.'))
        );
        setExpiresLeft(res.expiresLeft || 300);
        setCooldownLeft(res.cooldownLeft || 60);
        setTimeout(() => {
          inputsRef.current?.[0]?.focus();
        }, 200);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : (language === 'vi' ? 'Không thể gửi OTP' : 'Failed to send OTP'));
      })
      .finally(() => setRequesting(false));
  }, [open, email, intentId, language]);

  useEffect(() => {
    if (!open) return;

    const timer = setInterval(() => {
      setExpiresLeft((prev) => (typeof prev === 'number' && prev > 0 ? prev - 1 : prev));
      setCooldownLeft((prev) => (typeof prev === 'number' && prev > 0 ? prev - 1 : prev));
    }, 1000);

    return () => clearInterval(timer);
  }, [open]);

  const handleChangeDigit = (index: number, value: string) => {
    if (!/^[0-9]?$/.test(value)) return;
    setDigits((prev) => {
      const next = [...prev];
      next[index] = value;
      return next;
    });
    if (value && index < digits.length - 1) {
      inputsRef.current[index + 1]?.focus();
    }
  };

  const handleKeyDown = (index: number, e: React.KeyboardEvent) => {
    if (e.key === 'Backspace' && !digits[index] && index > 0) {
      e.preventDefault();
      inputsRef.current[index - 1]?.focus();
    }
    if (e.key === 'ArrowLeft' && index > 0) {
      e.preventDefault();
      inputsRef.current[index - 1]?.focus();
    }
    if (e.key === 'ArrowRight' && index < digits.length - 1) {
      e.preventDefault();
      inputsRef.current[index + 1]?.focus();
    }
  };

  const code = digits.join('');

  const handleVerify = async () => {
    if (code.length !== 6) {
      setError(language === 'vi' ? 'Vui lòng nhập đủ 6 số OTP.' : 'Please enter all 6 OTP digits.');
      return;
    }

    setVerifying(true);
    setError('');
    setMessage('');

    try {
      const result = await apiClient.verifyOtp(email, code, intentId);
      setAttemptsLeft(result.attemptsLeft ?? null);
      setLockedOrExpired(Boolean(result.lockedOrExpired));
      if (result.valid) {
        setMessage(result.message || (language === 'vi' ? 'Xác thực OTP thành công.' : 'OTP verified successfully.'));
        onVerified(code);
      } else {
        setDigits(Array(6).fill(''));
        inputsRef.current?.[0]?.focus();
        setError(result.message || (language === 'vi' ? 'Mã OTP không hợp lệ hoặc đã hết hạn.' : 'Invalid or expired OTP code.'));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : (language === 'vi' ? 'Không thể xác thực OTP' : 'Failed to verify OTP'));
    } finally {
      setVerifying(false);
    }
  };

  const handleResend = () => {
    if (requesting || (cooldownLeft && cooldownLeft > 0)) return;

    setRequesting(true);
    setError('');
    setMessage('');
    setAttemptsLeft(null);
    setLockedOrExpired(false);

    apiClient.requestOtp(email, intentId)
      .then((res) => {
        setMessage(
          res.message ||
            (res.alreadySent
              ? (language === 'vi' ? 'OTP đã được gửi, vui lòng dùng mã đã nhận.' : 'OTP has been sent, please use the code received.')
              : (language === 'vi' ? 'Đã gửi lại mã OTP.' : 'OTP code resent.'))
        );
        setExpiresLeft(res.expiresLeft || 300);
        setCooldownLeft(res.cooldownLeft || 60);
        setDigits(Array(6).fill(''));
        setTimeout(() => {
          inputsRef.current?.[0]?.focus();
        }, 200);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : (language === 'vi' ? 'Không thể gửi lại OTP' : 'Failed to resend OTP'));
      })
      .finally(() => setRequesting(false));
  };

  const disabled = verifying || requesting;
  const inputDisabled = disabled || lockedOrExpired || (expiresLeft !== null && expiresLeft <= 0);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 px-4 backdrop-blur-sm">
      <div className={`w-full max-w-md overflow-hidden rounded-3xl border shadow-2xl transition ${
        isDark 
          ? 'border-white/10 bg-[#171820] text-slate-100 shadow-black/50' 
          : 'border-slate-200 bg-white text-slate-900 shadow-slate-300/40'
      }`}>
        <div className={`flex items-start justify-between border-b px-6 py-5 ${isDark ? 'border-white/10' : 'border-slate-100'}`}>
          <div>
            <h2 className="text-lg font-semibold">
              {purpose === 'change' 
                ? (language === 'vi' ? 'Xác thực đổi mật khẩu' : 'Change Password Verification') 
                : (language === 'vi' ? 'Xác thực đặt lại mật khẩu' : 'Reset Password Verification')}
            </h2>
          </div>
          <button
            type="button"
            className={`rounded-xl p-2 transition ${
              isDark 
                ? 'text-slate-500 hover:bg-white/10 hover:text-slate-100' 
                : 'text-slate-400 hover:bg-slate-100 hover:text-slate-900'
            }`}
            onClick={onClose}
            aria-label={language === 'vi' ? 'Đóng' : 'Close'}
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-6 px-6 py-6 text-center">
          <div className="space-y-2">
            <p className={`text-sm ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
              {language === 'vi' ? 'Mã OTP đã được gửi tới ' : 'OTP code has been sent to '}{' '}
              <span className={`font-semibold ${isDark ? 'text-slate-100' : 'text-slate-900'}`}>{displayEmail}</span>
            </p>
            <p className={`text-xs ${isDark ? 'text-slate-500' : 'text-slate-400'}`}>
              {language === 'vi' ? 'Nhập ' : 'Enter '}{' '}
              <span className={`font-semibold ${isDark ? 'text-slate-300' : 'text-slate-700'}`}>
                {language === 'vi' ? '6 chữ số' : '6 digits'}
              </span>{' '}
              {language === 'vi' ? 'để tiếp tục' : 'to continue'}
            </p>

            <div className="mt-4 flex justify-center gap-2">
              {digits.map((d, idx) => (
                <input
                  key={idx}
                  ref={(el) => (inputsRef.current[idx] = el)}
                  type="tel"
                  inputMode="numeric"
                  maxLength={1}
                  className={`h-12 w-12 rounded-2xl border text-center text-lg font-semibold outline-none transition focus:ring-2 disabled:opacity-50 ${
                    isDark 
                      ? 'border-white/10 bg-black/25 text-slate-100 focus:border-indigo-300/60 focus:ring-indigo-400/20' 
                      : 'border-slate-200 bg-slate-50 text-slate-900 focus:border-indigo-400/60 focus:ring-indigo-400/20'
                  }`}
                  value={d}
                  disabled={inputDisabled}
                  onChange={(e) => handleChangeDigit(idx, e.target.value)}
                  onKeyDown={(e) => handleKeyDown(idx, e)}
                />
              ))}
            </div>
          </div>

          {expiresLeft !== null && expiresLeft > 0 && (
            <p className={`text-xs ${isDark ? 'text-slate-500' : 'text-slate-400'}`}>
              {language === 'vi' ? 'Mã OTP sẽ hết hạn sau ' : 'OTP will expire in '}{' '}
              <span className={`font-semibold ${isDark ? 'text-slate-300' : 'text-slate-700'}`}>{expiresLeft}s</span>
            </p>
          )}
          {attemptsLeft !== null && attemptsLeft > 0 && (
            <p className={`text-xs ${isDark ? 'text-amber-300' : 'text-amber-600'}`}>
              {language === 'vi' 
                ? `Còn ${attemptsLeft} lần nhập mã.` 
                : `${attemptsLeft} verification attempts left.`}
            </p>
          )}
          {(lockedOrExpired || (expiresLeft !== null && expiresLeft <= 0)) && (
            <p className={`text-xs ${isDark ? 'text-red-300' : 'text-red-600'}`}>
              {language === 'vi' 
                ? 'Mã hiện tại không còn dùng được. Vui lòng gửi lại OTP mới.' 
                : 'Current code has expired or is invalid. Please request a new OTP.'}
            </p>
          )}

          {message && <p className={`text-sm ${isDark ? 'text-emerald-300' : 'text-emerald-600'}`}>{message}</p>}
          {error && <p className={`text-sm ${isDark ? 'text-red-300' : 'text-red-600'}`}>{error}</p>}

          <div className="flex items-center justify-between gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={disabled}
              className={`rounded-2xl border px-4 py-2.5 text-sm transition disabled:opacity-50 ${
                isDark 
                  ? 'border-white/10 text-slate-300 hover:bg-white/10' 
                  : 'border-slate-200 text-slate-700 hover:bg-slate-50'
              }`}
            >
              {language === 'vi' ? 'Hủy' : 'Cancel'}
            </button>

            <div className="flex gap-2">
              <button
                type="button"
                onClick={handleResend}
                disabled={disabled || (cooldownLeft !== null && cooldownLeft > 0)}
                className={`rounded-2xl border px-4 py-2.5 text-sm transition disabled:opacity-50 ${
                  isDark 
                    ? 'border-white/10 text-slate-300 hover:bg-white/10' 
                    : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                }`}
              >
                {cooldownLeft && cooldownLeft > 0 
                  ? (language === 'vi' ? `Gửi lại (${cooldownLeft}s)` : `Resend (${cooldownLeft}s)`) 
                  : (language === 'vi' ? 'Gửi lại OTP' : 'Resend OTP')}
              </button>

              <button
                type="button"
                onClick={handleVerify}
                disabled={inputDisabled || code.length !== 6}
                className="inline-flex items-center justify-center gap-2 rounded-2xl bg-indigo-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
              >
                {verifying && <Loader2 className="h-4 w-4 animate-spin" />}
                {verifying 
                  ? (language === 'vi' ? 'Đang xác thực...' : 'Verifying...') 
                  : (language === 'vi' ? 'Xác nhận' : 'Confirm')}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
