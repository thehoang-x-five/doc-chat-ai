"""Admin APIs for managing users and global roles."""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin
from app.core.security import hash_password
from app.db.models import Conversation, RefreshToken, User, WorkspaceUser
from app.schemas.admin import (
    AdminCreateUserRequest,
    AdminResetPasswordRequest,
    AdminUpdateRoleRequest,
    AdminUpdateUserRequest,
    AdminUserListResponse,
    AdminUserResponse,
)
from app.schemas.common import SuccessResponse


router = APIRouter(prefix="/admin", tags=["Admin"])


async def _count_admins(db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count(User.id)).where(User.role_global == "ADMIN")
    )
    return int(result.scalar() or 0)


async def _build_user_response(db: AsyncSession, user: User) -> AdminUserResponse:
    workspace_count = await db.scalar(
        select(func.count(WorkspaceUser.workspace_id)).where(WorkspaceUser.user_id == user.id)
    )
    conversation_count = await db.scalar(
        select(func.count(Conversation.id)).where(Conversation.created_by == user.id)
    )
    return AdminUserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role_global=user.role_global,
        is_active=getattr(user, "is_active", True),
        email_verified_at=getattr(user, "email_verified_at", None),
        created_by=getattr(user, "created_by", None),
        created_at=user.created_at,
        updated_at=user.updated_at,
        last_login_at=user.last_login_at,
        workspace_count=int(workspace_count or 0),
        conversation_count=int(conversation_count or 0),
    )


@router.get("/users", response_model=AdminUserListResponse)
async def list_users(
    q: Optional[str] = Query(None, max_length=255),
    role: Optional[str] = Query(None, pattern="^(ADMIN|USER|admin|user)$"),
    include_inactive: bool = Query(True),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    query = select(User)
    count_query = select(func.count(User.id))

    filters = []
    if q:
        pattern = f"%{q.strip()}%"
        filters.append((User.email.ilike(pattern)) | (User.full_name.ilike(pattern)))
    if role:
        filters.append(User.role_global == role.upper())
    if not include_inactive:
        filters.append(User.is_active.is_(True))

    for condition in filters:
        query = query.where(condition)
        count_query = count_query.where(condition)

    total = int((await db.execute(count_query)).scalar() or 0)
    result = await db.execute(
        query.order_by(User.created_at.desc()).offset(offset).limit(limit)
    )
    users = list(result.scalars().all())

    return AdminUserListResponse(
        users=[await _build_user_response(db, user) for user in users],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/users", response_model=AdminUserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: AdminCreateUserRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    existing = await db.scalar(select(User).where(User.email == data.email))
    if existing:
        raise HTTPException(status_code=409, detail="User email already exists")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role_global=data.role,
        is_active=data.is_active,
        created_by=admin.id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return await _build_user_response(db, user)


@router.patch("/users/{user_id}", response_model=AdminUserResponse)
async def update_user(
    user_id: UUID,
    data: AdminUpdateUserRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if data.full_name is not None:
        user.full_name = data.full_name
    if data.is_active is not None:
        if user.id == admin.id and data.is_active is False:
            raise HTTPException(status_code=400, detail="You cannot disable your own account")
        user.is_active = data.is_active
    user.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(user)
    return await _build_user_response(db, user)


@router.patch("/users/{user_id}/role", response_model=AdminUserResponse)
async def update_user_role(
    user_id: UUID,
    data: AdminUpdateRoleRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == admin.id and user.role_global == "ADMIN" and data.role != "ADMIN":
        if await _count_admins(db) <= 1:
            raise HTTPException(status_code=400, detail="Cannot demote the last admin")

    user.role_global = data.role
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(user)
    return await _build_user_response(db, user)


@router.post("/users/{user_id}/reset-password", response_model=SuccessResponse)
async def reset_user_password(
    user_id: UUID,
    data: AdminResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.password_hash = hash_password(data.new_password)
    user.updated_at = datetime.now(timezone.utc)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await db.commit()
    return SuccessResponse(message="Password reset and sessions revoked")


@router.post("/users/{user_id}/revoke-sessions", response_model=SuccessResponse)
async def revoke_user_sessions(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    exists = await db.scalar(select(User.id).where(User.id == user_id))
    if not exists:
        raise HTTPException(status_code=404, detail="User not found")

    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await db.commit()
    return SuccessResponse(message="User sessions revoked")
