"""
Authentication service cho việc đăng ký, đăng nhập và quản lý token của người dùng.
"""
from datetime import datetime, timezone
import hashlib
import secrets
from typing import Any, Dict, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    create_token_pair,
    generate_otp,
    hash_otp,
    verify_otp_hash,
    TokenPair,
)
from app.core.email import email_service
from app.db.models import User, RefreshToken


class AuthServiceError(Exception):
    """Base exception cho auth service errors."""
    pass


class UserExistsError(AuthServiceError):
    """Người dùng đã tồn tại."""
    pass


class InvalidCredentialsError(AuthServiceError):
    """Thông tin đăng nhập không hợp lệ."""
    pass


class InvalidTokenError(AuthServiceError):
    """Token không hợp lệ hoặc đã hết hạn."""
    pass


class OTPRequiredError(AuthServiceError):
    """Yêu cầu xác thực OTP."""
    pass


class OTPCooldownError(AuthServiceError):
    """Chưa hết thời gian chờ gửi lại OTP."""
    pass


class OTPMaxAttemptsError(AuthServiceError):
    """Vượt quá số lần thử xác thực OTP tối đa."""
    pass


class AuthService:
    """
    Authentication service xử lý đăng ký, đăng nhập và quản lý token.
    """
    
    def __init__(self, session: AsyncSession, redis_client=None):
        self.session = session
        self.redis = redis_client
        # Sử dụng settings từ config
        self.OTP_EXPIRY_SECONDS = settings.otp_expire_minutes * 60
        self.OTP_COOLDOWN_SECONDS = settings.otp_resend_cooldown_seconds
        self.OTP_MAX_ATTEMPTS = settings.otp_max_verify_attempts
        self.OTP_CODE_LENGTH = settings.otp_code_length

    # =========================================================================
    # ĐĂNG KÝ (REGISTRATION)
    # =========================================================================
    
    async def register(
        self,
        email: str,
        password: str,
        full_name: Optional[str] = None,
    ) -> User:
        """
        Đăng ký người dùng mới.
        
        Args:
            email: Địa chỉ email người dùng
            password: Mật khẩu dạng plain text
            full_name: Họ tên đầy đủ (tùy chọn)
            
        Returns:
            User object đã tạo
            
        Raises:
            UserExistsError: Nếu email đã được đăng ký
        """
        # Kiểm tra nếu user đã tồn tại
        existing = await self.session.execute(
            select(User).where(User.email == email)
        )
        if existing.scalar_one_or_none():
            raise UserExistsError(f"Người dùng với email {email} đã tồn tại")
        
        # Tạo user
        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role_global="USER",
            is_active=True,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        
        return user
    
    # =========================================================================
    # ĐĂNG NHẬP (LOGIN)
    # =========================================================================
    
    async def login(
        self,
        email: str,
        password: str,
        ip_address: Optional[str] = None,
    ) -> Tuple[User, TokenPair]:
        """
        Xác thực người dùng và cấp token.
        
        Args:
            email: Email người dùng
            password: Mật khẩu dạng plain text
            ip_address: IP Client để audit
            
        Returns:
            Tuple của (User, TokenPair)
            
        Raises:
            InvalidCredentialsError: Nếu thông tin đăng nhập không hợp lệ
        """
        # Tìm user
        result = await self.session.execute(
            select(User).where(User.email == email).with_for_update()
        )
        user = result.scalar_one_or_none()
        
        if not user or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError("Email hoặc mật khẩu không hợp lệ")

        if getattr(user, "is_active", True) is False:
            raise InvalidCredentialsError("Tài khoản đã bị khóa")
        
        # Tạo tokens
        session_id = uuid4()
        token_pair, refresh_hash, refresh_expires = create_token_pair(
            str(user.id), user.role_global, str(session_id)
        )
        
        # Lưu refresh token
        refresh_token = RefreshToken(
            id=session_id,
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=refresh_expires,
            ip_address=ip_address,
        )
        self.session.add(refresh_token)
        
        # Cập nhật lần đăng nhập cuối
        user.last_login_at = datetime.now(timezone.utc)
        
        await self.session.flush()
        
        return user, token_pair

    async def login_with_google(
        self,
        google_info: Dict[str, Any],
        ip_address: Optional[str] = None,
    ) -> Tuple[User, TokenPair]:
        """
        Đăng nhập bằng Google. Nếu user chưa tồn tại thì tự tạo mới,
        nếu email đã tồn tại thì liên kết google_id vào user hiện có.
        """
        google_id = str(google_info.get("id") or "").strip()
        email = str(google_info.get("email") or "").strip().lower()
        full_name = google_info.get("name")
        avatar_url = google_info.get("picture")

        if not google_id or not email or google_info.get("email_verified") is not True:
            raise InvalidCredentialsError("Google không trả về danh tính và email đã xác minh")

        user = None
        if google_id:
            result = await self.session.execute(
                select(User).where(User.google_id == google_id).with_for_update()
            )
            user = result.scalar_one_or_none()

        if not user:
            result = await self.session.execute(
                select(User).where(User.email == email).with_for_update()
            )
            user = result.scalar_one_or_none()

        now = datetime.now(timezone.utc)
        if user:
            if getattr(user, "is_active", True) is False:
                raise InvalidCredentialsError("Tài khoản đã bị khóa")
            if user.google_id and user.google_id != google_id:
                raise InvalidCredentialsError("Email đã liên kết với một tài khoản Google khác")
            if google_id and not user.google_id:
                user.google_id = google_id
            if full_name and not user.full_name:
                user.full_name = full_name
            if avatar_url:
                user.avatar_url = avatar_url
            if not user.email_verified_at:
                user.email_verified_at = now
        else:
            user = User(
                email=email,
                password_hash=hash_password(secrets.token_urlsafe(48)),
                full_name=full_name,
                google_id=google_id or None,
                avatar_url=avatar_url,
                role_global="USER",
                is_active=True,
                email_verified_at=now,
            )
            self.session.add(user)
            await self.session.flush()
            await self.session.refresh(user)

        session_id = uuid4()
        token_pair, refresh_hash, refresh_expires = create_token_pair(
            str(user.id), user.role_global, str(session_id)
        )

        refresh_token = RefreshToken(
            id=session_id,
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=refresh_expires,
            ip_address=ip_address,
        )
        self.session.add(refresh_token)
        user.last_login_at = now

        await self.session.flush()
        return user, token_pair

    # =========================================================================
    # LÀM MỚI TOKEN (TOKEN REFRESH)
    # =========================================================================
    
    async def refresh(
        self,
        refresh_token: str,
        ip_address: Optional[str] = None,
    ) -> Tuple[User, TokenPair]:
        """
        Làm mới access token sử dụng refresh token.
        
        Args:
            refresh_token: Raw refresh token
            ip_address: IP Client để audit
            
        Returns:
            Tuple của (User, TokenPair mới)
            
        Raises:
            InvalidTokenError: Nếu refresh token không hợp lệ hoặc đã hết hạn
        """
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        owner_id = await self.session.scalar(
            select(RefreshToken.user_id)
            .where(RefreshToken.token_hash == token_hash)
            .where(RefreshToken.revoked_at.is_(None))
            .where(RefreshToken.expires_at > datetime.now(timezone.utc))
        )
        if owner_id is None:
            raise InvalidTokenError("Refresh token không hợp lệ hoặc đã hết hạn")
        user = await self.session.scalar(
            select(User).where(User.id == owner_id).with_for_update()
        )
        if user is None or not user.is_active:
            raise InvalidTokenError("Tài khoản không còn hoạt động")

        result = await self.session.execute(
            select(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .where(RefreshToken.user_id == owner_id)
            .where(RefreshToken.revoked_at.is_(None))
            .where(RefreshToken.expires_at > datetime.now(timezone.utc))
            .with_for_update()
        )
        valid_token = result.scalar_one_or_none()
        
        if not valid_token:
            raise InvalidTokenError("Refresh token không hợp lệ hoặc đã hết hạn")
        
        # Thu hồi token cũ
        valid_token.revoked_at = datetime.now(timezone.utc)
        
        # Tạo tokens mới
        session_id = uuid4()
        token_pair, refresh_hash, refresh_expires = create_token_pair(
            str(user.id), user.role_global, str(session_id)
        )
        
        # Lưu refresh token mới
        new_refresh = RefreshToken(
            id=session_id,
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=refresh_expires,
            ip_address=ip_address,
        )
        self.session.add(new_refresh)
        
        await self.session.flush()
        
        return user, token_pair
    
    # =========================================================================
    # ĐĂNG XUẤT (LOGOUT)
    # =========================================================================
    
    async def logout(
        self, user_id: UUID, refresh_token: Optional[str] = None,
        session_id: Optional[UUID] = None,
    ) -> None:
        """
        Đăng xuất người dùng bằng cách thu hồi refresh token.
        
        Args:
            user_id: ID người dùng
            refresh_token: Raw refresh token để thu hồi
        """
        if session_id is not None:
            query = select(RefreshToken).where(RefreshToken.id == session_id)
        elif refresh_token:
            token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
            query = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        else:
            return
        result = await self.session.execute(
            query.where(RefreshToken.user_id == user_id)
            .where(RefreshToken.revoked_at.is_(None))
            .with_for_update()
        )
        token = result.scalar_one_or_none()
        if token is not None:
            token.revoked_at = datetime.now(timezone.utc)
        
        await self.session.flush()

    # =========================================================================
    # QUẢN LÝ OTP (OTP MANAGEMENT)
    # =========================================================================
    
    def _normalize_email(self, email: str) -> str:
        return email.strip().lower()

    def _otp_key(self, email: str, intent_id: str) -> str:
        return f"otp:{intent_id}:{self._normalize_email(email)}"

    def _otp_attempts_key(self, email: str, intent_id: str) -> str:
        return f"otp_attempts:{intent_id}:{self._normalize_email(email)}"

    def _otp_cooldown_key(self, email: str, intent_id: str) -> str:
        return f"otp_cooldown:{intent_id}:{self._normalize_email(email)}"

    def _otp_email_cooldown_key(self, email: str) -> str:
        return f"otp_cooldown_email:{self._normalize_email(email)}"

    def _otp_verified_key(self, email: str, intent_id: str) -> str:
        return f"otp_verified:{intent_id}:{self._normalize_email(email)}"

    async def request_otp(self, email: str, intent_id: str, send_email: bool = True) -> dict:
        """Request OTP using the same resend policy as HealthCare."""
        if self.redis is None:
            raise AuthServiceError("OTP service is temporarily unavailable")
        normalized_email = self._normalize_email(email)
        key = self._otp_key(normalized_email, intent_id)
        attempts_key = self._otp_attempts_key(normalized_email, intent_id)
        cooldown_key = self._otp_cooldown_key(normalized_email, intent_id)
        email_cooldown_key = self._otp_email_cooldown_key(normalized_email)
        verified_key = self._otp_verified_key(normalized_email, intent_id)

        if self.redis:
            ttl = await self.redis.ttl(key)
            if ttl and ttl > 0:
                half_life = max(1, self.OTP_EXPIRY_SECONDS // 2)
                if ttl > half_life:
                    return {
                        "otp": None,
                        "already_sent": True,
                        "expires_left": ttl,
                        "cooldown_left": max(0, ttl - half_life),
                        "message": "OTP đã được gửi, vui lòng dùng mã đã nhận.",
                    }
                await self.redis.delete(key, attempts_key, verified_key)

            email_cooldown_ttl = await self.redis.ttl(email_cooldown_key)
            if email_cooldown_ttl and email_cooldown_ttl > 0:
                raise OTPCooldownError(
                    f"Bạn yêu cầu OTP quá nhiều lần. Vui lòng thử lại sau {email_cooldown_ttl} giây"
                )

            cooldown_ttl = await self.redis.ttl(cooldown_key)
            if cooldown_ttl and cooldown_ttl > 0:
                raise OTPCooldownError(
                    f"Vui lòng đợi {cooldown_ttl} giây trước khi yêu cầu OTP mới"
                )

        otp = generate_otp(self.OTP_CODE_LENGTH)
        otp_hash = hash_otp(otp, normalized_email, intent_id)

        if self.redis:
            await self.redis.setex(key, self.OTP_EXPIRY_SECONDS, otp_hash)
            await self.redis.setex(cooldown_key, self.OTP_COOLDOWN_SECONDS, "1")
            await self.redis.setex(email_cooldown_key, self.OTP_COOLDOWN_SECONDS, "1")
            await self.redis.delete(attempts_key)
            await self.redis.delete(verified_key)

        if send_email:
            sent = email_service.send_otp_email(email, otp, intent_id)
            if not sent:
                if self.redis:
                    await self.redis.delete(key, attempts_key, cooldown_key, email_cooldown_key, verified_key)
                raise AuthServiceError("Không thể gửi OTP qua email")

        return {
            "otp": otp,
            "already_sent": False,
            "expires_left": self.OTP_EXPIRY_SECONDS,
            "cooldown_left": self.OTP_COOLDOWN_SECONDS,
            "message": "Đã gửi OTP.",
        }
    
    async def verify_otp_details(self, email: str, intent_id: str, otp: str) -> dict:
        """
        Xác thực mã OTP và trả trạng thái chi tiết cho UI.
        """
        if not self.redis:
            return {
                "valid": False,
                "attempts_left": 0,
                "locked_or_expired": True,
                "message": "Không thể xác thực OTP lúc này",
            }
        
        normalized_email = self._normalize_email(email)
        key = self._otp_key(normalized_email, intent_id)
        attempts_key = self._otp_attempts_key(normalized_email, intent_id)
        verified_key = self._otp_verified_key(normalized_email, intent_id)
        
        # Check attempts
        attempts = await self.redis.get(attempts_key)
        if attempts and int(attempts) >= self.OTP_MAX_ATTEMPTS:
            await self.redis.delete(verified_key)
            await self.redis.delete(key)  # Vô hiệu hóa OTP
            await self.redis.delete(attempts_key)
            return {
                "valid": False,
                "attempts_left": 0,
                "locked_or_expired": True,
                "message": "Sai quá số lần cho phép. Vui lòng yêu cầu mã mới.",
            }
        
        stored_hash = await self.redis.get(key)
        
        if not stored_hash:
            return {
                "valid": False,
                "attempts_left": 0,
                "locked_or_expired": True,
                "message": "OTP hết hạn hoặc chưa được yêu cầu.",
            }
        
        if verify_otp_hash(otp, normalized_email, intent_id, stored_hash.decode()):
            ttl = await self.redis.ttl(key)
            verified_ttl = ttl if ttl and ttl > 0 else self.OTP_EXPIRY_SECONDS
            # Xóa OTP sau khi xác thực thành công
            await self.redis.delete(key)
            await self.redis.delete(attempts_key)
            await self.redis.setex(verified_key, verified_ttl, "1")
            return {
                "valid": True,
                "attempts_left": None,
                "locked_or_expired": False,
                "message": "OTP hợp lệ.",
            }
        
        # Tăng số lần thử
        attempts = await self.redis.incr(attempts_key)
        await self.redis.expire(attempts_key, self.OTP_EXPIRY_SECONDS)
        attempts_left = max(0, self.OTP_MAX_ATTEMPTS - int(attempts))

        if attempts_left <= 0:
            await self.redis.delete(key, attempts_key, verified_key)
            return {
                "valid": False,
                "attempts_left": 0,
                "locked_or_expired": True,
                "message": "Sai quá số lần cho phép. Vui lòng yêu cầu mã mới.",
            }

        return {
            "valid": False,
            "attempts_left": attempts_left,
            "locked_or_expired": False,
            "message": f"OTP không đúng. Còn {attempts_left} lần thử.",
        }

    async def verify_otp(self, email: str, intent_id: str, otp: str) -> bool:
        """Xác thực mã OTP, giữ tương thích với các flow cũ."""
        result = await self.verify_otp_details(email, intent_id, otp)
        return bool(result.get("valid"))

    async def _consume_verified_otp_or_verify(self, email: str, intent_id: str, otp: str) -> bool:
        """Consume a previously verified OTP, or verify the raw code directly."""
        if not self.redis:
            return False

        normalized_email = self._normalize_email(email)
        verified_key = self._otp_verified_key(normalized_email, intent_id)

        if await self.redis.exists(verified_key):
            await self.redis.delete(verified_key)
            return True

        valid = await self.verify_otp(normalized_email, intent_id, otp)
        if valid:
            await self.redis.delete(verified_key)
            return True
        return False
    
    # =========================================================================
    # QUẢN LÝ MẬT KHẨU (PASSWORD MANAGEMENT)
    # =========================================================================
    
    async def forgot_password(
        self,
        email: str,
        otp: str,
        new_password: str,
    ) -> bool:
        """
        Reset mật khẩu sau khi xác thực OTP.
        
        Args:
            email: Email người dùng
            otp: Mã OTP
            new_password: Mật khẩu mới
            
        Returns:
            True nếu mật khẩu đã được reset
            
        Raises:
            OTPRequiredError: Nếu OTP không hợp lệ
        """
        # Xác thực OTP
        if not await self._consume_verified_otp_or_verify(email, "password_reset", otp):
            raise OTPRequiredError("OTP không hợp lệ hoặc đã hết hạn")
        
        user = await self.session.scalar(
            select(User).where(User.email == email).with_for_update()
        )
        if user is None:
            return False

        user.password_hash = hash_password(new_password)
        await self._revoke_all_tokens(user.id)
        
        await self.session.flush()
        return True

    async def change_password(
        self,
        user_id: UUID,
        otp: str,
        current_password: str,
        new_password: str,
    ) -> bool:
        """
        Đổi mật khẩu cho user đã xác thực.
        
        Args:
            user_id: ID người dùng
            otp: Mã OTP
            current_password: Mật khẩu hiện tại để xác minh
            new_password: Mật khẩu mới
            
        Returns:
            True nếu mật khẩu được thay đổi
            
        Raises:
            InvalidCredentialsError: Nếu mật khẩu hiện tại sai
            OTPRequiredError: Nếu OTP không hợp lệ
        """
        # Lấy user
        result = await self.session.execute(
            select(User).where(User.id == user_id).with_for_update()
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise InvalidCredentialsError("Không tìm thấy người dùng")
        
        # Xác minh mật khẩu hiện tại
        if not verify_password(current_password, user.password_hash):
            raise InvalidCredentialsError("Mật khẩu hiện tại không chính xác")
        
        # Xác thực OTP
        if not await self._consume_verified_otp_or_verify(user.email, "password_change", otp):
            raise OTPRequiredError("OTP không hợp lệ hoặc đã hết hạn")
        
        # Cập nhật mật khẩu
        user.password_hash = hash_password(new_password)
        
        # Thu hồi tất cả refresh tokens
        await self._revoke_all_tokens(user_id)
        
        await self.session.flush()
        return True
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    async def _revoke_all_tokens(self, user_id: UUID) -> None:
        """Thu hồi tất cả refresh tokens của một người dùng."""
        await self.session.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id)
            .where(RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
    
    async def get_user_by_id(self, user_id: UUID) -> Optional[User]:
        """Lấy người dùng theo ID."""
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Lấy người dùng theo email."""
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()
