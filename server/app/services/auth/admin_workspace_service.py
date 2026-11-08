"""Administrative workspace operations scoped to a selected user."""
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Conversation,
    Document,
    DocumentStatus,
    MemoriEntity,
    MemoriEntityFact,
    StudyArtifact,
    User,
    Workspace,
    WorkspaceRole,
    WorkspaceUser,
)
from app.schemas.admin import AdminWorkspaceResponse
from app.services.analytics.workspace_service import WorkspaceService


class AdminWorkspaceError(Exception):
    """Base error for admin workspace operations."""


class AdminWorkspaceNotFoundError(AdminWorkspaceError):
    """Raised when a user, workspace, or membership does not exist."""


class AdminWorkspaceConflictError(AdminWorkspaceError):
    """Raised when an operation would violate workspace ownership rules."""


class AdminWorkspaceService:
    """Manage any user's workspace membership after API-level admin checks."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_for_user(self, user_id: UUID) -> list[AdminWorkspaceResponse]:
        await self._get_user(user_id)

        active_documents = (
            select(func.count(Document.id))
            .where(
                Document.workspace_id == Workspace.id,
                Document.status.not_in([DocumentStatus.DELETED, DocumentStatus.ARCHIVED]),
            )
            .correlate(Workspace)
            .scalar_subquery()
        )
        ready_documents = (
            select(func.count(Document.id))
            .where(
                Document.workspace_id == Workspace.id,
                Document.status.in_([
                    DocumentStatus.READY,
                    DocumentStatus.READY_BASIC,
                    DocumentStatus.READY_ENRICHED,
                ]),
            )
            .correlate(Workspace)
            .scalar_subquery()
        )
        processing_documents = (
            select(func.count(Document.id))
            .where(
                Document.workspace_id == Workspace.id,
                Document.status.in_([
                    DocumentStatus.NEW,
                    DocumentStatus.UPLOADING,
                    DocumentStatus.INDEXING,
                ]),
            )
            .correlate(Workspace)
            .scalar_subquery()
        )
        conversation_count = (
            select(func.count(Conversation.id))
            .where(
                Conversation.workspace_id == Workspace.id,
                Conversation.deleted_at.is_(None),
            )
            .correlate(Workspace)
            .scalar_subquery()
        )
        memory_count = (
            select(func.count(MemoriEntityFact.id))
            .join(MemoriEntity, MemoriEntity.id == MemoriEntityFact.entity_id)
            .where(MemoriEntity.workspace_id == Workspace.id)
            .correlate(Workspace)
            .scalar_subquery()
        )
        artifact_count = (
            select(func.count(StudyArtifact.id))
            .where(StudyArtifact.workspace_id == Workspace.id)
            .correlate(Workspace)
            .scalar_subquery()
        )
        member_count = (
            select(func.count(WorkspaceUser.user_id))
            .where(WorkspaceUser.workspace_id == Workspace.id)
            .correlate(Workspace)
            .scalar_subquery()
        )

        statement = (
            select(
                Workspace,
                WorkspaceUser.role.label("member_role"),
                User.email.label("owner_email"),
                active_documents.label("document_count"),
                ready_documents.label("ready_document_count"),
                processing_documents.label("processing_document_count"),
                conversation_count.label("conversation_count"),
                memory_count.label("memory_count"),
                artifact_count.label("artifact_count"),
                member_count.label("member_count"),
            )
            .join(
                WorkspaceUser,
                WorkspaceUser.workspace_id == Workspace.id,
            )
            .join(User, User.id == Workspace.owner_id)
            .where(WorkspaceUser.user_id == user_id)
            .order_by(Workspace.created_at.desc())
        )
        rows = (await self.session.execute(statement)).all()
        return [
            AdminWorkspaceResponse(
                id=row.Workspace.id,
                name=row.Workspace.name,
                owner_id=row.Workspace.owner_id,
                owner_email=row.owner_email,
                member_role=row.member_role,
                member_count=int(row.member_count or 0),
                document_count=int(row.document_count or 0),
                ready_document_count=int(row.ready_document_count or 0),
                processing_document_count=int(row.processing_document_count or 0),
                conversation_count=int(row.conversation_count or 0),
                memory_count=int(row.memory_count or 0),
                artifact_count=int(row.artifact_count or 0),
                created_at=row.Workspace.created_at,
            )
            for row in rows
        ]

    async def create_for_user(self, user_id: UUID, name: str) -> AdminWorkspaceResponse:
        await self._get_user(user_id, require_active=True)
        workspace = await WorkspaceService(self.session).create(user_id=user_id, name=name.strip())
        summaries = await self.list_for_user(user_id)
        return next(summary for summary in summaries if summary.id == workspace.id)

    async def rename(self, workspace_id: UUID, name: str) -> None:
        workspace = await self._get_workspace(workspace_id)
        workspace.name = name.strip()
        await self.session.flush()

    async def delete(self, workspace_id: UUID) -> None:
        await self._get_workspace(workspace_id)
        await self.session.execute(delete(Workspace).where(Workspace.id == workspace_id))
        await self.session.flush()

    async def update_membership(
        self,
        workspace_id: UUID,
        user_id: UUID,
        role: str,
    ) -> None:
        await self._get_workspace(workspace_id)
        membership = await self._get_membership(workspace_id, user_id)
        if membership.role == WorkspaceRole.OWNER:
            raise AdminWorkspaceConflictError("Transfer ownership before changing the owner role")
        membership.role = role
        await self.session.flush()

    async def remove_membership(self, workspace_id: UUID, user_id: UUID) -> None:
        await self._get_workspace(workspace_id)
        membership = await self._get_membership(workspace_id, user_id)
        if membership.role == WorkspaceRole.OWNER:
            raise AdminWorkspaceConflictError("The workspace owner cannot be removed")
        await self.session.delete(membership)
        await self.session.flush()

    async def transfer_owner(self, workspace_id: UUID, new_owner_id: UUID) -> None:
        workspace = await self._get_workspace(workspace_id)
        await self._get_user(new_owner_id, require_active=True)
        if workspace.owner_id == new_owner_id:
            return

        old_owner_membership = await self._get_membership(workspace_id, workspace.owner_id)
        new_owner_membership = await self.session.scalar(
            select(WorkspaceUser).where(
                WorkspaceUser.workspace_id == workspace_id,
                WorkspaceUser.user_id == new_owner_id,
            )
        )
        if new_owner_membership is None:
            new_owner_membership = WorkspaceUser(
                workspace_id=workspace_id,
                user_id=new_owner_id,
                role=WorkspaceRole.OWNER,
            )
            self.session.add(new_owner_membership)
        else:
            new_owner_membership.role = WorkspaceRole.OWNER

        old_owner_membership.role = WorkspaceRole.EDITOR
        workspace.owner_id = new_owner_id
        await self.session.flush()

    async def _get_user(self, user_id: UUID, require_active: bool = False) -> User:
        user = await self.session.scalar(select(User).where(User.id == user_id))
        if user is None:
            raise AdminWorkspaceNotFoundError("User not found")
        if require_active and not user.is_active:
            raise AdminWorkspaceConflictError("Workspace owner must be an active user")
        return user

    async def _get_workspace(self, workspace_id: UUID) -> Workspace:
        workspace = await self.session.scalar(
            select(Workspace).where(Workspace.id == workspace_id)
            .with_for_update().execution_options(populate_existing=True)
        )
        if workspace is None:
            raise AdminWorkspaceNotFoundError("Workspace not found")
        return workspace

    async def _get_membership(self, workspace_id: UUID, user_id: UUID) -> WorkspaceUser:
        membership = await self.session.scalar(
            select(WorkspaceUser).where(
                WorkspaceUser.workspace_id == workspace_id,
                WorkspaceUser.user_id == user_id,
            ).execution_options(populate_existing=True)
        )
        if membership is None:
            raise AdminWorkspaceNotFoundError("Workspace membership not found")
        return membership
