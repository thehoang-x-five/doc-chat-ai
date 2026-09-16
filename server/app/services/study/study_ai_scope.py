"""Backward-compatible Study wrapper for the shared user provider scope."""

from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope


@asynccontextmanager
async def study_user_ai_scope(db: AsyncSession, user: User):
    """Route AI calls through the user's keys and visible CloudCode accounts."""
    async with user_ai_provider_scope(db, user):
        yield
