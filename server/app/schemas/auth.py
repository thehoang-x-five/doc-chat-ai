"""
Authentication Pydantic schemas.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# =============================================================================
# REQUEST SCHEMAS
# =============================================================================

class EmailRequest(BaseModel):
    """Canonical mailbox identity shared by authentication requests."""
    email: EmailStr

    @field_validator("email")
    @classmethod
    def canonical_email(cls, value: str) -> str:
        return value.strip().lower()


class RegisterRequest(EmailRequest):
    """User registration request."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=64)
    full_name: Optional[str] = Field(None, max_length=255)


class LoginRequest(EmailRequest):
    """User login request."""
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=1024)


class RefreshRequest(BaseModel):
    """Token refresh request."""
    refresh_token: str = Field(..., min_length=1, max_length=512)


class OTPRequestRequest(EmailRequest):
    """OTP request."""
    email: EmailStr
    intent_id: str = Field(..., pattern="^(password_reset|email_verify|password_change)$")


class OTPVerifyRequest(EmailRequest):
    """OTP verification request."""
    email: EmailStr
    intent_id: str = Field(..., pattern="^(password_reset|email_verify|password_change)$")
    otp: str = Field(..., pattern=r"^[0-9]{6}$")


class ForgotPasswordRequest(EmailRequest):
    """Password reset request."""
    email: EmailStr
    otp: str = Field(..., pattern=r"^[0-9]{6}$")
    new_password: str = Field(..., min_length=8, max_length=64)


class ChangePasswordRequest(BaseModel):
    """Password change request."""
    otp: str = Field(..., pattern=r"^[0-9]{6}$")
    current_password: str = Field(..., min_length=1, max_length=1024)
    new_password: str = Field(..., min_length=8, max_length=64)


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class UserResponse(BaseModel):
    """User information response."""
    id: UUID
    email: str
    full_name: Optional[str]
    google_id: Optional[str] = None
    avatar_url: Optional[str] = None
    role_global: str
    is_active: bool = True
    email_verified_at: Optional[datetime] = None
    created_by: Optional[UUID] = None
    created_at: datetime
    last_login_at: Optional[datetime]
    
    model_config = ConfigDict(from_attributes=True)


class RecentAccountActivityItem(BaseModel):
    id: str
    type: str
    occurred_at: datetime
    title: Optional[str] = None
    detail: Optional[str] = None


class RecentAccountActivityResponse(BaseModel):
    items: list[RecentAccountActivityItem]
    limit: int


class AuthTokenResponse(BaseModel):
    """Authentication token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class OAuthExchangeRequest(BaseModel):
    """One-time browser code exchanged for application tokens."""

    code: str = Field(..., min_length=32, max_length=256)
    browser_nonce: str = Field(..., min_length=32, max_length=128)


class RegisterResponse(BaseModel):
    """Registration response."""
    user: UserResponse
    message: str = "Registration successful"


class OTPResponse(BaseModel):
    """OTP request response."""
    message: str = "OTP sent to email"
    expires_in: int = 300
    already_sent: bool = False
    expires_left: int = 300
    cooldown_left: int = 60


class OTPVerifyResponse(BaseModel):
    """OTP verification response."""
    valid: bool
    message: str
    attempts_left: Optional[int] = None
    locked_or_expired: bool = False
