"""Authenticated, revision-checked settings. User ID is never accepted as input."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.db.session import get_db
from app.db.models import User, UserPreference
from app.schemas.preferences import PersonalPreferences, PreferenceResponse, PreferenceUpdate

router = APIRouter(prefix="/preferences", tags=["Personal preferences"])


async def read_preferences(db: AsyncSession, user_id) -> PreferenceResponse:
    row = await db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))
    return PreferenceResponse(**row.settings_json, revision=row.revision) if row else PreferenceResponse()


@router.get("", response_model=PreferenceResponse)
async def get_preferences(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await read_preferences(db, user.id)


@router.put("", response_model=PreferenceResponse)
async def update_preferences(data: PreferenceUpdate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": f"preferences:{user.id}"})
    row = await db.scalar(select(UserPreference).where(UserPreference.user_id == user.id).with_for_update().execution_options(populate_existing=True))
    if data.revision != (row.revision if row else 0):
        raise HTTPException(409, "Settings changed in another tab. Reload before saving.")
    values = PersonalPreferences.model_validate(data.model_dump(exclude={"revision"})).model_dump()
    if row is None:
        row = UserPreference(user_id=user.id, settings_json=values, revision=1)
        db.add(row)
    else:
        row.settings_json = values
        row.revision += 1
    await db.commit()
    return PreferenceResponse(**values, revision=row.revision)
