"""Bounded, user-scoped recent activity from persisted product records."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Conversation, Document, Message, Notification, StudyFlashcardDeck,
    StudyQuizSet, User, Workspace, WorkspaceUser,
)
from app.schemas.auth import RecentAccountActivityItem, RecentAccountActivityResponse


class AccountActivityService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_recent(self, user: User, limit: int = 20) -> RecentAccountActivityResponse:
        user_id: UUID = user.id
        items: list[RecentAccountActivityItem] = []

        if user.last_login_at:
            items.append(RecentAccountActivityItem(
                id=f"login:{user_id}", type="last_login",
                occurred_at=user.last_login_at,
            ))

        memberships = await self.session.execute(
            select(WorkspaceUser.workspace_id, Workspace.name, WorkspaceUser.joined_at)
            .join(Workspace, Workspace.id == WorkspaceUser.workspace_id)
            .where(WorkspaceUser.user_id == user_id)
            .order_by(WorkspaceUser.joined_at.desc()).limit(limit)
        )
        for workspace_id, name, joined_at in memberships.all():
            items.append(RecentAccountActivityItem(
                id=f"workspace:{workspace_id}", type="workspace_joined",
                occurred_at=joined_at, title=name,
            ))

        notifications = await self.session.execute(
            select(Notification.id, Notification.title, Notification.message, Notification.created_at)
            .where(Notification.recipient_user_id == user_id)
            .order_by(Notification.created_at.desc()).limit(limit)
        )
        for notification_id, title, message, created_at in notifications.all():
            items.append(RecentAccountActivityItem(
                id=f"notification:{notification_id}", type="notification_received",
                occurred_at=created_at, title=title, detail=message,
            ))

        documents = await self.session.execute(
            select(Document.id, Document.title, Document.created_at)
            .join(WorkspaceUser, WorkspaceUser.workspace_id == Document.workspace_id)
            .where(Document.created_by == user_id, WorkspaceUser.user_id == user_id)
            .order_by(Document.created_at.desc()).limit(limit)
        )
        for document_id, title, created_at in documents.all():
            items.append(RecentAccountActivityItem(
                id=f"document:{document_id}", type="document_added",
                occurred_at=created_at, title=title,
            ))

        quizzes = await self.session.execute(
            select(StudyQuizSet.id, StudyQuizSet.title, StudyQuizSet.created_at)
            .join(WorkspaceUser, WorkspaceUser.workspace_id == StudyQuizSet.workspace_id)
            .where(StudyQuizSet.created_by == user_id, WorkspaceUser.user_id == user_id)
            .order_by(StudyQuizSet.created_at.desc()).limit(limit)
        )
        for quiz_id, title, created_at in quizzes.all():
            items.append(RecentAccountActivityItem(
                id=f"quiz:{quiz_id}", type="quiz_created",
                occurred_at=created_at, title=title,
            ))

        decks = await self.session.execute(
            select(StudyFlashcardDeck.id, StudyFlashcardDeck.title, StudyFlashcardDeck.created_at)
            .join(WorkspaceUser, WorkspaceUser.workspace_id == StudyFlashcardDeck.workspace_id)
            .where(StudyFlashcardDeck.created_by == user_id, WorkspaceUser.user_id == user_id)
            .order_by(StudyFlashcardDeck.created_at.desc()).limit(limit)
        )
        for deck_id, title, created_at in decks.all():
            items.append(RecentAccountActivityItem(
                id=f"flashcards:{deck_id}", type="flashcards_created",
                occurred_at=created_at, title=title,
            ))

        messages = await self.session.execute(
            select(Message.id, Conversation.title, Message.created_at)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .join(WorkspaceUser, WorkspaceUser.workspace_id == Conversation.workspace_id)
            .where(
                Message.created_by == user_id,
                Message.role == "USER",
                Conversation.deleted_at.is_(None),
                WorkspaceUser.user_id == user_id,
            )
            .order_by(Message.created_at.desc()).limit(limit)
        )
        for message_id, title, created_at in messages.all():
            items.append(RecentAccountActivityItem(
                id=f"message:{message_id}", type="message_sent",
                occurred_at=created_at, title=title,
            ))

        items.sort(key=lambda item: (item.occurred_at, item.id), reverse=True)
        return RecentAccountActivityResponse(items=items[:limit], limit=limit)
