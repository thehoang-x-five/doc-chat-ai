"""Owner-approved public search. Never infer consent from a Chat question."""
import re
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.api.deps import get_current_user, get_db
from app.services.conversation import web_research as service

router = APIRouter(prefix="/chat/research", tags=["chat"])


class ResearchConsent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    conversation_id: UUID
    queries: list[str] = Field(min_length=1, max_length=2)
    domains: list[str] = Field(default_factory=list, max_length=8)
    consent: Literal[True]
    agent_id: UUID | None = None
    agent_revision: int | None = Field(default=None, ge=1)

    @field_validator("queries")
    @classmethod
    def bounded_queries(cls, values):
        if any(not 3 <= len(value.strip()) <= 200 or any(ord(c) < 32 for c in value) for value in values):
            raise ValueError("Approve one or two plain queries of 3 to 200 characters")
        return list(dict.fromkeys(value.strip() for value in values))

    @field_validator("consent", mode="before")
    @classmethod
    def explicit_boolean_consent(cls, value):
        if value is not True:
            raise ValueError("Explicit boolean consent is required")
        return value

    @field_validator("domains")
    @classmethod
    def bounded_domains(cls, values):
        result = [value.lower().strip() for value in values]
        if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", value)
               or "." not in value or ".." in value for value in result):
            raise ValueError("Use domain names, not URLs, wildcard patterns or credentials")
        return list(dict.fromkeys(result))

    @model_validator(mode="after")
    def paired_agent(self):
        if (self.agent_id is None) != (self.agent_revision is None):
            raise ValueError("Agent ID and revision must be supplied together")
        return self


@router.get("/capabilities")
async def capabilities(user=Depends(get_current_user)):
    return {"available": service.configured(), "provider": "brave" if service.configured() else None,
            "consent_required": True, "max_queries": 2, "max_pages": 4, "expires_in": service.PACK_TTL}


@router.post("", status_code=201)
async def research(data: ResearchConsent, db=Depends(get_db), user=Depends(get_current_user)):
    return await service.create_pack(db, owner=user.id, workspace=data.workspace_id,
        conversation=data.conversation_id, queries=data.queries, domains=data.domains,
        agent_id=data.agent_id, agent_revision=data.agent_revision)


@router.delete("/{research_id}", status_code=204)
async def revoke(research_id: UUID, workspace_id: UUID, conversation_id: UUID,
                 db=Depends(get_db), user=Depends(get_current_user)):
    await service.revoke_pack(db, pack_id=research_id, owner=user.id, workspace=workspace_id,
                              conversation=conversation_id)
