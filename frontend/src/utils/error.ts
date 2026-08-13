// src/utils/error.ts

export function translateErrorMessage(message: string, lang: 'vi' | 'en' | string): string {
  if (!message) return '';

  const msgLower = message.toLowerCase();

  // Define translations for common error patterns
  const errors: Record<string, { vi: string; en: string }> = {
    'email hoặc mật khẩu không hợp lệ': {
      vi: 'Email hoặc mật khẩu không hợp lệ.',
      en: 'Invalid email or password.',
    },
    'invalid email or password': {
      vi: 'Email hoặc mật khẩu không hợp lệ.',
      en: 'Invalid email or password.',
    },
    'incorrect email or password': {
      vi: 'Email hoặc mật khẩu không chính xác.',
      en: 'Incorrect email or password.',
    },
    'user not found': {
      vi: 'Không tìm thấy người dùng.',
      en: 'User not found.',
    },
    'email already registered': {
      vi: 'Email này đã được đăng ký tài khoản.',
      en: 'Email is already registered.',
    },
    'user already exists': {
      vi: 'Người dùng đã tồn tại.',
      en: 'User already exists.',
    },
    'email already exists': {
      vi: 'Email đã tồn tại.',
      en: 'Email already exists.',
    },
    'incorrect password': {
      vi: 'Mật khẩu không chính xác.',
      en: 'Incorrect password.',
    },
    'password is too short': {
      vi: 'Mật khẩu quá ngắn.',
      en: 'Password is too short.',
    },
    'mã otp không hợp lệ hoặc đã hết hạn': {
      vi: 'Mã OTP không hợp lệ hoặc đã hết hạn.',
      en: 'Invalid or expired OTP code.',
    },
    'otp code is invalid or expired': {
      vi: 'Mã OTP không hợp lệ hoặc đã hết hạn.',
      en: 'Invalid or expired OTP code.',
    },
    'otp verification failed': {
      vi: 'Xác thực OTP thất bại.',
      en: 'OTP verification failed.',
    },
    'network error': {
      vi: 'Lỗi kết nối mạng.',
      en: 'Network connection error.',
    },
    'failed to fetch': {
      vi: 'Không thể kết nối đến máy chủ.',
      en: 'Could not connect to the server.',
    },
  };

  // Try exact match or substring match
  for (const [key, trans] of Object.entries(errors)) {
    if (msgLower.includes(key)) {
      return lang === 'vi' ? trans.vi : trans.en;
    }
  }

  return message;
}
