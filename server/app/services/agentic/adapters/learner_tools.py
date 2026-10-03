"""Versioned, workspace-scoped tools for learner-state decisions."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.agentic.contracts import LearnerProfile, ToolResult
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry
from app.services.learner.decision_engine import LearningDecisionEngine
from app.services.learner.profile_service import LearnerProfileService


def register_learner_tools(registry: ToolRegistry, session: AsyncSession) -> None:
    profile_service = LearnerProfileService(session)
    engine = LearningDecisionEngine()

    async def get_profile(context, _tool_input):
        profile = await profile_service.load(
            user_id=context.user_id,
            workspace_id=context.workspace_id,
        )
        return ToolResult(success=True, data=profile.model_dump(mode="json"))

    async def rank_actions(_context, tool_input):
        profile = LearnerProfile.model_validate(tool_input.get("profile") or {})
        decision = engine.rank(profile, goal=str(tool_input.get("goal") or ""))
        return ToolResult(success=True, data=decision.model_dump(mode="json"))

    async def diagnose_gaps(_context, tool_input):
        profile = LearnerProfile.model_validate(tool_input.get("profile") or {})
        decision = engine.diagnose(profile, goal=str(tool_input.get("goal") or ""))
        return ToolResult(success=True, data=decision.model_dump(mode="json"))

    registry.register(
        ToolDefinition(
            name="get_learner_profile",
            version="v1",
            risk="read_only",
            timeout_seconds=15,
            input_schema={"type": "object", "additionalProperties": False},
            output_schema={"type": "object"},
            handler=get_profile,
        )
    )
    registry.register(
        ToolDefinition(
            name="diagnose_learning_gaps",
            version="v1",
            risk="read_only",
            timeout_seconds=5,
            input_schema={"type": "object", "required": ["profile", "goal"]},
            output_schema={"type": "object"},
            handler=diagnose_gaps,
        )
    )
    registry.register(
        ToolDefinition(
            name="rank_learning_actions",
            version="v1",
            risk="read_only",
            timeout_seconds=5,
            input_schema={"type": "object", "required": ["profile", "goal"]},
            output_schema={"type": "object"},
            handler=rank_actions,
        )
    )
