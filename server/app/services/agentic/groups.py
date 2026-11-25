"""Owner-managed group admission. Snapshots never widen document or tool scope."""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select, func, text

from app.db.models import Conversation, ConversationAgentGroup, ConversationAgentMembership, Document
from app.schemas.agents import AgentGroupConfig, AgentWrite
from app.services.agentic.contracts import GroupExecutionSnapshot
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.skills import resolve_skills


async def validate_documents(db, workspace_id, ids, *, lock=False):
    if not ids:
        return
    statement = select(Document.id).where(Document.id.in_(ids), Document.workspace_id == workspace_id,
                                          Document.status.not_in(["DELETED", "ARCHIVED"]))
    if lock:
        statement = statement.order_by(Document.id).with_for_update()
    if set(await db.scalars(statement)) != set(ids):
        raise HTTPException(409, "One or more bound documents are no longer accessible")


class AgentGroupRepository(AgentDefinitionRepository):
    async def validate_member_instructions(self, conversation_id, config, member_ids=None):
        if not config.member_instructions:
            return
        ids = set(member_ids) if member_ids is not None else set(await self.db.scalars(
            select(ConversationAgentMembership.agent_id).where(
                ConversationAgentMembership.workspace_id == self.workspace_id,
                ConversationAgentMembership.conversation_id == conversation_id,
                ConversationAgentMembership.status == "active")))
        if set(config.member_instructions) - ids:
            raise HTTPException(409, "Group instructions require an active member of this conversation")

    async def directory(self, limit, offset):
        await self.access()
        query = select(ConversationAgentGroup, Conversation).join(Conversation,
            Conversation.id == ConversationAgentGroup.conversation_id).where(
            ConversationAgentGroup.workspace_id == self.workspace_id,
            ConversationAgentGroup.owner_id == self.user_id, Conversation.deleted_at.is_(None),
            Conversation.is_archived.is_(False))
        total = await self.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = (await self.db.execute(query.order_by(ConversationAgentGroup.updated_at.desc(),
            ConversationAgentGroup.conversation_id).limit(limit).offset(offset))).all()
        return {"items": [{"conversation_id": row.conversation_id, "revision": row.revision,
            "name": row.config_json.get("name") or conv.title or "Agent group",
            "config": AgentGroupConfig.model_validate(row.config_json).model_dump(mode="json"),
            "updated_at": row.updated_at} for row, conv in rows], "total": total}

    async def create_group(self, body):
        await self.access(write=True)
        await self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                              {"key": f"agent-group:{body.id}"})
        config = AgentGroupConfig.model_validate(body.model_dump(exclude={"id", "member_ids"}))
        if config.whiteboard:
            raise HTTPException(422, "Pin saved answers after creating the group")
        await self.validate_member_instructions(body.id, config, body.member_ids)
        existing = await self.db.get(Conversation, body.id)
        if existing:
            if existing.created_by != self.user_id or existing.workspace_id != self.workspace_id or existing.deleted_at:
                raise HTTPException(409, "Request identifier unavailable")
            row = await self.group(body.id)
            members = set(await self.db.scalars(select(ConversationAgentMembership.agent_id).where(
                ConversationAgentMembership.conversation_id == body.id, ConversationAgentMembership.status == "active")))
            if not row or row.revision != 1 or AgentGroupConfig.model_validate(row.config_json) != config or members != set(body.member_ids):
                raise HTTPException(409, "Group request identifier already used")
            return {"conversation_id": body.id, "revision": row.revision, "config": row.config_json}
        # Validate every resource before creating any conversation or membership.
        await validate_documents(self.db, self.workspace_id, config.document_ids)
        await resolve_skills(self.db, self.user_id, self.workspace_id, config.skill_ids)
        for agent_id in sorted(body.member_ids):
            agent = await self.agent(agent_id, write=True)
            if agent.status != "enabled":
                raise HTTPException(409, "Only enabled Agents can join a new group")
            await self.validate_configuration(AgentWrite(name=agent.name, description=agent.description,
                icon=agent.icon, status=agent.status, config=agent.config_json), existing_model=agent.config_json.get("model"))
            if agent_id == config.coordinator_id and agent.config_json.get("capability") not in {"CoordinatorAgent", "AssistantAgent"}:
                raise HTTPException(422, "Select an AssistantAgent or CoordinatorAgent as group coordinator")
        self.db.add(Conversation(id=body.id, workspace_id=self.workspace_id, created_by=self.user_id, title=config.name))
        await self.db.flush()
        for agent_id in body.member_ids:
            self.db.add(ConversationAgentMembership(conversation_id=body.id, agent_id=agent_id,
                workspace_id=self.workspace_id, status="active", version=1, added_by=self.user_id))
        self.db.add(ConversationAgentGroup(conversation_id=body.id, workspace_id=self.workspace_id,
            owner_id=self.user_id, revision=1, config_json=config.model_dump(mode="json")))
        await self.db.commit()
        return {"conversation_id": body.id, "revision": 1, "config": config.model_dump(mode="json")}

    async def group(self, conversation_id, *, lock=False):
        conversation = await self.conversation(conversation_id, write=lock)
        # Do not let another workspace member configure/use someone's private Agents.
        if conversation.created_by != self.user_id:
            raise HTTPException(403, "Only the conversation owner can manage its Agent group")
        query = select(ConversationAgentGroup).where(
            ConversationAgentGroup.conversation_id == conversation_id,
            ConversationAgentGroup.workspace_id == self.workspace_id)
        if lock:
            query = query.with_for_update()
        row = await self.db.scalar(query.execution_options(populate_existing=True))
        if row is not None and row.owner_id != self.user_id:
            raise HTTPException(403, "Agent group owner mismatch")
        return row

    async def read(self, conversation_id):
        await self.access()
        row = await self.group(conversation_id)
        return {"revision": row.revision if row else 0,
                "config": AgentGroupConfig.model_validate(row.config_json).model_dump(mode="json") if row else AgentGroupConfig().model_dump(mode="json")}

    async def save_group(self, conversation_id, body):
        await self.access(write=True)
        row = await self.group(conversation_id, lock=True)
        if body.expected_revision != (row.revision if row else 0):
            raise HTTPException(409, "Group configuration changed. Reload before saving.")
        config = AgentGroupConfig.model_validate(body.model_dump(exclude={"expected_revision"}))
        previous = AgentGroupConfig.model_validate(row.config_json) if row else AgentGroupConfig()
        if config.whiteboard != previous.whiteboard:
            raise HTTPException(422, "Use the whiteboard pin/remove endpoints to change shared answers")
        await self.validate_member_instructions(conversation_id, config)
        await validate_documents(self.db, self.workspace_id, config.document_ids)
        await resolve_skills(self.db, self.user_id, self.workspace_id, config.skill_ids)
        if config.enabled:
            await self._members(conversation_id, config.coordinator_id)
        if row is None:
            row = ConversationAgentGroup(conversation_id=conversation_id, workspace_id=self.workspace_id,
                                         owner_id=self.user_id, revision=1, config_json=config.model_dump(mode="json"))
            self.db.add(row)
        else:
            row.revision += 1
            row.config_json = config.model_dump(mode="json")
        if config.name:
            conversation = await self.conversation(conversation_id)
            conversation.title = config.name
        await self.db.commit()
        return {"revision": row.revision, "config": row.config_json}

    async def pin_answer(self, conversation_id, body):
        from app.services.agentic.group_whiteboard import make_entry
        await self.access(write=True)
        row = await self.group(conversation_id, lock=True)
        if row is None or row.revision != body.expected_revision:
            raise HTTPException(409, "Group configuration changed. Reload before pinning.")
        config = AgentGroupConfig.model_validate(row.config_json)
        entry = await make_entry(self.db, conversation_id, body)
        if not any(item.id == entry.id for item in config.whiteboard):
            if len(config.whiteboard) >= 16:
                raise HTTPException(409, "The whiteboard is full. Remove an entry before pinning another.")
            if sum(len(item.quote) for item in config.whiteboard) + len(entry.quote) > 16000:
                raise HTTPException(409, "The whiteboard context limit is 16000 characters. Remove an entry or select a shorter passage.")
            config.whiteboard.append(entry)
            row.config_json = config.model_dump(mode="json")
            row.revision += 1
            await self.db.commit()
        return {"revision": row.revision, "config": config.model_dump(mode="json")}

    async def unpin_answer(self, conversation_id, entry_id, expected_revision):
        await self.access(write=True)
        row = await self.group(conversation_id, lock=True)
        if row is None or row.revision != expected_revision:
            raise HTTPException(409, "Group configuration changed. Reload before removing a pin.")
        config = AgentGroupConfig.model_validate(row.config_json)
        remaining = [entry for entry in config.whiteboard if entry.id != entry_id]
        if len(remaining) != len(config.whiteboard):
            config.whiteboard = remaining
            row.config_json = config.model_dump(mode="json")
            row.revision += 1
            await self.db.commit()
        return {"revision": row.revision, "config": config.model_dump(mode="json")}

    async def _members(self, conversation_id, coordinator_id):
        ids = list(await self.db.scalars(select(ConversationAgentMembership.agent_id).where(
            ConversationAgentMembership.conversation_id == conversation_id,
            ConversationAgentMembership.workspace_id == self.workspace_id,
            ConversationAgentMembership.status == "active").order_by(ConversationAgentMembership.agent_id)))
        if not 2 <= len(ids) <= 8 or coordinator_id not in ids:
            raise HTTPException(409, "An enabled group needs 2 to 8 active members including its coordinator")
        snapshots = []
        for agent_id in ids:
            agent = await self.agent(agent_id)
            snapshots.append(await self.dispatch_snapshot(conversation_id, agent_id, agent.current_revision))
        leader = next(item for item in snapshots if item.agent_id == coordinator_id)
        if leader.config.capability not in {"CoordinatorAgent", "AssistantAgent"}:
            raise HTTPException(422, "Select an AssistantAgent or CoordinatorAgent as the group coordinator")
        return snapshots

    async def execution_snapshot(self, conversation_id):
        await self.access()
        # Normal conversations in shared workspaces must remain usable by members.
        row = await self.db.scalar(select(ConversationAgentGroup).where(
            ConversationAgentGroup.conversation_id == conversation_id,
            ConversationAgentGroup.workspace_id == self.workspace_id))
        if row is None or not row.config_json.get("enabled"):
            return None
        await self.group(conversation_id)
        config = AgentGroupConfig.model_validate(row.config_json)
        await self.validate_member_instructions(conversation_id, config)
        from app.services.agentic.group_whiteboard import validate_entries
        await validate_entries(self.db, conversation_id, config.whiteboard)
        await validate_documents(self.db, self.workspace_id, config.document_ids)
        return GroupExecutionSnapshot(revision=row.revision, config=config,
                                      skills=await resolve_skills(self.db, self.user_id, self.workspace_id, config.skill_ids),
                                      members=await self._members(conversation_id, config.coordinator_id))
