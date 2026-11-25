"""Recheck persisted direct-dispatch identity at execution/publication boundaries."""

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import AgentConfigRevision, AgentDefinition, Conversation, ConversationAgentMembership, WorkspaceUser
from app.db.session import AsyncSessionLocal
from app.services.agentic.definitions import DIRECT_DISPATCH_CAPABILITIES


async def ensure_dispatch_valid(context, session=None, *, lock=False, allow_wait=False):
    snapshot = context.agent_snapshot
    group = context.group_snapshot
    if snapshot is None and group is None:
        return
    if session is None:
        async with AsyncSessionLocal() as db:
            await ensure_dispatch_valid(context, db, lock=lock, allow_wait=allow_wait)
        return
    if context.web_research_id:
        from app.services.conversation.web_research import load_pack
        await load_pack(session, pack_id=context.web_research_id, owner=context.user_id,
            workspace=context.workspace_id, conversation=context.conversation_id,
            agent=context.agent_snapshot,
            group=context.group_snapshot, lock=lock)
    from app.services.agentic.lifecycle import check_run_active
    await check_run_active(context, session, lock=lock, allow_wait=allow_wait)
    from app.services.agentic.team_task_store import validate_task_lease
    await validate_task_lease(session, context, lock=lock)
    if group is not None:
        from app.schemas.agents import AgentGroupConfig
        from app.services.agentic.skills import check_skill_snapshot
        from app.services.agentic.groups import AgentGroupRepository, validate_documents
        repository = AgentGroupRepository(session, context.user_id, context.workspace_id)
        await repository.access(write=lock)
        row = await repository.group(context.conversation_id, lock=lock)
        current = AgentGroupConfig.model_validate(row.config_json) if row else None
        # Newly pinned public work applies on the next turn, not to this actor's
        # immutable prompt. Removing/changing an already consumed pin still fences it.
        appended_pins = bool(row and row.revision > group.revision
            and current.model_dump(exclude={"whiteboard"}) == group.config.model_dump(exclude={"whiteboard"})
            and len(current.whiteboard) > len(group.config.whiteboard)
            and all(entry in current.whiteboard for entry in group.config.whiteboard))
        if row is None or ((row.revision != group.revision or current != group.config) and not appended_pins):
            raise HTTPException(409, "Group configuration changed during execution")
        from app.services.agentic.group_whiteboard import validate_entries
        await repository.validate_member_instructions(context.conversation_id, group.config)
        await validate_entries(session, context.conversation_id, group.config.whiteboard, lock=lock)
        ids = set(await session.scalars(select(ConversationAgentMembership.agent_id).where(
            ConversationAgentMembership.conversation_id == context.conversation_id,
            ConversationAgentMembership.workspace_id == context.workspace_id,
            ConversationAgentMembership.status == "active")))
        if ids != {item.agent_id for item in group.members}:
            raise HTTPException(409, "Group membership changed during execution")
        for member in sorted(group.members, key=lambda item: str(item.agent_id)):
            member_context = context.model_copy(update={"group_snapshot": None, "agent_snapshot": member,
                                                        "model_requested": member.config.model, "memory_read_revisions": {},
                                                        "workspace_reads": [],
                                                        "web_research_id": None, "context_reads": [],
                                                        "team_task_id": None, "team_lease_token": None})
            await ensure_dispatch_valid(member_context, session, lock=lock, allow_wait=allow_wait)
        await validate_documents(session, context.workspace_id, group.config.document_ids, lock=lock)
        await check_skill_snapshot(session, context, group.config.skill_ids, group.skills, lock=lock)
        await validate_memory_reads(context, session, lock=lock)
        from app.services.conversation.context_service import validate_context_receipt
        await validate_context_receipt(session, context, lock=lock)
        from app.services.agentic.adapters.actor_workspace import validate_workspace_reads
        await validate_workspace_reads(session, context, lock=lock)
        if lock:
            await check_run_active(context, session, lock=True, allow_wait=allow_wait)
        return
    if (snapshot.config.capability not in DIRECT_DISPATCH_CAPABILITIES
            or context.model_requested != snapshot.config.model):
        raise HTTPException(409, "Agent execution policy does not match its snapshot")
    queries = [
        select(WorkspaceUser).where(WorkspaceUser.workspace_id == context.workspace_id,
                                    WorkspaceUser.user_id == context.user_id),
        select(AgentDefinition).where(AgentDefinition.id == snapshot.agent_id,
                                      AgentDefinition.workspace_id == context.workspace_id,
                                      AgentDefinition.owner_id == context.user_id),
        select(Conversation).where(Conversation.id == context.conversation_id,
                                   Conversation.workspace_id == context.workspace_id,
                                   Conversation.deleted_at.is_(None)),
        select(ConversationAgentMembership).where(
            ConversationAgentMembership.agent_id == snapshot.agent_id,
            ConversationAgentMembership.conversation_id == context.conversation_id,
            ConversationAgentMembership.workspace_id == context.workspace_id),
    ]
    rows = []
    for query in queries:
        if lock:
            query = query.with_for_update()
        rows.append(await session.scalar(query.execution_options(populate_existing=True)))
    membership, agent, conversation, participant = rows
    if (membership is None or agent is None or conversation is None or participant is None
            or agent.deleted_at is not None or agent.status != "enabled"
            or agent.current_revision != snapshot.revision or participant.status != "active"
            or participant.version != snapshot.membership_version):
        raise HTTPException(409, "Agent scope changed. Reload conversation members before retrying.")
    saved = await session.scalar(select(AgentConfigRevision.snapshot_json).where(
        AgentConfigRevision.agent_id == snapshot.agent_id,
        AgentConfigRevision.workspace_id == context.workspace_id,
        AgentConfigRevision.revision == snapshot.revision))
    from app.schemas.agents import AgentAppearance, AgentConfig
    from app.services.agentic.groups import validate_documents
    if (not saved or AgentConfig.model_validate(saved.get("config")).model_dump(mode="json") != snapshot.config.model_dump(mode="json")
            or saved.get("name") != snapshot.name or saved.get("icon") != snapshot.icon
            or AgentAppearance.model_validate(saved.get("appearance", {})) != snapshot.appearance):
        raise HTTPException(409, "Agent snapshot does not match its saved revision")
    await validate_documents(session, context.workspace_id, snapshot.config.document_ids, lock=lock)
    from app.services.agentic.skills import check_skill_snapshot
    await check_skill_snapshot(session, context, snapshot.config.skill_ids, snapshot.skills, lock=lock)
    await validate_memory_reads(context, session, lock=lock)
    from app.services.conversation.context_service import validate_context_receipt
    await validate_context_receipt(session, context, lock=lock)
    from app.services.agentic.adapters.actor_workspace import validate_workspace_reads
    await validate_workspace_reads(session, context, lock=lock)
    if lock:
        await check_run_active(context, session, lock=True, allow_wait=allow_wait)


async def validate_memory_reads(context, session, *, lock=False):
    from datetime import datetime, timezone
    from app.db.models import AgentMemoryEntry
    from app.services.agentic.adapters.personal_memori import validate_personal_memori_reads
    await validate_personal_memori_reads(context, session, lock=lock)
    group, snapshot = context.group_snapshot, context.agent_snapshot
    allowed_agents = set() if group else {snapshot.agent_id}
    for entry_id, revision in sorted(context.memory_read_revisions.items(), key=lambda item: str(item[0])):
        query = select(AgentMemoryEntry).where(AgentMemoryEntry.id == entry_id,
            AgentMemoryEntry.owner_id == context.user_id, AgentMemoryEntry.workspace_id == context.workspace_id)
        if lock:
            query = query.with_for_update()
        entry = await session.scalar(query.execution_options(populate_existing=True))
        if (entry is None or entry.revision != revision or entry.status != "approved"
                or entry.expires_at and entry.expires_at <= datetime.now(timezone.utc)
                or entry.agent_id and entry.agent_id not in allowed_agents
                or entry.conversation_id and (group is None or entry.conversation_id != context.conversation_id)):
            raise HTTPException(409, "Agent memory changed or expired during execution")
        if entry.provenance_json.get("source_message_id"):
            from app.services.agentic.memory_lineage import memory_source_valid
            if not await memory_source_valid(session, context.user_id, context.workspace_id, entry):
                raise HTTPException(409, "Memory source changed during execution")
