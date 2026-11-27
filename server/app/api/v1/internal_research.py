from uuid import UUID
from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.db.models import User, StudyArtifact
from app.schemas.internal_research import ResearchCreate, ResearchAction, ResearchExport
from app.services.study import internal_research as service
from app.services.study.scoped_sources import access

router = APIRouter(prefix="/study/internal-research", tags=["Internal Research"])


@router.get("")
async def listing(workspace_id: UUID, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    await access(db, user.id, workspace_id)
    rows = await db.scalars(select(StudyArtifact).where(StudyArtifact.workspace_id == workspace_id,
        StudyArtifact.created_by == user.id, StudyArtifact.artifact_type == "internal_research").order_by(StudyArtifact.created_at.desc()).limit(50))
    return {"items": [{"id": row.id, "title": row.title, "status": row.meta_json["status"]} for row in rows]}


@router.post("", status_code=201)
async def create(data: ResearchCreate, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await service.create(db, user.id, data)


@router.get("/{key}")
async def read(key: UUID, workspace_id: UUID, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return service.dto(await service.owned(db, user.id, workspace_id, key))


@router.post("/{key}/actions")
async def action(key: UUID, data: ResearchAction, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await service.act(db, user.id, key, data)


@router.post("/{key}/export")
async def export(key: UUID, data: ResearchExport, response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await service.export(db, user.id, key, data)
