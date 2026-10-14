"""
API dependencies
Common dependencies for API endpoints
"""
from typing import Optional
from datetime import datetime, timezone
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import verify_access_token
from app.db.session import get_db
from app.db.models import User, RefreshToken, WorkspaceUser


# Security scheme
security = HTTPBearer(auto_error=False)


async def get_redis():
    """
    Get Redis client for caching and OTP storage.
    Returns None if Redis is not configured.
    """
    client = None
    try:
        import redis.asyncio as redis
        client = redis.from_url(settings.cache_redis_url or settings.redis_url)
        await client.ping()
    except Exception:
        if client is not None:
            await client.aclose()
        yield None
        return
    try:
        yield client
    finally:
        await client.aclose()


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Get current authenticated user from JWT token.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    payload = verify_access_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        user_id = UUID(payload.sub)
        session_id = UUID(payload.sid) if payload.sid else None
    except (TypeError, ValueError):
        session_id = None
    if session_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")

    # Get user from database
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if getattr(user, "is_active", True) is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    
    active_session = await db.scalar(
        select(RefreshToken.id).where(
            RefreshToken.id == session_id,
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > datetime.now(timezone.utc),
        )
    )
    if active_session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or revoked")
    request.state.auth_session_id = session_id

    # Set request-scoped user ID for AI providers key configuration
    from app.services.infrastructure.ai_providers.manager import current_user_id
    current_user_id.set(str(user.id))
    
    return user


async def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require the current authenticated user to be a global admin."""
    if str(current_user.role_global or "").upper() != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


async def ensure_workspace_member(
    db: AsyncSession,
    user_id: UUID,
    workspace_id: UUID,
) -> None:
    """Fail closed unless the user is a current member of the workspace."""
    membership = await db.scalar(
        select(WorkspaceUser.workspace_id).where(
            WorkspaceUser.workspace_id == workspace_id,
            WorkspaceUser.user_id == user_id,
        )
    )
    if membership is None:
        # Do not reveal whether the workspace exists.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")


async def get_current_user_optional(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Get current user if authenticated, None otherwise."""
    if not credentials:
        return None
    try:
        return await get_current_user(request, credentials, db)
    except HTTPException:
        return None


def get_storage_path():
    """Get storage directory path"""
    return settings.STORAGE_DIR


def get_max_file_size():
    """Get maximum file size"""
    return settings.MAX_FILE_SIZE


async def resolve_workspace_id(
    workspace_id_input: str,
    current_user: User,
    db: AsyncSession
) -> UUID:
    """
    Resolve a workspace ID string to a valid UUID.
    If 'default' or empty is passed, it returns the user's oldest joined workspace.
    """
    from uuid import UUID
    if not workspace_id_input or str(workspace_id_input).lower() == "default":
        from sqlalchemy import select
        from app.db.models import Workspace, WorkspaceUser
        result = await db.execute(
            select(Workspace.id)
            .join(WorkspaceUser)
            .where(WorkspaceUser.user_id == current_user.id)
            .order_by(Workspace.created_at.asc())
            .limit(1)
        )
        default_id = result.scalar_one_or_none()
        if not default_id:
             raise HTTPException(status_code=404, detail="User has no workspace")
        return default_id
    
    try:
        if isinstance(workspace_id_input, UUID):
            return workspace_id_input
        return UUID(str(workspace_id_input))
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid workspace ID format")

async def get_workspace_id(
    workspace_id: Optional[str] = None,
) -> str:
    """
    Get workspace ID from query parameter.
    Returns a default workspace ID if not provided.
    """
    if workspace_id:
        return workspace_id
    # Return a default workspace ID for testing/development
    return "default-workspace"
