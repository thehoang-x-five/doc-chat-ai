"""Personal Markdown skill CRUD with workspace ACL and revision conflicts."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select, text

from app.db.models import AgentSkill
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.skills import SKILLS, parse_skill, resolve_skills


def summary(item):
    return {key: item[key] for key in ("id", "name", "description", "tags", "version", "revision", "builtin")}


class SkillRepository(AgentDefinitionRepository):
    async def list_skills(self, limit=100, offset=0):
        await self.access()
        query = select(AgentSkill).where(AgentSkill.owner_id == self.user_id,
            AgentSkill.workspace_id == self.workspace_id, AgentSkill.deleted_at.is_(None))
        total = await self.db.scalar(select(func.count()).select_from(query.subquery()))
        builtins = [{"id": key, **value, "revision": 1, "builtin": True} for key, value in SKILLS.items()]
        prefix = builtins[offset:offset + limit]
        rows = list((await self.db.scalars(query.order_by(AgentSkill.updated_at.desc(), AgentSkill.id)
                    .offset(max(0, offset - len(builtins))).limit(limit - len(prefix)))).all())
        items = prefix + [{"id": str(row.id), **parse_skill(row.markdown), "revision": row.revision, "builtin": False} for row in rows]
        return {"items": [summary(item) for item in items], "total": total + len(builtins)}

    async def get_skill(self, key):
        await self.access()
        return (await resolve_skills(self.db, self.user_id, self.workspace_id, [key]))[0]

    async def write_skill(self, body, key=None):
        await self.access(write=True)
        skill_id = UUID(key) if key else body.id
        if key and body.id != skill_id:
            raise HTTPException(422, "Skill request ID does not match its URL")
        await self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": f"agent-skill:{skill_id}"})
        row = await self.db.scalar(select(AgentSkill).where(AgentSkill.id == skill_id).with_for_update())
        if row and (row.owner_id != self.user_id or row.workspace_id != self.workspace_id or row.deleted_at):
            raise HTTPException(409, "Skill request identifier unavailable")
        if key:
            if row is None:
                raise HTTPException(404, "Skill not found")
            if row.revision != body.expected_revision:
                raise HTTPException(409, "Skill changed. Reload before saving; your draft has not been applied.")
            row.markdown = body.markdown
            row.revision += 1
            row.updated_at = datetime.now(timezone.utc)
        elif row:
            if row.markdown != body.markdown or row.revision != 1:
                raise HTTPException(409, "Skill request identifier already used")
        else:
            self.db.add(AgentSkill(id=skill_id, workspace_id=self.workspace_id, owner_id=self.user_id,
                                   revision=1, markdown=body.markdown))
        await self.db.commit()
        return await self.get_skill(str(skill_id))

    async def remove_skill(self, key, revision):
        await self.access(write=True)
        row = await self.db.scalar(select(AgentSkill).where(AgentSkill.id == UUID(key),
            AgentSkill.owner_id == self.user_id, AgentSkill.workspace_id == self.workspace_id).with_for_update())
        if row is None:
            raise HTTPException(404, "Skill not found")
        if row.revision != revision or row.deleted_at:
            raise HTTPException(409, "Skill changed. Reload before deleting.")
        row.deleted_at = datetime.now(timezone.utc)
        row.revision += 1
        await self.db.commit()
