"""Admin APIs for managing users and global roles."""
import asyncio
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin
from app.api.v1.execution_diagnostics import router as execution_diagnostics_router
from app.core.security import hash_password
from app.db.models import Conversation, RefreshToken, User, WorkspaceUser
from app.schemas.admin import (
    AdminCreateUserRequest,
    AdminCreateWorkspaceRequest,
    AdminResetPasswordRequest,
    AdminUpdateRoleRequest,
    AdminUpdateUserRequest,
    AdminUpdateWorkspaceMembershipRequest,
    AdminUpdateWorkspaceRequest,
    AdminUserListResponse,
    AdminUserResponse,
    AdminWorkspaceListResponse,
    AdminWorkspaceResponse,
    AdminTransferWorkspaceOwnerRequest,
)
from app.schemas.common import SuccessResponse
from app.services.auth.admin_avatar_service import AdminAvatarService, AvatarValidationError
from app.services.auth.admin_workspace_service import (
    AdminWorkspaceConflictError,
    AdminWorkspaceNotFoundError,
    AdminWorkspaceService,
)
from app.storage.object_store import ObjectStoreError


router = APIRouter(prefix="/admin", tags=["Admin"])
router.include_router(execution_diagnostics_router)


@router.get("/ai-execution/metrics", response_class=Response)
async def get_ai_execution_metrics(_admin: User = Depends(require_admin)):
    """Scrape this process; no tenant content, per-run data or billing estimates."""
    from app.services.conversation.turn_observability import execution_metrics
    return Response(execution_metrics.prometheus(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
        headers={"Cache-Control": "no-store", "X-AI-Metrics-Scope": "process",
                 "X-AI-Metrics-Instance": execution_metrics.instance_id})


async def _count_admins(db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count(User.id)).where(User.role_global == "ADMIN", User.is_active.is_(True))
    )
    return int(result.scalar() or 0)


async def _lock_admin_changes(db: AsyncSession, actor_id: UUID) -> None:
    # Serialize global role/activation changes, then recheck the waiting actor.
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext('thedocai:active-admin-invariant'))"))
    actor = await db.scalar(select(User).where(User.id == actor_id).execution_options(populate_existing=True))
    if actor is None or actor.role_global != "ADMIN" or not actor.is_active:
        raise HTTPException(status_code=403, detail="Active admin privileges required")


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
        avatar_url=user.avatar_url,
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
    stats = (
        await db.execute(
            select(
                func.count(User.id).filter(User.is_active.is_(True)),
                func.count(User.id).filter(User.role_global == "ADMIN"),
                func.count(User.id).filter(User.is_active.is_(False)),
            )
        )
    ).one()
    active_count = int(stats[0] or 0)
    admin_count = int(stats[1] or 0)
    inactive_count = int(stats[2] or 0)
    result = await db.execute(
        query.order_by(User.created_at.desc()).offset(offset).limit(limit)
    )
    users = list(result.scalars().all())

    return AdminUserListResponse(
        users=[await _build_user_response(db, user) for user in users],
        total=total,
        limit=limit,
        offset=offset,
        active_count=active_count,
        admin_count=admin_count,
        inactive_count=inactive_count,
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


@router.get("/users/{user_id}/avatar")
async def get_user_avatar(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Serve an avatar publicly so browser image elements do not need a bearer token."""
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user or not user.avatar_url or "/avatar" not in user.avatar_url:
        raise HTTPException(status_code=404, detail="Avatar not found")

    service = AdminAvatarService()
    try:
        image_data = await asyncio.to_thread(service.download, user_id)
    except (ObjectStoreError, OSError):
        raise HTTPException(status_code=404, detail="Avatar not found") from None

    media_type = service.detect_media_type(image_data)
    if not media_type:
        raise HTTPException(status_code=415, detail="Stored avatar format is invalid")
    return Response(
        content=image_data,
        media_type=media_type,
        headers={
            "Cache-Control": "public, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/users/{user_id}/avatar", response_model=AdminUserResponse)
async def upload_user_avatar(
    user_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    image_data = await file.read(AdminAvatarService.MAX_BYTES + 1)
    service = AdminAvatarService()
    try:
        media_type = service.validate(image_data, file.content_type)
        await asyncio.to_thread(service.upload, user_id, image_data, media_type)
    except AvatarValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (ObjectStoreError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Avatar storage is unavailable") from exc
    finally:
        await file.close()

    version = int(datetime.now(timezone.utc).timestamp() * 1000)
    user.avatar_url = f"/api/v1/admin/users/{user_id}/avatar?v={version}"
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(user)
    return await _build_user_response(db, user)


@router.delete("/users/{user_id}/avatar", response_model=AdminUserResponse)
async def delete_user_avatar(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        await asyncio.to_thread(AdminAvatarService().delete, user_id)
    except (ObjectStoreError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Avatar storage is unavailable") from exc

    user.avatar_url = None
    user.updated_at = datetime.now(timezone.utc)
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
    await _lock_admin_changes(db, admin.id)
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if data.full_name is not None:
        user.full_name = data.full_name
    if data.is_active is not None:
        if user.id == admin.id and data.is_active is False:
            raise HTTPException(status_code=400, detail="You cannot disable your own account")
        if user.role_global == "ADMIN" and user.is_active and data.is_active is False and await _count_admins(db) <= 1:
            raise HTTPException(status_code=400, detail="Cannot disable the last active admin")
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
    await _lock_admin_changes(db, admin.id)
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.role_global == "ADMIN" and user.is_active and data.role != "ADMIN":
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


def _raise_admin_workspace_error(exc: Exception) -> None:
    if isinstance(exc, AdminWorkspaceNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if isinstance(exc, AdminWorkspaceConflictError):
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    raise exc


@router.get("/users/{user_id}/workspaces", response_model=AdminWorkspaceListResponse)
async def list_user_workspaces(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    service = AdminWorkspaceService(db)
    try:
        workspaces = await service.list_for_user(user_id)
        return AdminWorkspaceListResponse(
            user_id=user_id,
            workspaces=workspaces,
            total=len(workspaces),
        )
    except (AdminWorkspaceNotFoundError, AdminWorkspaceConflictError) as exc:
        _raise_admin_workspace_error(exc)


@router.post(
    "/users/{user_id}/workspaces",
    response_model=AdminWorkspaceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_user_workspace(
    user_id: UUID,
    data: AdminCreateWorkspaceRequest,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        return await AdminWorkspaceService(db).create_for_user(user_id, data.name)
    except (AdminWorkspaceNotFoundError, AdminWorkspaceConflictError) as exc:
        _raise_admin_workspace_error(exc)


@router.patch("/workspaces/{workspace_id}", response_model=SuccessResponse)
async def update_workspace(
    workspace_id: UUID,
    data: AdminUpdateWorkspaceRequest,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        await AdminWorkspaceService(db).rename(workspace_id, data.name)
        return SuccessResponse(message="Workspace updated")
    except (AdminWorkspaceNotFoundError, AdminWorkspaceConflictError) as exc:
        _raise_admin_workspace_error(exc)


@router.delete("/workspaces/{workspace_id}", response_model=SuccessResponse)
async def delete_workspace(
    workspace_id: UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        await AdminWorkspaceService(db).delete(workspace_id)
        return SuccessResponse(message="Workspace deleted")
    except (AdminWorkspaceNotFoundError, AdminWorkspaceConflictError) as exc:
        _raise_admin_workspace_error(exc)


@router.patch(
    "/users/{user_id}/workspaces/{workspace_id}/membership",
    response_model=SuccessResponse,
)
async def update_user_workspace_membership(
    user_id: UUID,
    workspace_id: UUID,
    data: AdminUpdateWorkspaceMembershipRequest,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        await AdminWorkspaceService(db).update_membership(workspace_id, user_id, data.role)
        return SuccessResponse(message="Workspace membership updated")
    except (AdminWorkspaceNotFoundError, AdminWorkspaceConflictError) as exc:
        _raise_admin_workspace_error(exc)


@router.delete(
    "/users/{user_id}/workspaces/{workspace_id}/membership",
    response_model=SuccessResponse,
)
async def remove_user_workspace_membership(
    user_id: UUID,
    workspace_id: UUID,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        await AdminWorkspaceService(db).remove_membership(workspace_id, user_id)
        return SuccessResponse(message="Workspace membership removed")
    except (AdminWorkspaceNotFoundError, AdminWorkspaceConflictError) as exc:
        _raise_admin_workspace_error(exc)


@router.post("/workspaces/{workspace_id}/transfer-owner", response_model=SuccessResponse)
async def transfer_workspace_owner(
    workspace_id: UUID,
    data: AdminTransferWorkspaceOwnerRequest,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        await AdminWorkspaceService(db).transfer_owner(workspace_id, data.new_owner_id)
        return SuccessResponse(message="Workspace ownership transferred")
    except (AdminWorkspaceNotFoundError, AdminWorkspaceConflictError) as exc:
        _raise_admin_workspace_error(exc)
