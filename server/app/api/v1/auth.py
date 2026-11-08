"""
Authentication API endpoints.
"""
import logging
import secrets
import json
import hashlib
from typing import Optional
from urllib.parse import urlencode, urlsplit

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response, Query
from fastapi.responses import RedirectResponse
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.api.deps import get_current_user, get_redis
from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    GoogleOAuth,
    get_cloudcode_manager,
)
from app.services.auth.auth_service import (
    AuthService,
    UserExistsError,
    InvalidCredentialsError,
    InvalidTokenError,
    OTPRequiredError,
    OTPCooldownError,
    AuthServiceError,
)
from app.services.auth.account_activity_service import AccountActivityService
from app.schemas.auth import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    AuthTokenResponse,
    OAuthExchangeRequest,
    RefreshRequest,
    OTPRequestRequest,
    OTPResponse,
    OTPVerifyRequest,
    OTPVerifyResponse,
    ForgotPasswordRequest,
    ChangePasswordRequest,
    UserResponse,
    RecentAccountActivityResponse,
)
from app.schemas.common import SuccessResponse
from app.db.models import User


router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)
_GOOGLE_AUTH_STATE_TTL_SECONDS = 600
_GOOGLE_EXCHANGE_TTL_SECONDS = 90
_CONSUME_OAUTH_STATE = """
local value = redis.call('GET', KEYS[1])
if not value then return nil end
redis.call('DEL', KEYS[1])
return value
"""

_AUTH_LIMITS = {
    "login": 10, "register": 10, "refresh": 30,
    "otp/request": 3, "otp/verify": 20,
    "forgot-password": 5, "change-password": 5,
}


async def _check_auth_rate_limit(request: Request, redis=Depends(get_redis)) -> None:
    """Bound authentication attempts across replicas; never trust raw XFF."""
    if redis is None:
        raise HTTPException(status_code=503, detail="Authentication protection is temporarily unavailable")
    action = request.url.path.split("/auth/", 1)[-1].rstrip("/")
    limit = _AUTH_LIMITS[action]
    address = request.client.host if request.client else "unknown"
    key = "auth-rate:" + hashlib.sha256(f"{action}:{address}".encode()).hexdigest()
    try:
        count, ttl = await redis.eval(
            "local n=redis.call('incr',KEYS[1]); "
            "if n==1 or redis.call('ttl',KEYS[1])<0 then redis.call('expire',KEYS[1],60) end; "
            "return {n,redis.call('ttl',KEYS[1])}", 1, key,
        )
    except RedisError as error:
        raise HTTPException(status_code=503, detail="Authentication protection is temporarily unavailable") from error
    if count > limit:
        raise HTTPException(status_code=429, detail="Too many authentication attempts", headers={"Retry-After": str(max(1, ttl))})


def _google_auth_state_key(state: str) -> str:
    return f"oauth:google-login:{state}"


def _google_exchange_key(code: str) -> str:
    return f"oauth:google-exchange:{code}"


async def _store_google_auth_state(state: str, redirect_uri: str, browser_nonce_hash: str, frontend_origin: Optional[str] = None) -> None:
    from app.services.infrastructure.redis_manager import get_redis as get_shared_redis

    client = await get_shared_redis()
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OAuth session storage is unavailable",
        )
    await client.setex(
        _google_auth_state_key(state),
        _GOOGLE_AUTH_STATE_TTL_SECONDS,
        json.dumps({"redirect_uri": redirect_uri, "browser_nonce_hash": browser_nonce_hash,
                    "frontend_origin": frontend_origin}),
    )


async def _consume_google_auth_state(state: str) -> Optional[dict]:
    from app.services.infrastructure.redis_manager import get_redis as get_shared_redis

    client = await get_shared_redis()
    if client is None:
        return None
    raw = await client.eval(_CONSUME_OAUTH_STATE, 1, _google_auth_state_key(state))
    if not raw:
        return None
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    return json.loads(raw)


async def _store_google_exchange(code: str, payload: dict) -> None:
    from app.services.infrastructure.redis_manager import get_redis as get_shared_redis

    client = await get_shared_redis()
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OAuth exchange storage is unavailable",
        )
    await client.setex(
        _google_exchange_key(code),
        _GOOGLE_EXCHANGE_TTL_SECONDS,
        json.dumps(payload, default=str),
    )


async def _consume_google_exchange(code: str) -> Optional[dict]:
    from app.services.infrastructure.redis_manager import get_redis as get_shared_redis

    client = await get_shared_redis()
    if client is None:
        return None
    raw = await client.eval(_CONSUME_OAUTH_STATE, 1, _google_exchange_key(code))
    if not raw:
        return None
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    return json.loads(raw)


def get_client_ip(request: Request) -> Optional[str]:
    """Use the ASGI peer after the server's explicit trusted-proxy policy."""
    return request.client.host if request.client else None


def _backend_redirect_uri(request: Request, path: str) -> str:
    base_url = str(request.base_url).rstrip("/")
    if "localhost" in base_url:
        base_url = base_url.replace("localhost", "127.0.0.1")
    return f"{base_url}{path}"


def _validated_frontend_origin(value: Optional[str]) -> str:
    """Only configured exact origins may receive the browser-bound OAuth code."""
    if value is None:
        return settings.FRONTEND_URL.rstrip("/")
    try:
        parsed = urlsplit(value)
    except ValueError:
        raise HTTPException(status_code=400, detail="Frontend origin is not allowed") from None
    allowed = {settings.FRONTEND_URL.rstrip("/"), *(item.strip().rstrip("/") for item in settings.CORS_ORIGINS.split(","))}
    if (parsed.scheme not in {"http", "https"} or not parsed.netloc
            or parsed.username is not None or parsed.password is not None
            or parsed.path not in {"", "/"} or parsed.query or parsed.fragment
            or value.rstrip("/") not in allowed):
        raise HTTPException(status_code=400, detail="Frontend origin is not allowed")
    return value.rstrip("/")


def _frontend_auth_redirect(path: str = "/auth/callback", *, frontend_origin: Optional[str] = None, **params) -> str:
    frontend_url = _validated_frontend_origin(frontend_origin)
    query = urlencode({k: v for k, v in params.items() if v is not None})
    return f"{frontend_url}{path}?{query}" if query else f"{frontend_url}{path}"


@router.get("/google/login")
async def google_login(
    request: Request,
    browser_nonce_hash: str = Query(..., pattern=r"^[0-9a-f]{64}$"),
    frontend_origin: Optional[str] = None,
):
    """Start Google login flow. Also requests Cloud Code scopes for account linking."""
    frontend_origin = _validated_frontend_origin(frontend_origin)
    if not GoogleOAuth.is_configured():
        return RedirectResponse(_frontend_auth_redirect("/login", frontend_origin=frontend_origin, google_error="google_not_configured"))
    state = secrets.token_urlsafe(32)
    redirect_uri = _backend_redirect_uri(request, "/api/v1/auth/google/callback")
    await _store_google_auth_state(state, redirect_uri, browser_nonce_hash, frontend_origin)
    return RedirectResponse(GoogleOAuth.get_auth_url(redirect_uri, state, prompt=""))


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
    error_description: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Handle Google login callback, issue app JWT, and link Cloud Code account if possible."""
    session = await _consume_google_auth_state(state) if state else None
    frontend_origin = session.get("frontend_origin") if session else None
    if error:
        return RedirectResponse(
            _frontend_auth_redirect("/login", frontend_origin=frontend_origin, google_error="google_authorization_denied")
        )
    if not code or not state:
        return RedirectResponse(
            _frontend_auth_redirect("/login", frontend_origin=frontend_origin, google_error="missing_google_code")
        )

    if not session or not session.get("browser_nonce_hash"):
        logger.info("Google login rejected: state_missing_or_expired")
        return RedirectResponse(
            _frontend_auth_redirect("/login", google_error="google_session_expired")
        )

    try:
        token = await GoogleOAuth.exchange_code(code, session["redirect_uri"])
        google_info = {
            "id": token.google_id,
            "email": token.email,
            "name": token.name,
            "picture": token.picture,
            "email_verified": token.email_verified,
        }
        auth_service = AuthService(db)
        user, token_pair = await auth_service.login_with_google(
            google_info=google_info,
            ip_address=get_client_ip(request),
        )
        await db.commit()

        if token.refresh_token:
            try:
                manager = get_cloudcode_manager()
                await manager.add_account_from_google_token(
                    token=token,
                    name=token.name,
                    owner_id=str(user.id),
                    actor_google_id=str(user.google_id),
                )
            except Exception as exc:
                logger.warning("Google login succeeded but Cloud Code link failed: %s", exc)

        exchange_code = secrets.token_urlsafe(48)
        await _store_google_exchange(
            exchange_code,
            {
                "access_token": token_pair.access_token,
                "refresh_token": token_pair.refresh_token,
                "token_type": token_pair.token_type,
                "expires_in": token_pair.expires_in,
                "user": UserResponse.model_validate(user).model_dump(mode="json"),
                "browser_nonce_hash": session["browser_nonce_hash"],
            },
        )
        return RedirectResponse(_frontend_auth_redirect(frontend_origin=frontend_origin, code=exchange_code))
    except InvalidCredentialsError:
        logger.info("Google login rejected: identity_or_account_not_accepted")
        return RedirectResponse(_frontend_auth_redirect("/login", frontend_origin=frontend_origin, google_error="invalid_google_credentials"))
    except Exception:
        logger.exception("Google login callback failed")
        return RedirectResponse(_frontend_auth_redirect("/login", frontend_origin=frontend_origin, google_error="google_login_failed"))


@router.post("/google/exchange", response_model=AuthTokenResponse)
async def exchange_google_login(payload: OAuthExchangeRequest, response: Response):
    """Consume a short-lived OAuth code; application tokens never appear in URLs."""
    token_payload = await _consume_google_exchange(payload.code)
    if token_payload is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth exchange code is invalid or expired",
        )
    received_hash = hashlib.sha256(payload.browser_nonce.encode("utf-8")).hexdigest()
    if not secrets.compare_digest(
        received_hash, token_payload.get("browser_nonce_hash", "")
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth exchange code is invalid or expired",
        )
    response.set_cookie(
        key="refresh_token",
        value=token_payload["refresh_token"],
        httponly=True,
        secure=settings.APP_ENV.lower() in {"prod", "production"},
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
    )
    return token_payload


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(_check_auth_rate_limit)])
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user account.
    """
    auth_service = AuthService(db)
    
    try:
        user = await auth_service.register(
            email=data.email,
            password=data.password,
            full_name=data.full_name,
        )
        await db.commit()
        return RegisterResponse(user=UserResponse.model_validate(user))
    except UserExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )


@router.post("/login", response_model=AuthTokenResponse, dependencies=[Depends(_check_auth_rate_limit)])
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """
    Authenticate user and issue tokens.
    """
    auth_service = AuthService(db)
    
    try:
        user, token_pair = await auth_service.login(
            email=data.email,
            password=data.password,
            ip_address=get_client_ip(request),
        )
        await db.commit()
        
        # Set refresh token in HTTP-only cookie
        response.set_cookie(
            key="refresh_token",
            value=token_pair.refresh_token,
            httponly=True,
            secure=True,
            samesite="lax",
            max_age=7 * 24 * 60 * 60,  # 7 days
        )
        
        return AuthTokenResponse(
            access_token=token_pair.access_token,
            refresh_token=token_pair.refresh_token,
            expires_in=token_pair.expires_in,
            user=UserResponse.model_validate(user),
        )
    except InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )


@router.post("/refresh", response_model=AuthTokenResponse, dependencies=[Depends(_check_auth_rate_limit)])
async def refresh_token(
    request: Request,
    response: Response,
    data: Optional[RefreshRequest] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Refresh access token using refresh token.
    Token can be provided in body or cookie.
    """
    # Get refresh token from body or cookie
    refresh_token = None
    if data and data.refresh_token:
        refresh_token = data.refresh_token
    else:
        refresh_token = request.cookies.get("refresh_token")
    
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token required",
        )
    
    auth_service = AuthService(db)
    
    try:
        user, token_pair = await auth_service.refresh(
            refresh_token=refresh_token,
            ip_address=get_client_ip(request),
        )
        await db.commit()
        
        # Update cookie
        response.set_cookie(
            key="refresh_token",
            value=token_pair.refresh_token,
            httponly=True,
            secure=True,
            samesite="lax",
            max_age=7 * 24 * 60 * 60,
        )
        
        return AuthTokenResponse(
            access_token=token_pair.access_token,
            refresh_token=token_pair.refresh_token,
            expires_in=token_pair.expires_in,
            user=UserResponse.model_validate(user),
        )
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )


@router.post("/logout", response_model=SuccessResponse)
async def logout(
    request: Request,
    response: Response,
    data: Optional[RefreshRequest] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Logout user and invalidate refresh token.
    """
    refresh_token = data.refresh_token if data and data.refresh_token else request.cookies.get("refresh_token")
    session_id = getattr(getattr(request, "state", None), "auth_session_id", None)
    
    if session_id or refresh_token:
        auth_service = AuthService(db)
        await auth_service.logout(current_user.id, refresh_token, session_id=session_id)
        await db.commit()
    
    # Clear cookie
    response.delete_cookie("refresh_token")
    
    return SuccessResponse(message="Logged out successfully")


@router.post("/otp/request", response_model=OTPResponse, dependencies=[Depends(_check_auth_rate_limit)])
async def request_otp(
    data: OTPRequestRequest,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """
    Request OTP for email verification.
    """
    auth_service = AuthService(db, redis)
    
    try:
        result = await auth_service.request_otp(data.email, data.intent_id)
    except OTPCooldownError as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e),
        )
    except AuthServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    except RedisError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OTP service is temporarily unavailable",
        ) from e

    return OTPResponse(
        message=result.get("message", "OTP sent to email"),
        expires_in=result.get("expires_left", 300),
        already_sent=result.get("already_sent", False),
        expires_left=result.get("expires_left", 300),
        cooldown_left=result.get("cooldown_left", 60),
    )


@router.post("/otp/verify", response_model=OTPVerifyResponse, dependencies=[Depends(_check_auth_rate_limit)])
async def verify_otp(
    data: OTPVerifyRequest,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """
    Verify OTP code.
    """
    auth_service = AuthService(db, redis)
    
    try:
        result = await auth_service.verify_otp_details(data.email, data.intent_id, data.otp)
    except RedisError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OTP service is temporarily unavailable",
        ) from e
    
    return OTPVerifyResponse(
        valid=result["valid"],
        message=result["message"],
        attempts_left=result.get("attempts_left"),
        locked_or_expired=result.get("locked_or_expired", False),
    )


@router.post("/forgot-password", response_model=SuccessResponse, dependencies=[Depends(_check_auth_rate_limit)])
async def forgot_password(
    data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """
    Reset password using OTP verification.
    """
    auth_service = AuthService(db, redis)
    
    try:
        await auth_service.forgot_password(
            email=data.email,
            otp=data.otp,
            new_password=data.new_password,
        )
        await db.commit()
        return SuccessResponse(message="Password reset successfully")
    except OTPRequiredError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except RedisError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OTP service is temporarily unavailable",
        ) from e


@router.post("/change-password", response_model=SuccessResponse, dependencies=[Depends(_check_auth_rate_limit)])
async def change_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """
    Change password for authenticated user.
    """
    auth_service = AuthService(db, redis)
    
    try:
        await auth_service.change_password(
            user_id=current_user.id,
            otp=data.otp,
            current_password=data.current_password,
            new_password=data.new_password,
        )
        await db.commit()
        return SuccessResponse(message="Password changed successfully")
    except InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except OTPRequiredError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except RedisError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OTP service is temporarily unavailable",
        ) from e


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """
    Get current authenticated user information.
    """
    return UserResponse.model_validate(current_user)


@router.get("/recent-activity", response_model=RecentAccountActivityResponse)
async def get_recent_account_activity(
    limit: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return recent persisted events visible to the authenticated user."""
    return await AccountActivityService(db).list_recent(current_user, limit)
