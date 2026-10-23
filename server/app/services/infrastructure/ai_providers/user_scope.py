"""User-scoped AI provider routing shared by APIs and background workers."""

from contextlib import asynccontextmanager
from typing import Iterable

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    CloudCodeAccount,
    current_cloudcode_account_ids,
    current_cloudcode_user,
    get_cloudcode_manager,
)
from app.services.infrastructure.ai_providers.manager import current_user_id


def owns_cloudcode_identity(account: CloudCodeAccount, user: User) -> bool:
    """Match a verified Google subject, never an email or another account owner."""
    subject = str(getattr(user, "google_id", "") or "").strip()
    token = getattr(account, "token", None)
    return bool(
        subject and token and getattr(token, "email_verified", None) is True
        and subject == str(getattr(token, "google_id", "") or "").strip()
    )


def can_use_cloudcode_account(account: CloudCodeAccount, user: User) -> bool:
    return (
        str(getattr(user, "role_global", "") or "").upper() == "ADMIN"
        or str(getattr(account, "owner_id", "") or "") == str(user.id)
        or owns_cloudcode_identity(account, user)
    )


def cloudcode_account_permissions(account: CloudCodeAccount, user: User) -> dict:
    identity_owner = owns_cloudcode_identity(account, user)
    admin = str(getattr(user, "role_global", "") or "").upper() == "ADMIN"
    direct_owner = str(getattr(account, "owner_id", "") or "") == str(user.id)
    defaults = getattr(account, "default_user_ids", None)
    token = getattr(account, "token", None)
    return {
        "isOwn": identity_owner or direct_owner,
        "isDefault": str(user.id) in defaults if isinstance(defaults, list) else bool(
            direct_owner and getattr(account, "is_default", False)
        ),
        "canRevokeSharing": bool(identity_owner and account.owner_id and not direct_owner),
        "disconnectScope": "account" if admin or identity_owner else "link",
        "requiresReconnect": not bool(
            getattr(token, "google_id", None)
            and getattr(token, "email_verified", None) is True
        ),
    }


async def visible_cloudcode_accounts(
    accounts: Iterable[CloudCodeAccount],
    user: User,
    db: AsyncSession,
) -> tuple[list[CloudCodeAccount], set[str], set[str]]:
    """Resolve direct grants and verified subjects without transitive linking."""
    account_list = list(accounts)
    if str(getattr(user, "role_global", "") or "").upper() == "ADMIN":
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

    owner_ids = {str(user.id)}
    visible = [account for account in account_list if can_use_cloudcode_account(account, user)]
    return visible, owner_ids, set()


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
    principal_token = current_cloudcode_user.set(user)
    cloudcode_token = current_cloudcode_account_ids.set(
        frozenset(account.id for account in visible)
    )
    try:
        yield
    finally:
        current_cloudcode_account_ids.reset(cloudcode_token)
        current_cloudcode_user.reset(principal_token)
        current_user_id.reset(user_token)
