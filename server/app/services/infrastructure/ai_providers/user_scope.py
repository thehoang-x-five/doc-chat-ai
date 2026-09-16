"""User-scoped AI provider routing shared by APIs and background workers."""

from contextlib import asynccontextmanager
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    CloudCodeAccount,
    current_cloudcode_account_ids,
    get_cloudcode_manager,
)
from app.services.infrastructure.ai_providers.manager import current_user_id


async def visible_cloudcode_accounts(
    accounts: Iterable[CloudCodeAccount],
    user: User,
    db: AsyncSession,
) -> tuple[list[CloudCodeAccount], set[str], set[str]]:
    """Resolve accounts linked to a user by owner id or verified Google email."""
    account_list = list(accounts)
    if str(user.role_global or "").upper() == "ADMIN":
        owner_ids = {
            str(getattr(account, "owner_id", "") or "")
            for account in account_list
        }
        emails = {
            str(account.email).lower()
            for account in account_list
            if account.email
        }
        return account_list, owner_ids, emails

    result = await db.execute(select(User.id, User.email))
    users = [
        (str(row[0]), str(row[1]).lower())
        for row in result.all()
        if row[1]
    ]
    owner_ids = {str(user.id)}
    emails = {str(user.email).lower()}

    changed = True
    while changed:
        changed = False
        for user_id, email in users:
            if email in emails and user_id not in owner_ids:
                owner_ids.add(user_id)
                changed = True
        for account in account_list:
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
        for account in account_list
        if str(getattr(account, "owner_id", "") or "") in owner_ids
        or str(account.email or "").lower() in emails
    ]
    return visible, owner_ids, emails


@asynccontextmanager
async def user_ai_provider_scope(db: AsyncSession, user: User):
    """Set and reliably reset API-key and CloudCode routing for one user."""
    manager = get_cloudcode_manager()
    if not manager.list_accounts():
        await manager.load_accounts()
    visible, _, _ = await visible_cloudcode_accounts(
        manager.list_accounts(),
        user,
        db,
    )
    user_token = current_user_id.set(str(user.id))
    cloudcode_token = current_cloudcode_account_ids.set(
        frozenset(account.id for account in visible)
    )
    try:
        yield
    finally:
        current_cloudcode_account_ids.reset(cloudcode_token)
        current_user_id.reset(user_token)
