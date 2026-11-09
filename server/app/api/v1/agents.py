"""Authenticated owner-private Agent configuration and public room identity."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.db.models import User
from app.schemas.agents import (
    AgentClone, AgentCreate, AgentListResponse, AgentMemberCreate, AgentMemberListResponse,
    AgentMemberResponse, AgentMemberUpdate, AgentResponse, AgentRevisionListResponse, AgentUpdate,
)
from app.services.agentic.definitions import AgentDefinitionRepository, agent_payload, catalog


router = APIRouter(prefix="/agents", tags=["Agents"])


@router.get("/catalog")
async def agent_catalog(
    workspace_id: UUID,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    await AgentDefinitionRepository(db, user.id, workspace_id).access()
    return await catalog(db, user.id)


@router.get("", response_model=AgentListResponse)
async def list_agents(
    workspace_id: UUID,
    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    return await AgentDefinitionRepository(db, user.id, workspace_id).list(limit, offset)


@router.post("", response_model=AgentResponse, status_code=201)
async def create_agent(
    body: AgentCreate, workspace_id: UUID,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    return await AgentDefinitionRepository(db, user.id, workspace_id).create(body)


@router.get("/conversations/{conversation_id}/members", response_model=AgentMemberListResponse)
async def conversation_agents(
    conversation_id: UUID, workspace_id: UUID,
    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), include_removed: bool = False,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    return await AgentDefinitionRepository(db, user.id, workspace_id).members(
        conversation_id, limit, offset, include_removed,
    )


@router.post("/conversations/{conversation_id}/members", response_model=AgentMemberResponse, status_code=201)
async def add_conversation_agent(
    conversation_id: UUID, body: AgentMemberCreate, workspace_id: UUID,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    return await AgentDefinitionRepository(db, user.id, workspace_id).add_member(conversation_id, body.agent_id)


@router.put("/conversations/{conversation_id}/members/{agent_id}", response_model=AgentMemberResponse)
async def update_conversation_agent(
    conversation_id: UUID, agent_id: UUID, body: AgentMemberUpdate, workspace_id: UUID,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    return await AgentDefinitionRepository(db, user.id, workspace_id).save_member(conversation_id, agent_id, body)


@router.get("/{agent_id}/revisions", response_model=AgentRevisionListResponse)
async def agent_revisions(
    agent_id: UUID, workspace_id: UUID,
    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    return await AgentDefinitionRepository(db, user.id, workspace_id).revisions(agent_id, limit, offset)


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID, workspace_id: UUID,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    repository = AgentDefinitionRepository(db, user.id, workspace_id)
    await repository.access()
    return agent_payload(await repository.agent(agent_id))


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID, body: AgentUpdate, workspace_id: UUID,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    return await AgentDefinitionRepository(db, user.id, workspace_id).save(agent_id, body)


@router.post("/{agent_id}/clone", response_model=AgentResponse, status_code=201)
async def clone_agent(
    agent_id: UUID, body: AgentClone, workspace_id: UUID,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    return await AgentDefinitionRepository(db, user.id, workspace_id).clone(agent_id, body)


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(
    agent_id: UUID, workspace_id: UUID, expected_revision: int = Query(ge=1),
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    await AgentDefinitionRepository(db, user.id, workspace_id).remove(agent_id, expected_revision)
    return Response(status_code=204)
