"""Request-independent AI provider scope for study API and background workers."""

from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User


@asynccontextmanager
async def study_user_ai_scope(db: AsyncSession, user: User):
    """Route AI calls through the user's keys and visible CloudCode accounts."""
    from app.api.v1.cloudcode import _visible_cloudcode_accounts
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        current_cloudcode_account_ids,
        get_cloudcode_manager,
    )
    from app.services.infrastructure.ai_providers.manager import current_user_id

    manager = get_cloudcode_manager()
    if not manager.list_accounts():
        await manager.load_accounts()
    visible_accounts, _, _ = await _visible_cloudcode_accounts(manager.list_accounts(), user, db)
    user_token = current_user_id.set(str(user.id))
    cloudcode_token = current_cloudcode_account_ids.set(
        frozenset(account.id for account in visible_accounts)
    )
    try:
        yield
    finally:
        current_cloudcode_account_ids.reset(cloudcode_token)
        current_user_id.reset(user_token)
