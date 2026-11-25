"""Authenticated owner-private Agent configuration and public room identity."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict, Field

from app.api.deps import get_current_user, get_db
from app.db.models import User
from app.schemas.agents import (
    AgentClone, AgentCreate, AgentListResponse, AgentMemberCreate, AgentMemberListResponse,
    AgentMemberResponse, AgentMemberUpdate, AgentResponse, AgentRevisionListResponse, AgentUpdate,
    AgentGroupUpdate, AgentGroupCreate, GroupWhiteboardPin, SkillCreate, SkillUpdate, AgentChatStart,
    AgentMemoryCreate, AgentMemoryResolve, AgentMemoryUpdate, AgentMemoryMerge, AgentMemoryRestore, AgentMemoryUndoMerge,
)
from app.services.agentic.definitions import AgentDefinitionRepository, agent_payload, catalog


router = APIRouter(prefix="/agents", tags=["Agents"])


class MemoryRecallPreview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=1000)


@router.post("/memory/{scope_kind}/{scope_id}/recall")
async def recall_memory(scope_kind: str, scope_id: UUID, workspace_id: UUID, body: MemoryRecallPreview,
                        response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.memory_context import preview_memory_context
    value = await preview_memory_context(memory_repository(db, user.id, workspace_id, scope_kind, scope_id), body.query)
    # Preview may warm a transaction-local vector index; it never persists a memory or configuration.
    await db.rollback()
    response.headers["Cache-Control"] = "no-store"
    return value


@router.get("/memory/{scope_kind}/{scope_id}")
async def list_memory(scope_kind: str, scope_id: UUID, workspace_id: UUID,
                      status: str = Query("approved", pattern="^(approved|pending|rejected)$"),
                      query: str = Query("", max_length=200), limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await memory_repository(db, user.id, workspace_id, scope_kind, scope_id).list(status, query, limit, offset)


@router.post("/memory/{scope_kind}/{scope_id}", status_code=201)
async def create_memory(scope_kind: str, scope_id: UUID, workspace_id: UUID, body: AgentMemoryCreate,
                        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await memory_repository(db, user.id, workspace_id, scope_kind, scope_id).create(
        body.id, body.content, expiry_days=body.expiry_days)


@router.post("/memory/{scope_kind}/{scope_id}/{entry_id}/review")
async def review_memory(scope_kind: str, scope_id: UUID, entry_id: UUID, workspace_id: UUID, body: AgentMemoryResolve,
                        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await memory_repository(db, user.id, workspace_id, scope_kind, scope_id).resolve(entry_id, body)


@router.post("/memory/{scope_kind}/{scope_id}/merge", status_code=201)
async def merge_memories(scope_kind: str, scope_id: UUID, workspace_id: UUID, body: AgentMemoryMerge,
                         db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await memory_repository(db, user.id, workspace_id, scope_kind, scope_id).merge(body)


@router.post("/memory/{scope_kind}/{scope_id}/{entry_id}/restore")
async def restore_memory(scope_kind: str, scope_id: UUID, entry_id: UUID, workspace_id: UUID, body: AgentMemoryRestore,
                         db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await memory_repository(db, user.id, workspace_id, scope_kind, scope_id).restore(entry_id, body)


@router.post("/memory/{scope_kind}/{scope_id}/{entry_id}/undo-merge")
async def undo_memory_merge(scope_kind: str, scope_id: UUID, entry_id: UUID, workspace_id: UUID, body: AgentMemoryUndoMerge,
                            db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await memory_repository(db, user.id, workspace_id, scope_kind, scope_id).undo_merge(entry_id, body.expected_revision)


@router.get("/memory/{scope_kind}/{scope_id}/{entry_id}/history")
async def memory_history(scope_kind: str, scope_id: UUID, entry_id: UUID, workspace_id: UUID,
                         db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await memory_repository(db, user.id, workspace_id, scope_kind, scope_id).history(entry_id)


@router.put("/memory/{scope_kind}/{scope_id}/{entry_id}")
async def update_memory(scope_kind: str, scope_id: UUID, entry_id: UUID, workspace_id: UUID, body: AgentMemoryUpdate,
                        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await memory_repository(db, user.id, workspace_id, scope_kind, scope_id).update(entry_id, body)


def memory_repository(db, user_id, workspace_id, scope_kind, scope_id):
    from fastapi import HTTPException
    from app.services.agentic.memory_repository import AgentMemoryRepository
    if scope_kind not in {"agent", "group"}:
        raise HTTPException(422, "Memory scope must be agent or group")
    return AgentMemoryRepository(db, user_id, workspace_id,
        **({"agent_id": scope_id} if scope_kind == "agent" else {"conversation_id": scope_id}))


@router.get("/groups")
async def list_groups(workspace_id: UUID, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.groups import AgentGroupRepository
    return await AgentGroupRepository(db, user.id, workspace_id).directory(limit, offset)


@router.post("/groups", status_code=201)
async def create_group(body: AgentGroupCreate, workspace_id: UUID,
                       db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.groups import AgentGroupRepository
    return await AgentGroupRepository(db, user.id, workspace_id).create_group(body)


@router.get("/skills")
async def list_skills(workspace_id: UUID, limit: int = Query(100, ge=1, le=100), offset: int = Query(0, ge=0),
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.skill_repository import SkillRepository
    return await SkillRepository(db, user.id, workspace_id).list_skills(limit, offset)


@router.post("/skills", status_code=201)
async def create_skill(body: SkillCreate, workspace_id: UUID,
                       db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.skill_repository import SkillRepository
    return await SkillRepository(db, user.id, workspace_id).write_skill(body)


@router.get("/skills/{skill_id}")
async def get_skill(skill_id: str, workspace_id: UUID,
                    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.skills import validate_skill_ids
    from fastapi import HTTPException
    try:
        validate_skill_ids([skill_id])
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    from app.services.agentic.skill_repository import SkillRepository
    return await SkillRepository(db, user.id, workspace_id).get_skill(skill_id)


@router.put("/skills/{skill_id}")
async def update_skill(skill_id: UUID, body: SkillUpdate, workspace_id: UUID,
                       db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.skill_repository import SkillRepository
    return await SkillRepository(db, user.id, workspace_id).write_skill(body, str(skill_id))


@router.delete("/skills/{skill_id}", status_code=204)
async def delete_skill(skill_id: UUID, workspace_id: UUID, expected_revision: int = Query(ge=1),
                       db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.skill_repository import SkillRepository
    await SkillRepository(db, user.id, workspace_id).remove_skill(str(skill_id), expected_revision)
    return Response(status_code=204)


@router.get("/conversations/{conversation_id}/group")
async def get_group(conversation_id: UUID, workspace_id: UUID,
                    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.groups import AgentGroupRepository
    return await AgentGroupRepository(db, user.id, workspace_id).read(conversation_id)


@router.put("/conversations/{conversation_id}/group")
async def save_group(conversation_id: UUID, workspace_id: UUID, body: AgentGroupUpdate,
                     db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.groups import AgentGroupRepository
    return await AgentGroupRepository(db, user.id, workspace_id).save_group(conversation_id, body)


@router.get("/conversations/{conversation_id}/files")
async def agent_files(conversation_id: UUID, workspace_id: UUID,
                      limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.adapters.actor_files import list_actor_files
    return await list_actor_files(db, user.id, workspace_id, conversation_id, limit, offset)


@router.post("/conversations/{conversation_id}/whiteboard")
async def pin_group_answer(conversation_id: UUID, workspace_id: UUID, body: GroupWhiteboardPin,
                           db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.groups import AgentGroupRepository
    return await AgentGroupRepository(db, user.id, workspace_id).pin_answer(conversation_id, body)


@router.delete("/conversations/{conversation_id}/whiteboard/{entry_id}")
async def unpin_group_answer(conversation_id: UUID, entry_id: UUID, workspace_id: UUID,
                             expected_revision: int = Query(ge=1),
                             db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.agentic.groups import AgentGroupRepository
    return await AgentGroupRepository(db, user.id, workspace_id).unpin_answer(
        conversation_id, entry_id, expected_revision)


@router.get("/catalog")
async def agent_catalog(
    workspace_id: UUID,
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    await AgentDefinitionRepository(db, user.id, workspace_id).access()
    return await catalog(db, user.id, workspace_id)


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


@router.post("/{agent_id}/conversations", status_code=201)
async def start_agent_chat(agent_id: UUID, body: AgentChatStart, workspace_id: UUID,
                          db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await AgentDefinitionRepository(db, user.id, workspace_id).start_chat(agent_id, body)


@router.get("/{agent_id}/conversations")
async def agent_chat_history(agent_id: UUID, workspace_id: UUID,
                             limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                             db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await AgentDefinitionRepository(db, user.id, workspace_id).chat_history(agent_id, limit, offset)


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
