"""
Cloud Code API endpoints.

Provides endpoints for managing Google Cloud Code accounts
which enable FREE access to Claude and Gemini models.
"""
from typing import List, Optional
import secrets
import asyncio
from fastapi import APIRouter, HTTPException, Query, Depends, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    get_cloudcode_manager,
    GoogleOAuth,
    CloudCodeAccount,
)
from app.db.session import get_db
from app.api.deps import get_current_user, get_current_user_optional
from app.db.models import User

router = APIRouter(prefix="/cloudcode", tags=["Cloud Code"])

# OAuth session storage (in-memory)
_oauth_sessions: dict = {}


async def _visible_cloudcode_accounts(
    accounts: List[CloudCodeAccount],
    user: User,
    db: AsyncSession,
) -> tuple[List[CloudCodeAccount], set[str], set[str]]:
    """Return accounts connected to the current user through owner ids and Google emails."""
    if user.role_global == "ADMIN":
        owner_ids = {str(getattr(a, "owner_id", "") or "") for a in accounts}
        emails = {a.email.lower() for a in accounts if a.email}
        return accounts, owner_ids, emails

    result = await db.execute(select(User.id, User.email))
    users = [(str(row[0]), str(row[1]).lower()) for row in result.all() if row[1]]

    owner_ids = {str(user.id)}
    emails = {str(user.email).lower()}

    changed = True
    while changed:
        changed = False
        for user_id, email in users:
            if email in emails and user_id not in owner_ids:
                owner_ids.add(user_id)
                changed = True
        for account in accounts:
            owner_id = str(getattr(account, "owner_id", "") or "")
            email = str(account.email or "").lower()
            if owner_id in owner_ids or email in emails:
                if owner_id and owner_id not in owner_ids:
                    owner_ids.add(owner_id)
                    changed = True
                if email and email not in emails:
                    emails.add(email)
                    changed = True

    visible = [
        account
        for account in accounts
        if str(getattr(account, "owner_id", "") or "") in owner_ids
        or str(account.email or "").lower() in emails
    ]
    return visible, owner_ids, emails


def _account_in_linked_group(account: CloudCodeAccount, owner_ids: set[str], emails: set[str]) -> bool:
    owner_id = str(getattr(account, "owner_id", "") or "")
    email = str(account.email or "").lower()
    return owner_id in owner_ids or email in emails


# =============================================================================
# SCHEMAS
# =============================================================================

class OAuthUrlResponse(BaseModel):
    """OAuth URL response."""
    auth_url: str
    state: str


class OAuthStartResponse(BaseModel):
    """OAuth start response for frontend."""
    authUrl: str
    sessionId: str
    redirectUri: str


class OAuthStatusResponse(BaseModel):
    """OAuth status response."""
    completed: bool
    success: Optional[bool] = None
    error: Optional[str] = None
    account: Optional[dict] = None


class OAuthCallbackRequest(BaseModel):
    """OAuth callback request."""
    code: str
    redirect_uri: str
    state: Optional[str] = None


class AddRefreshTokenRequest(BaseModel):
    """Add account using refresh token."""
    email: str = ""  # Optional - will be auto-fetched from Google if empty
    refresh_token: str


class AccountResponse(BaseModel):
    """Account response."""
    id: str
    email: str
    name: Optional[str] = None
    is_available: bool
    total_requests: int
    total_failures: int
    last_used: Optional[str] = None
    isOwn: Optional[bool] = None
    isDefault: Optional[bool] = None
    quotas: Optional[dict] = None
    models: Optional[List[dict]] = None  # Full list of models with quota


class AccountListResponse(BaseModel):
    """Account list response."""
    accounts: List[AccountResponse]
    total: int


class StatisticsResponse(BaseModel):
    """Statistics response."""
    total_accounts: int
    available_accounts: int
    total_requests: int
    total_failures: int


class GenerateRequest(BaseModel):
    """Generate content request."""
    prompt: str
    model: str = Field(default="gemini-3.5-flash", description="Model to use")
    system_prompt: Optional[str] = None
    max_tokens: int = Field(default=1024, ge=1, le=8192)
    temperature: float = Field(default=0.7, ge=0, le=2)


class GenerateResponse(BaseModel):
    """Generate content response."""
    success: bool
    content: Optional[str] = None
    model: Optional[str] = None
    account_email: Optional[str] = None
    latency_ms: Optional[int] = None
    error: Optional[str] = None


# =============================================================================
# OAUTH ENDPOINTS - Using local callback server (like Antigravity)
# =============================================================================

@router.post("/oauth/start", response_model=OAuthStartResponse)
async def start_oauth(request: Request, user: User = Depends(get_current_user)):
    """
    Start OAuth flow for adding a Cloud Code account.
    Creates a local callback server and returns auth URL.
    """
    from app.services.auth.oauth_callback_server import start_oauth_flow
    
    session_id = secrets.token_urlsafe(32)
    
    try:
        # Browser-based flow: use the already published FastAPI port instead of a
        # random loopback server inside Docker, which the host browser cannot reach.
        base_url = str(request.base_url).rstrip("/")
        if "localhost" in base_url:
            base_url = base_url.replace("localhost", "127.0.0.1")
        redirect_uri = f"{base_url}/api/v1/cloudcode/oauth/browser-callback?session_id={session_id}"
        auth_url = GoogleOAuth.get_auth_url(redirect_uri, session_id)
        
        # Store session info
        _oauth_sessions[session_id] = {
            "redirect_uri": redirect_uri,
            "user_id": str(user.id),
            "completed": False,
            "success": None,
            "error": None,
            "account": None,
        }
        
        return OAuthStartResponse(
            authUrl=auth_url,
            sessionId=session_id,
            redirectUri=redirect_uri
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start OAuth: {e}")


@router.get("/oauth/browser-callback", response_class=HTMLResponse)
async def browser_oauth_callback(
    session_id: str = Query(...),
    code: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
    error_description: Optional[str] = Query(None),
):
    """Receive Google OAuth callback on the published backend port."""
    session = _oauth_sessions.get(session_id)
    if not session:
        return _oauth_result_html(False, "OAuth session not found or expired.")

    if error:
        message = error_description or error
        session["completed"] = True
        session["success"] = False
        session["error"] = message
        return _oauth_result_html(False, message)

    if not code:
        message = "Authorization code was not returned by Google."
        session["completed"] = True
        session["success"] = False
        session["error"] = message
        return _oauth_result_html(False, message)

    try:
        manager = get_cloudcode_manager()
        account = await manager.add_account_from_oauth(
            code=code,
            redirect_uri=session["redirect_uri"],
        )
        if not getattr(account, "owner_id", None):
            account.owner_id = session["user_id"]
        await manager._save_account(account)

        session["completed"] = True
        session["success"] = True
        session["account"] = {
            "id": account.id,
            "email": account.email,
            "name": getattr(account, "name", None),
        }
        return _oauth_result_html(True, "Authorization successful. You can close this window.")
    except Exception as exc:
        message = str(exc)
        session["completed"] = True
        session["success"] = False
        session["error"] = message
        return _oauth_result_html(False, message)


def _oauth_result_html(success: bool, message: str) -> str:
    """Small result page for the OAuth popup."""
    import html

    safe_message = html.escape(message)
    title = "Authorization Successful" if success else "Authorization Failed"
    color = "#16a34a" if success else "#dc2626"
    icon = "OK" if success else "ERR"
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
  <style>
    body {{
      margin: 0;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: #0b1220;
      color: #e5edf8;
    }}
    .card {{
      width: min(420px, calc(100vw - 32px));
      border: 1px solid #22304a;
      border-radius: 14px;
      padding: 28px;
      background: #111827;
      box-shadow: 0 18px 50px rgba(0,0,0,.35);
      text-align: center;
    }}
    .icon {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 46px;
      height: 46px;
      border-radius: 999px;
      color: white;
      background: {color};
      font-size: 13px;
      font-weight: 800;
      margin-bottom: 14px;
    }}
    h1 {{ margin: 0 0 8px; font-size: 18px; }}
    p {{ margin: 0; color: #9fb0c8; font-size: 13px; line-height: 1.5; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">{icon}</div>
    <h1>{title}</h1>
    <p>{safe_message}</p>
  </div>
  <script>
    setTimeout(function() {{ try {{ window.close(); }} catch (e) {{}} }}, 1600);
  </script>
</body>
</html>"""


async def _process_oauth_callback(session_id: str):
    """Background task to process OAuth callback."""
    import logging
    logger = logging.getLogger(__name__)
    
    from app.services.auth.oauth_callback_server import wait_for_oauth_code
    
    session = _oauth_sessions.get(session_id)
    if not session:
        logger.error(f"OAuth session {session_id} not found")
        return
    
    try:
        logger.info(f"[{session_id[:8]}] Waiting for OAuth code...")
        # Wait for authorization code (max 5 minutes)
        code = await wait_for_oauth_code(session_id, timeout=300.0)
        logger.info(f"[{session_id[:8]}] Received OAuth code: {code[:20]}...")
        
        # Exchange code for tokens and add account
        manager = get_cloudcode_manager()
        logger.info(f"[{session_id[:8]}] Exchanging code for tokens...")
        account = await manager.add_account_from_oauth(
            code=code,
            redirect_uri=session["redirect_uri"],
        )
        logger.info(f"[{session_id[:8]}] Account added: {account.email}")
        
        # Set owner
        account.owner_id = session["user_id"]
        await manager._save_account(account)
        
        # Mark session as completed
        session["completed"] = True
        session["success"] = True
        session["account"] = {
            "id": account.id,
            "email": account.email,
            "name": getattr(account, 'name', None),
        }
        logger.info(f"[{session_id[:8]}] OAuth session completed successfully")
        
    except asyncio.TimeoutError:
        logger.error(f"[{session_id[:8]}] OAuth timeout")
        session["completed"] = True
        session["success"] = False
        session["error"] = "OAuth timeout - please try again"
        
    except Exception as e:
        logger.error(f"[{session_id[:8]}] OAuth error: {e}")
        import traceback
        traceback.print_exc()
        session["completed"] = True
        session["success"] = False
        session["error"] = str(e)
    
    # Clean up session after 5 minutes
    await asyncio.sleep(300)
    _oauth_sessions.pop(session_id, None)


@router.get("/oauth/status/{session_id}", response_model=OAuthStatusResponse)
async def check_oauth_status(
    session_id: str,
    user: User = Depends(get_current_user),
):
    """Check OAuth session status."""
    session = _oauth_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    if session.get("user_id") != str(user.id):
        raise HTTPException(status_code=403, detail="OAuth session does not belong to this user")
    
    return OAuthStatusResponse(
        completed=session["completed"],
        success=session.get("success"),
        error=session.get("error"),
        account=session.get("account"),
    )


@router.post("/oauth/cancel")
async def cancel_oauth(session_id: str = None):
    """Cancel the current OAuth flow."""
    from app.services.auth.oauth_callback_server import cancel_oauth_flow
    
    await cancel_oauth_flow(session_id)
    return {"message": "OAuth flow cancelled"}


# =============================================================================
# ENDPOINTS
# =============================================================================

@router.get("/oauth/url", response_model=OAuthUrlResponse)
async def get_oauth_url(
    redirect_uri: str = Query(..., description="OAuth redirect URI"),
):
    """
    Get Google OAuth authorization URL.
    
    Use this URL to redirect users to Google for authentication.
    After authentication, Google will redirect back to your redirect_uri
    with an authorization code.
    """
    import secrets
    state = secrets.token_urlsafe(16)
    auth_url = GoogleOAuth.get_auth_url(redirect_uri, state)
    
    return OAuthUrlResponse(auth_url=auth_url, state=state)


@router.post("/oauth/callback", response_model=AccountResponse)
async def oauth_callback(request: OAuthCallbackRequest):
    """
    Handle OAuth callback and add account.
    
    Exchange the authorization code for tokens and add the account
    to the Cloud Code provider manager.
    """
    try:
        manager = get_cloudcode_manager()
        account = await manager.add_account_from_oauth(
            code=request.code,
            redirect_uri=request.redirect_uri,
        )
        
        return AccountResponse(
            id=account.id,
            email=account.email,
            is_available=account.is_available,
            total_requests=account.total_requests,
            total_failures=account.total_failures,
            last_used=account.last_used.isoformat() if account.last_used else None,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OAuth callback failed: {e}")


@router.post("/accounts/refresh-token", response_model=AccountResponse)
async def add_account_from_refresh_token(request: AddRefreshTokenRequest):
    """
    Add account using refresh token directly.
    
    This is useful if you already have a refresh token from another source
    (e.g., exported from Antigravity app).
    """
    try:
        manager = get_cloudcode_manager()
        account = await manager.add_account_from_refresh_token(
            email=request.email,
            refresh_token=request.refresh_token,
        )
        
        return AccountResponse(
            id=account.id,
            email=account.email,
            is_available=account.is_available,
            total_requests=account.total_requests,
            total_failures=account.total_failures,
            last_used=account.last_used.isoformat() if account.last_used else None,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add account: {e}")


@router.get("/accounts")
async def list_accounts(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List Cloud Code accounts. Admin sees all, users see only their own."""
    manager = get_cloudcode_manager()
    accounts = manager.list_accounts()
    
    is_admin = user.role_global == "ADMIN"
    user_id = str(user.id)
    visible_accounts, owner_ids, emails = await _visible_cloudcode_accounts(accounts, user, db)
    
    result = []
    for a in visible_accounts:
        # Check if account belongs to current user
        is_own = (
            getattr(a, 'owner_id', None) == user_id
            or str(a.email or "").lower() == str(user.email or "").lower()
        )
        
        # Get quotas (summary for card display)
        quotas = {
            "claude": 0,
            "gemini": 0,
            "geminiImage": 0,
        }
        
        # Get full models list (for details dialog)
        models_list = []
        
        if hasattr(a, 'quotas') and a.quotas:
            for model_name, model_quota in a.quotas.items():
                name = model_name.lower()
                pct = model_quota.percentage if hasattr(model_quota, 'percentage') else 0
                reset_time = model_quota.reset_time if hasattr(model_quota, 'reset_time') else None
                
                # Add to full models list
                models_list.append({
                    "name": model_name,
                    "percentage": pct,
                    "resetTime": reset_time.isoformat() if reset_time else None,
                })
                
                # Update summary quotas
                if 'claude' in name:
                    quotas['claude'] = max(quotas['claude'], pct)
                elif 'image' in name:
                    quotas['geminiImage'] = max(quotas['geminiImage'], pct)
                elif 'gemini' in name:
                    quotas['gemini'] = max(quotas['gemini'], pct)
        
        # Sort models by name
        models_list.sort(key=lambda x: x['name'])
        
        result.append(AccountResponse(
            id=a.id,
            email=a.email,
            name=getattr(a, 'name', None),
            is_available=a.is_available,
            total_requests=a.total_requests,
            total_failures=a.total_failures,
            last_used=a.last_used.isoformat() if a.last_used else None,
            isOwn=is_own,
            isDefault=getattr(a, 'is_default', False),
            quotas=quotas,
            models=models_list,
        ))
    
    return result


@router.post("/accounts", response_model=AccountResponse)
async def add_account(
    request: AddRefreshTokenRequest,
    user: User = Depends(get_current_user)
):
    """Add account using refresh token."""
    try:
        manager = get_cloudcode_manager()
        account = await manager.add_account_from_refresh_token(
            email=request.email,
            refresh_token=request.refresh_token,
        )
        
        # Keep the first owner to preserve account-link graphs; set owner for unclaimed accounts.
        if not getattr(account, "owner_id", None):
            account.owner_id = str(user.id)
        await manager._save_account(account)
        
        # Get quotas from account
        quotas = {"claude": 0, "gemini": 0, "geminiImage": 0}
        if account.quotas:
            for model_name, model_quota in account.quotas.items():
                name_lower = model_name.lower()
                pct = model_quota.percentage
                if 'claude' in name_lower:
                    quotas['claude'] = max(quotas['claude'], pct)
                elif 'image' in name_lower:
                    quotas['geminiImage'] = max(quotas['geminiImage'], pct)
                elif 'gemini' in name_lower:
                    quotas['gemini'] = max(quotas['gemini'], pct)
        
        return AccountResponse(
            id=account.id,
            email=account.email,
            name=getattr(account, 'name', None),
            is_available=account.is_available,
            total_requests=account.total_requests,
            total_failures=account.total_failures,
            last_used=account.last_used.isoformat() if account.last_used else None,
            isOwn=True,
            isDefault=False,
            quotas=quotas,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add account: {e}")


@router.delete("/accounts/{account_id}")
async def remove_account(
    account_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a Cloud Code account."""
    manager = get_cloudcode_manager()
    
    # Check ownership (admin can delete any)
    accounts = manager.list_accounts()
    account = next((a for a in accounts if a.id == account_id), None)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if user.role_global != "ADMIN":
        _, owner_ids, emails = await _visible_cloudcode_accounts(accounts, user, db)
        if not _account_in_linked_group(account, owner_ids, emails):
            raise HTTPException(status_code=403, detail="Cannot delete account outside your linked Google accounts")
    
    if not manager.remove_account(account_id):
        raise HTTPException(status_code=404, detail="Account not found")
    
    return {"message": "Account removed successfully"}


@router.post("/accounts/{account_id}/default")
async def set_default_account(
    account_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Set an account as default for the current user."""
    manager = get_cloudcode_manager()
    accounts = manager.list_accounts()
    
    account = next((a for a in accounts if a.id == account_id), None)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    visible_accounts, owner_ids, emails = await _visible_cloudcode_accounts(accounts, user, db)
    if user.role_global != "ADMIN" and not _account_in_linked_group(account, owner_ids, emails):
        raise HTTPException(status_code=403, detail="Cannot set account outside your linked Google accounts as default")
    
    # Accounts are file-backed, so persist the default flag to disk.
    for a in visible_accounts:
        a.is_default = (a.id == account_id)
        await manager._save_account(a)
    
    return {"message": "Default account updated"}


@router.post("/accounts/{account_id}/refresh")
async def refresh_account(
    account_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Refresh quota for an account."""
    manager = get_cloudcode_manager()
    accounts = manager.list_accounts()
    account = next((a for a in accounts if a.id == account_id), None)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if user.role_global != "ADMIN":
        _, owner_ids, emails = await _visible_cloudcode_accounts(accounts, user, db)
        if not _account_in_linked_group(account, owner_ids, emails):
            raise HTTPException(status_code=403, detail="Cannot refresh account outside your linked Google accounts")
    
    try:
        refreshed = await manager.refresh_account_quota(account_id)
        if not refreshed:
            raise HTTPException(status_code=502, detail="Cloud Code did not return fresh quota data")
        return {"message": "Account quota refreshed"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh: {e}")


@router.get("/accounts/{account_id}/details")
async def get_account_details(
    account_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed statistics for a specific account."""
    manager = get_cloudcode_manager()
    accounts = manager.list_accounts()
    
    account = next((a for a in accounts if a.id == account_id), None)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    # Check ownership (admin can view any)
    is_admin = user.role_global == "ADMIN"
    _, owner_ids, emails = await _visible_cloudcode_accounts(accounts, user, db)
    is_own = (
        getattr(account, 'owner_id', None) == str(user.id)
        or str(account.email or "").lower() == str(user.email or "").lower()
    )
    if not is_admin and not _account_in_linked_group(account, owner_ids, emails):
        raise HTTPException(status_code=403, detail="Cannot view account outside your linked Google accounts")
    
    # Calculate success rate
    total = account.total_requests or 0
    failures = account.total_failures or 0
    success_rate = ((total - failures) / total * 100) if total > 0 else 100.0
    
    # Get quotas (summary)
    quotas = {"claude": 0, "gemini": 0, "geminiImage": 0}
    
    # Get full models list
    models_list = []
    
    if hasattr(account, 'quotas') and account.quotas:
        for model_name, model_quota in account.quotas.items():
            name_lower = model_name.lower()
            pct = model_quota.percentage if hasattr(model_quota, 'percentage') else 0
            reset_time = model_quota.reset_time if hasattr(model_quota, 'reset_time') else None
            
            # Add to full models list
            models_list.append({
                "name": model_name,
                "percentage": pct,
                "resetTime": reset_time.isoformat() if reset_time else None,
            })
            
            # Update summary quotas
            if 'claude' in name_lower:
                quotas['claude'] = max(quotas['claude'], pct)
            elif 'image' in name_lower:
                quotas['geminiImage'] = max(quotas['geminiImage'], pct)
            elif 'gemini' in name_lower:
                quotas['gemini'] = max(quotas['gemini'], pct)
    
    # Sort models by name
    models_list.sort(key=lambda x: x['name'])
    
    # Get additional stats if available
    avg_latency = getattr(account, 'avg_latency_ms', None)
    last_error = getattr(account, 'last_error', None)
    created_at = getattr(account, 'created_at', None)
    daily_requests = getattr(account, 'daily_requests', 0)
    weekly_requests = getattr(account, 'weekly_requests', 0)
    
    return {
        "id": account.id,
        "email": account.email,
        "name": getattr(account, 'name', None),
        "quotas": quotas,
        "models": models_list,
        "totalRequests": total,
        "totalFailures": failures,
        "successRate": round(success_rate, 1),
        "avgLatencyMs": avg_latency,
        "lastError": last_error,
        "lastUsed": account.last_used.isoformat() if account.last_used else None,
        "createdAt": created_at.isoformat() if created_at else None,
        "dailyRequests": daily_requests,
        "weeklyRequests": weekly_requests,
        "isDefault": getattr(account, 'is_default', False),
        "isOwn": is_own,
    }


@router.post("/accounts/refresh-all")
async def refresh_all_accounts(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Refresh quota for all accounts."""
    manager = get_cloudcode_manager()
    
    try:
        accounts = manager.list_accounts()
        if user.role_global == "ADMIN":
            target_accounts = accounts
        else:
            target_accounts, _, _ = await _visible_cloudcode_accounts(accounts, user, db)

        results = {}
        for account in target_accounts:
            try:
                results[account.id] = bool(await manager.refresh_account_quota(account.id))
            except Exception:
                results[account.id] = False
            await asyncio.sleep(0.5)
        success_count = sum(1 for v in results.values() if v)
        failed_count = len(results) - success_count
        
        return {
            "message": f"Refreshed {success_count} account(s)",
            "total": len(results),
            "success": success_count,
            "failed": failed_count,
            "results": results,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh all: {e}")


@router.get("/statistics")
async def get_statistics():
    """Get Cloud Code provider statistics with detailed account and model info."""
    manager = get_cloudcode_manager()
    stats = manager.get_statistics()
    available_models = manager.get_available_models()
    accounts = manager.list_accounts()
    
    # Calculate average quotas
    claude_quotas = []
    gemini_quotas = []
    gemini_image_quotas = []
    low_quota_count = 0
    
    for account in accounts:
        if hasattr(account, 'quotas') and account.quotas:
            claude_pct = 0
            gemini_pct = 0
            gemini_image_pct = 0
            
            for model_name, model_quota in account.quotas.items():
                name_lower = model_name.lower()
                pct = model_quota.percentage if hasattr(model_quota, 'percentage') else 0
                
                if 'claude' in name_lower:
                    claude_pct = max(claude_pct, pct)
                elif 'image' in name_lower:
                    gemini_image_pct = max(gemini_image_pct, pct)
                elif 'gemini' in name_lower:
                    gemini_pct = max(gemini_pct, pct)
            
            if claude_pct > 0:
                claude_quotas.append(claude_pct)
            if gemini_pct > 0:
                gemini_quotas.append(gemini_pct)
            if gemini_image_pct > 0:
                gemini_image_quotas.append(gemini_image_pct)
            
            # Count low quota accounts (< 20% on any main model)
            if claude_pct < 20 or gemini_pct < 20:
                low_quota_count += 1
    
    avg_claude = sum(claude_quotas) / len(claude_quotas) if claude_quotas else 0
    avg_gemini = sum(gemini_quotas) / len(gemini_quotas) if gemini_quotas else 0
    avg_gemini_image = sum(gemini_image_quotas) / len(gemini_image_quotas) if gemini_image_quotas else 0
    
    return {
        "total_accounts": stats["total_accounts"],
        "available_accounts": stats["available_accounts"],
        "total_requests": stats["total_requests"],
        "total_failures": stats["total_failures"],
        "avg_claude_quota": round(avg_claude, 1),
        "avg_gemini_quota": round(avg_gemini, 1),
        "avg_gemini_image_quota": round(avg_gemini_image, 1),
        "low_quota_accounts": low_quota_count,
        "accounts": stats.get("accounts", []),
        "available_models": available_models,
    }


@router.post("/generate", response_model=GenerateResponse)
async def generate_content(request: GenerateRequest):
    """
    Generate content using Cloud Code API.
    
    This endpoint allows direct access to Claude/Gemini models
    via Google Cloud Code API for FREE.
    
    Current canonical models include Claude 4.6, Gemini 3.1 Pro and
    Gemini 3.5 Flash tiers. Canonical IDs are resolved to live quota IDs.
    """
    manager = get_cloudcode_manager()
    
    if not manager.list_accounts():
        raise HTTPException(
            status_code=400,
            detail="No Cloud Code accounts configured. Please add an account first."
        )
    
    response = await manager.generate(
        messages=[{"role": "user", "content": request.prompt}],
        model=request.model,
        system_prompt=request.system_prompt,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
    )
    
    return GenerateResponse(
        success=response.success,
        content=response.content,
        model=response.model,
        account_email=response.account_email,
        latency_ms=response.latency_ms,
        error=response.error,
    )


@router.get("/models")
async def list_available_models():
    """List available models via Cloud Code API."""
    manager = get_cloudcode_manager()
    available_models = manager.get_available_models()
    
    # Raw upstream model info used by account/quota diagnostics.
    model_info = {
        "claude-sonnet-4-6": {
            "name": "Claude 4.6 Sonnet",
            "description": "Current Claude Sonnet route",
            "type": "claude",
        },
        "claude-opus-4-6-thinking": {
            "name": "Claude 4.6 Opus (Thinking)",
            "description": "Current extended-reasoning Claude route",
            "type": "claude",
        },
        "gemini-3-flash-agent": {
            "name": "Gemini 3.5 Flash High",
            "description": "Upstream route for the high Flash tier",
            "type": "gemini",
        },
        "gemini-3.5-flash-low": {
            "name": "Gemini 3.5 Flash Medium",
            "description": "Upstream route for the medium Flash tier",
            "type": "gemini",
        },
        "gemini-3.5-flash-extra-low": {
            "name": "Gemini 3.5 Flash Low",
            "description": "Upstream route for the low Flash tier",
            "type": "gemini",
        },
        "gemini-pro-agent": {
            "name": "Gemini 3.1 Pro High",
            "description": "Upstream route for the high Pro tier",
            "type": "gemini",
        },
        "gemini-3.1-pro-low": {
            "name": "Gemini 3.1 Pro Low",
            "description": "Upstream route for the low Pro tier",
            "type": "gemini",
        },
        "gemini-3.1-flash-lite": {
            "name": "Gemini 3.1 Flash Lite",
            "description": "Current lightweight Gemini route",
            "type": "gemini",
        },
        "gemini-3.1-flash-image": {
            "name": "Gemini 3.1 Flash Image",
            "description": "Current image generation route",
            "type": "image",
        },
    }
    
    # Merge with availability info
    models = []
    for model in available_models:
        model_id = model["name"]
        info = model_info.get(model_id, {
            "name": model_id,
            "description": f"Model {model_id}",
            "type": "unknown",
        })
        models.append({
            "id": model_id,
            "name": info["name"],
            "description": info["description"],
            "type": info["type"],
            "priority": model["priority"],
            "accounts_with_quota": model["accounts_with_quota"],
            "max_quota": model["max_quota"],
            "available": model["accounts_with_quota"] > 0,
        })
    
    return {"models": models}


@router.post("/reload")
async def reload_accounts():
    """
    Reload accounts from disk.
    
    This will reload accounts from:
    - Local storage directory
    - .kiro directory (Antigravity format)
    """
    from pathlib import Path
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import init_cloudcode_manager
    
    manager = await init_cloudcode_manager()
    accounts = manager.list_accounts()
    
    return {
        "message": f"Reloaded {len(accounts)} accounts",
        "accounts": [
            {
                "email": a.email,
                "name": a.name,
                "best_model": a.get_best_available_model(),
            }
            for a in accounts
        ],
    }
