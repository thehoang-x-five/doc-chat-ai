from uuid import UUID
from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.db.models import User
from app.schemas.learning_journey import JourneyOutline, JourneyAction, JourneyAttempt
from app.services.learner import journey_service as service

router = APIRouter(prefix="/learning/journeys", tags=["Learning Journeys"])


@router.get("/{key}")
async def read(key: UUID, workspace_id: UUID, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await service.read(db, user.id, workspace_id, key)


@router.post("/{key}/outline")
async def outline(key: UUID, body: JourneyOutline, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await service.outline(db, user.id, key, body)


@router.post("/{key}/actions")
async def action(key: UUID, body: JourneyAction, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await service.act(db, user.id, key, body)


@router.post("/{key}/attempts")
async def attempt(key: UUID, body: JourneyAttempt, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await service.attempt(db, user.id, key, body)
