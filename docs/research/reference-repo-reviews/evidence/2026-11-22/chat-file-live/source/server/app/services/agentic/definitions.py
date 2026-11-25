"""Persistence and admission for Agent configuration, without execution grants.

Personal definitions are private. Conversation membership exposes only identity,
and does not grant tools, private memory, prompts or the owner's credentials.
"""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    AgentConfigRevision, AgentDefinition, Conversation, ConversationAgentMembership, User, WorkspaceUser,
)
from app.schemas.agents import AGENT_ICONS, AgentCreate, AgentWrite
from app.services.agentic.agent_registry import build_product_agent_registry

DIRECT_DISPATCH_CAPABILITIES = ("AssistantAgent", "CoordinatorAgent", "MultimodalEvidenceAgent", "LearningDecisionAgent", "CriticVerificationAgent")


async def model_catalog(db: AsyncSession, user_id: UUID) -> list[dict]:
    """Reuse the current authenticated user's connected provider model catalog."""
    from app.api.v1.models import list_all_models

    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(403, "User account unavailable")
    result = await list_all_models(user=user, db=db, refresh=False)
    # Images and other non-text endpoints cannot be configured as Agent models.
    return [{"id": item.id, "name": item.name, "available": item.available,
             "availability_status": item.availability_status}
            for item in result.models if item.type in {"text", "thinking"}]


async def catalog(db: AsyncSession, user_id: UUID, workspace_id: UUID | None = None) -> dict:
    from app.services.agentic.skills import SKILLS, SKILL_VERSION
    registry = build_product_agent_registry()
    capabilities = [
        {"id": item.name, "version": item.version, "tool_ids": sorted(item.allowed_tools),
         "input_schema": item.input_schema, "output_schema": item.output_schema}
        for item in registry.list()
    ]
    templates = []
    for capability, name, description, icon in [
        ("AssistantAgent", "Independent assistant", "Own chat session, tools, files and addressed collaboration.", "bot"),
        ("CoordinatorAgent", "Study assistant", "Plan and explain within the configured scope.", "bot"),
        ("MultimodalEvidenceAgent", "Evidence reader", "Find and read authorized evidence.", "search"),
        ("LearningDecisionAgent", "Learning guide", "Use observed learning evidence for recommendations.", "graduation-cap"),
        ("CriticVerificationAgent", "Evidence reviewer", "Review claims against their evidence.", "shield"),
    ]:
        item = AgentWrite(name=name, description=description, icon=icon, config={
            "capability": capability, "tool_ids": sorted(registry.get(capability).allowed_tools - {"memory_read:v1", "memory_search:v1", "memory_propose:v1", "personal_memori_search:v1", "web_research:v1", "generate_image:v1", "create_document_file:v1"}),
        })
        templates.append({"id": capability, **item.model_dump(mode="json")})
    skills = [{"id": key, "name": item["name"], "version": item["version"]} for key, item in SKILLS.items()]
    if workspace_id:
        from app.services.agentic.skill_repository import SkillRepository
        skills = (await SkillRepository(db, user_id, workspace_id).list_skills())["items"]
    return {
        "schema_version": "agent-definitions:v1",
        "features": {"management": True, "direct_dispatch": True, "conversation_membership": True,
                     "collaboration": True},
        "skills": skills,
        "dispatch_capabilities": list(DIRECT_DISPATCH_CAPABILITIES),
        "icons": AGENT_ICONS, "capabilities": capabilities,
        "models": await model_catalog(db, user_id), "templates": templates,
    }


def snapshot(body: AgentWrite) -> dict:
    return body.model_dump(mode="json", include={"name", "description", "icon", "appearance", "status", "config"})


def agent_payload(item: AgentDefinition) -> dict:
    return {
        "id": item.id, "workspace_id": item.workspace_id, "owner_id": item.owner_id,
        "name": item.name, "description": item.description, "icon": item.icon, "status": item.status,
        "appearance": item.appearance_json,
        "current_revision": item.current_revision, "config": item.config_json,
        "created_at": item.created_at, "updated_at": item.updated_at,
    }


def member_payload(item: ConversationAgentMembership, agent: AgentDefinition) -> dict:
    return {
        "agent_id": item.agent_id, "name": agent.name, "description": agent.description,
        "icon": agent.icon, "status": item.status, "version": item.version,
        "appearance": agent.appearance_json,
        "agent_status": "deleted" if agent.deleted_at is not None else agent.status,
        "added_at": item.added_at, "updated_at": item.updated_at,
    }


class AgentDefinitionRepository:
    def __init__(self, db: AsyncSession, user_id: UUID, workspace_id: UUID):
        self.db = db
        self.user_id = user_id
        self.workspace_id = workspace_id

    async def access(self, *, write: bool = False) -> None:
        query = select(WorkspaceUser).where(
            WorkspaceUser.user_id == self.user_id, WorkspaceUser.workspace_id == self.workspace_id,
        )
        if write:
            query = query.with_for_update()
        member = await self.db.scalar(query.execution_options(populate_existing=True))
        if member is None:
            raise HTTPException(403, "Workspace access denied")
        if write and member.role not in {"OWNER", "EDITOR"}:
            raise HTTPException(403, "Workspace owner or editor permission required")

    async def agent(self, agent_id: UUID, *, write: bool = False, include_deleted: bool = False) -> AgentDefinition:
        query = select(AgentDefinition).where(
            AgentDefinition.id == agent_id, AgentDefinition.workspace_id == self.workspace_id,
            AgentDefinition.owner_id == self.user_id,
        )
        if not include_deleted:
            query = query.where(AgentDefinition.deleted_at.is_(None))
        if write:
            query = query.with_for_update()
        item = await self.db.scalar(query.execution_options(populate_existing=True))
        if item is None:
            raise HTTPException(404, "Agent not found")
        return item

    async def dispatch_snapshot(self, conversation_id: UUID, agent_id: UUID, expected_revision: int):
        from app.services.agentic.contracts import AgentExecutionSnapshot

        await self.access()
        item = await self.agent(agent_id)
        await self.conversation(conversation_id)
        self.check_revision(item, expected_revision)
        member = await self.db.scalar(select(ConversationAgentMembership).where(
            ConversationAgentMembership.workspace_id == self.workspace_id,
            ConversationAgentMembership.conversation_id == conversation_id,
            ConversationAgentMembership.agent_id == agent_id,
            ConversationAgentMembership.status == "active",
        ).execution_options(populate_existing=True))
        if item.status != "enabled" or member is None:
            raise HTTPException(409, "Agent must be enabled and an active conversation member")
        body = AgentWrite(name=item.name, description=item.description, icon=item.icon,
                          appearance=item.appearance_json, status=item.status, config=item.config_json)
        if body.config.capability not in DIRECT_DISPATCH_CAPABILITIES:
            raise HTTPException(422, "This Agent capability does not support direct Chat dispatch yet")
        await self.validate_configuration(body)
        from app.services.agentic.skills import resolve_skills
        return AgentExecutionSnapshot(agent_id=item.id, revision=item.current_revision,
                                      membership_version=member.version, name=item.name,
                                      icon=item.icon, appearance=body.appearance, config=body.config,
                                      skills=await resolve_skills(self.db, self.user_id, self.workspace_id, body.config.skill_ids))

    async def conversation(self, conversation_id: UUID, *, write: bool = False) -> Conversation:
        query = select(Conversation).where(
            Conversation.id == conversation_id, Conversation.workspace_id == self.workspace_id,
            Conversation.deleted_at.is_(None),
        )
        if write:
            query = query.with_for_update()
        item = await self.db.scalar(query.execution_options(populate_existing=True))
        if item is None:
            raise HTTPException(404, "Conversation not found")
        if write:
            from app.db.models import ConversationAgentGroup
            group_owner = await self.db.scalar(select(ConversationAgentGroup.owner_id).where(
                ConversationAgentGroup.conversation_id == conversation_id,
                ConversationAgentGroup.workspace_id == self.workspace_id))
            if group_owner is not None and group_owner != self.user_id:
                raise HTTPException(403, "Only the group owner can change its membership")
        return item

    @staticmethod
    def check_revision(item: AgentDefinition, expected_revision: int) -> None:
        if item.current_revision != expected_revision:
            raise HTTPException(409, "Agent configuration changed. Reload before saving.")

    def append_revision(self, item: AgentDefinition, value: dict) -> None:
        self.db.add(AgentConfigRevision(
            agent_id=item.id, workspace_id=self.workspace_id, revision=item.current_revision,
            snapshot_json=value, created_by=self.user_id,
        ))

    async def validate_configuration(self, body: AgentWrite, *, existing_model: str | None = None) -> None:
        from app.services.agentic.groups import validate_documents
        from app.services.agentic.skills import resolve_skills
        await validate_documents(self.db, self.workspace_id, body.config.document_ids)
        await resolve_skills(self.db, self.user_id, self.workspace_id, body.config.skill_ids)
        if body.config.model is None:
            return
        models = await model_catalog(self.db, self.user_id)
        selected = next((item for item in models if item["id"] == body.config.model), None)
        # Preserve an unchanged saved text model when its account loses quota;
        # new choices must be available in this caller's connected catalog.
        if selected is None or (not selected["available"] and body.config.model != existing_model):
            raise HTTPException(422, "Text model unavailable for this account. Select an available model or Auto.")

    async def list(self, limit: int, offset: int) -> dict:
        await self.access()
        statement = select(AgentDefinition).where(
            AgentDefinition.owner_id == self.user_id, AgentDefinition.workspace_id == self.workspace_id,
            AgentDefinition.deleted_at.is_(None),
        )
        total = await self.db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = (await self.db.scalars(statement.order_by(
            AgentDefinition.updated_at.desc(), AgentDefinition.id,
        ).limit(limit).offset(offset))).all()
        return {"items": [agent_payload(item) for item in rows], "total": total}

    async def start_chat(self, agent_id, body):
        await self.access(write=True)
        agent = await self.agent(agent_id, write=True)
        self.check_revision(agent, body.expected_revision)
        if agent.status != "enabled":
            raise HTTPException(409, "Agent is disabled")
        await self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                              {"key": f"agent-group:{body.id}"})
        existing = await self.db.get(Conversation, body.id)
        if existing:
            member = await self.db.scalar(select(ConversationAgentMembership).where(
                ConversationAgentMembership.conversation_id == body.id,
                ConversationAgentMembership.agent_id == agent_id))
            if (existing.created_by != self.user_id or existing.workspace_id != self.workspace_id
                    or existing.deleted_at or not member or member.status != "active"):
                raise HTTPException(409, "Request identifier unavailable")
        else:
            self.db.add(Conversation(id=body.id, workspace_id=self.workspace_id, created_by=self.user_id, title=agent.name))
            await self.db.flush()
            self.db.add(ConversationAgentMembership(conversation_id=body.id, agent_id=agent_id,
                workspace_id=self.workspace_id, status="active", version=1, added_by=self.user_id))
            await self.db.commit()
        return {"conversation_id": body.id, "agent_id": agent.id, "agent_revision": agent.current_revision}

    async def chat_history(self, agent_id: UUID, limit: int, offset: int) -> dict:
        await self.access()
        await self.agent(agent_id)
        # Only the caller's rooms; being an editor or knowing an Agent ID is not a history grant.
        query = select(Conversation).join(ConversationAgentMembership,
            (ConversationAgentMembership.conversation_id == Conversation.id)
            & (ConversationAgentMembership.workspace_id == Conversation.workspace_id)).where(
            Conversation.workspace_id == self.workspace_id, Conversation.created_by == self.user_id,
            Conversation.deleted_at.is_(None), ConversationAgentMembership.agent_id == agent_id,
            ConversationAgentMembership.status == "active")
        total = await self.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = list(await self.db.scalars(query.order_by(Conversation.updated_at.desc(), Conversation.id)
                                       .limit(limit).offset(offset)))
        return {"items": [{"id": row.id, "title": row.title, "updated_at": row.updated_at,
                           "archived": row.is_archived} for row in rows], "total": total}

    async def create(self, body: AgentCreate, *, clone_id: UUID | None = None, clone_revision: int | None = None) -> dict:
        await self.access(write=True)
        # Serialize retries before checking the ID, including attempts from other owners.
        await self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                              {"key": f"agent-definition:{body.id}"})
        existing = await self.db.scalar(select(AgentDefinition).where(AgentDefinition.id == body.id))
        value = snapshot(body)
        if existing is not None:
            if (existing.owner_id != self.user_id or existing.workspace_id != self.workspace_id
                    or existing.deleted_at is not None or existing.cloned_from_id != clone_id
                    or existing.cloned_from_revision != clone_revision):
                raise HTTPException(409, "Request identifier unavailable")
            initial = await self.db.scalar(select(AgentConfigRevision.snapshot_json).where(
                AgentConfigRevision.agent_id == body.id, AgentConfigRevision.revision == 1,
            ))
            if not initial or snapshot(AgentWrite.model_validate(initial)) != value:
                raise HTTPException(409, "Request identifier already used for another configuration")
            return agent_payload(existing)
        await self.validate_configuration(body)
        item = AgentDefinition(
            id=body.id, workspace_id=self.workspace_id, owner_id=self.user_id,
            current_revision=1, config_json=value["config"], appearance_json=value["appearance"],
            cloned_from_id=clone_id, cloned_from_revision=clone_revision,
            **{key: value[key] for key in ("name", "description", "icon", "status")},
        )
        self.db.add(item)
        await self.db.flush()
        self.append_revision(item, value)
        await self.db.commit()
        await self.db.refresh(item)
        return agent_payload(item)

    async def save(self, agent_id: UUID, body) -> dict:
        await self.access(write=True)
        item = await self.agent(agent_id, write=True)
        self.check_revision(item, body.expected_revision)
        await self.validate_configuration(body, existing_model=item.config_json.get("model"))
        value = snapshot(body)
        item.name, item.description, item.icon, item.status = (
            value[key] for key in ("name", "description", "icon", "status")
        )
        item.config_json = value["config"]
        item.appearance_json = value["appearance"]
        item.current_revision += 1
        item.updated_at = datetime.now(timezone.utc)
        self.append_revision(item, value)
        await self.db.commit()
        await self.db.refresh(item)
        return agent_payload(item)

    async def clone(self, agent_id: UUID, body) -> dict:
        await self.access(write=True)
        if agent_id == body.id:
            raise HTTPException(409, "A clone requires a new request identifier")
        await self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                              {"key": f"agent-definition:{body.id}"})
        existing = await self.db.scalar(select(AgentDefinition).where(AgentDefinition.id == body.id))
        if existing is not None:
            # A committed clone retry is independent of subsequent source edits,
            # disablement or soft deletion. Never inspect a foreign ID's data.
            if (existing.owner_id != self.user_id or existing.workspace_id != self.workspace_id
                    or existing.deleted_at is not None or existing.cloned_from_id != agent_id
                    or existing.cloned_from_revision != body.expected_revision):
                raise HTTPException(409, "Request identifier unavailable")
            initial = await self.db.scalar(select(AgentConfigRevision.snapshot_json).where(
                AgentConfigRevision.agent_id == body.id, AgentConfigRevision.revision == 1,
            ))
            if not initial or initial.get("name") != body.name:
                raise HTTPException(409, "Request identifier already used for another clone")
            return agent_payload(existing)
        item = await self.agent(agent_id, write=True)
        self.check_revision(item, body.expected_revision)
        clone_body = AgentCreate(
            id=body.id, name=body.name, description=item.description, icon=item.icon,
            appearance=item.appearance_json, status="enabled", config=item.config_json,
        )
        return await self.create(clone_body, clone_id=item.id, clone_revision=item.current_revision)

    async def remove(self, agent_id: UUID, expected_revision: int) -> None:
        await self.access(write=True)
        item = await self.agent(agent_id, write=True, include_deleted=True)
        if item.deleted_at is not None:
            if item.current_revision == expected_revision + 1:
                return
            raise HTTPException(409, "Agent was already deleted with another revision")
        self.check_revision(item, expected_revision)
        item.deleted_at = datetime.now(timezone.utc)
        item.updated_at = item.deleted_at
        item.status = "disabled"
        item.current_revision += 1
        value = {key: getattr(item, key) for key in ("name", "description", "icon", "status")}
        value.update(config=item.config_json, appearance=item.appearance_json, deleted=True)
        self.append_revision(item, value)
        await self.db.execute(update(ConversationAgentMembership).where(
            ConversationAgentMembership.agent_id == item.id,
            ConversationAgentMembership.status == "active",
        ).values(status="removed", version=ConversationAgentMembership.version + 1, updated_at=item.deleted_at))
        await self.db.commit()

    async def revisions(self, agent_id: UUID, limit: int, offset: int) -> dict:
        await self.access()
        await self.agent(agent_id, include_deleted=True)
        statement = select(AgentConfigRevision).where(
            AgentConfigRevision.agent_id == agent_id, AgentConfigRevision.workspace_id == self.workspace_id,
        )
        total = await self.db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = (await self.db.scalars(statement.order_by(AgentConfigRevision.revision.desc()).limit(limit).offset(offset))).all()
        return {"items": [
            {"id": item.id, "revision": item.revision, "snapshot": item.snapshot_json,
             "created_by": item.created_by, "created_at": item.created_at} for item in rows
        ], "total": total}

    async def members(self, conversation_id: UUID, limit: int, offset: int, include_removed: bool) -> dict:
        await self.access()
        await self.conversation(conversation_id)
        statement = select(ConversationAgentMembership, AgentDefinition).join(
            AgentDefinition, (AgentDefinition.id == ConversationAgentMembership.agent_id)
            & (AgentDefinition.workspace_id == ConversationAgentMembership.workspace_id),
        ).where(ConversationAgentMembership.conversation_id == conversation_id,
                ConversationAgentMembership.workspace_id == self.workspace_id)
        if not include_removed:
            statement = statement.where(ConversationAgentMembership.status == "active", AgentDefinition.deleted_at.is_(None))
        total = await self.db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = (await self.db.execute(statement.order_by(
            ConversationAgentMembership.added_at, ConversationAgentMembership.id,
        ).limit(limit).offset(offset))).all()
        return {"items": [member_payload(member, agent) for member, agent in rows], "total": total}

    async def add_member(self, conversation_id: UUID, agent_id: UUID) -> dict:
        await self.access(write=True)
        # Lock Agent before conversation, matching removal and preventing lock inversion.
        agent = await self.agent(agent_id, write=True)
        await self.conversation(conversation_id, write=True)
        if agent.status != "enabled":
            raise HTTPException(409, "Disabled Agents cannot join a conversation")
        item = await self.db.scalar(select(ConversationAgentMembership).where(
            ConversationAgentMembership.conversation_id == conversation_id,
            ConversationAgentMembership.agent_id == agent_id,
        ).with_for_update().execution_options(populate_existing=True))
        if item is not None:
            if item.status != "active":
                raise HTTPException(409, "Membership was removed. Reactivate with its current version.")
            return member_payload(item, agent)
        item = ConversationAgentMembership(
            conversation_id=conversation_id, agent_id=agent_id, workspace_id=self.workspace_id,
            status="active", version=1, added_by=self.user_id,
        )
        self.db.add(item)
        await self.db.commit()
        await self.db.refresh(item)
        return member_payload(item, agent)

    async def save_member(self, conversation_id: UUID, agent_id: UUID, body) -> dict:
        await self.access(write=True)
        agent = await self.agent(agent_id, write=True, include_deleted=True)
        await self.conversation(conversation_id, write=True)
        item = await self.db.scalar(select(ConversationAgentMembership).where(
            ConversationAgentMembership.conversation_id == conversation_id,
            ConversationAgentMembership.agent_id == agent_id,
            ConversationAgentMembership.workspace_id == self.workspace_id,
        ).with_for_update().execution_options(populate_existing=True))
        if item is None:
            raise HTTPException(404, "Agent membership not found")
        if item.version != body.expected_version:
            raise HTTPException(409, "Agent membership changed. Reload before saving.")
        if body.status == "active" and (agent.status != "enabled" or agent.deleted_at is not None):
            raise HTTPException(409, "Only enabled Agents can join a conversation")
        item.status = body.status
        item.version += 1
        item.updated_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(item)
        return member_payload(item, agent)
