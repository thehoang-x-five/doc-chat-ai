"""Bounded real-provider group turn for the unique owner of the approved huhuhu workspace.

Does not read its documents/history or copy/share any credentials. Creates its
own private workspace and uses normal user-scoped provider selection. The run,
workspace and any failed setup are retained for traceability.
"""
import argparse
import asyncio
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.db.models import Conversation, Message, MessageRole, User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from app.schemas.agents import AgentCreate, AgentGroupUpdate
from app.services.agentic.contracts import ExecutionContext, RunBudget
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.group_execution import GroupExecution
from app.services.agentic.groups import AgentGroupRepository
from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope


async def run():
    receipt = {"scope": "Real user-scoped provider and DB/runtime/finalizer; not browser E2E, source quality, load or production acceptance",
               "started_at": datetime.now(timezone.utc).isoformat(), "pass": False}
    async with AsyncSessionLocal() as db:
        spaces = list(await db.scalars(select(Workspace).where(Workspace.name.ilike("huhuhu"))))
        if len(spaces) != 1:
            return {**receipt, "error": "APPROVED_OWNER_NOT_UNIQUE"}
        user = await db.get(User, spaces[0].owner_id)
        if not user or not user.is_active:
            return {**receipt, "error": "APPROVED_OWNER_UNAVAILABLE"}
        workspace_id, conversation_id = uuid4(), uuid4()
        db.add(Workspace(id=workspace_id, owner_id=user.id, name="Agent collaboration verification 10-11"))
        await db.flush()
        db.add(WorkspaceUser(workspace_id=workspace_id, user_id=user.id, role="OWNER"))
        db.add(Conversation(id=conversation_id, workspace_id=workspace_id, created_by=user.id,
                            title="Provider verification: coordinator and planning specialist"))
        await db.commit()
        receipt.update(workspace_id=str(workspace_id), conversation_id=str(conversation_id))
        try:
            repository = AgentDefinitionRepository(db, user.id, workspace_id)
            leader = await repository.create(AgentCreate(name="Study coordinator", config={"capability": "CoordinatorAgent",
                "instructions": "For this verification, delegate one concrete plan-design task to the planning specialist before synthesizing the final answer. Keep work products concise.",
                "skill_ids": ["plan"], "max_output_tokens": 1400}))
            peer = await repository.create(AgentCreate(name="Planning specialist", config={"capability": "LearningDecisionAgent",
                "instructions": "Propose a measurable study plan, not an assessment of the learner. Keep the public contribution below 180 words. Do not request another Agent.",
                "skill_ids": ["plan"], "max_output_tokens": 1400}))
            for agent in (leader, peer):
                await repository.add_member(conversation_id, agent["id"])
            groups = AgentGroupRepository(db, user.id, workspace_id)
            await groups.save_group(conversation_id, AgentGroupUpdate(expected_revision=0, enabled=True,
                coordinator_id=leader["id"], skill_ids=["review"], memory=["This is a synthetic planning request; no assessed learner evidence was provided."], max_rounds=1))
            question = "Lập kế hoạch ôn Python trong 3 ngày, mỗi ngày 30 phút, có bài thực hành và cách tự kiểm tra. Nhóm hãy phối hợp để trả lời."
            request = Message(conversation_id=conversation_id, role=MessageRole.USER, content=question, created_by=user.id)
            db.add(request)
            await db.commit()
            context = ExecutionContext(user_id=user.id, workspace_id=workspace_id, conversation_id=conversation_id,
                request_message_id=request.id, workflow_variant="p3", group_snapshot=await groups.execution_snapshot(conversation_id))
            receipt["run_id"] = str(context.run_id)
            async with user_ai_provider_scope(db, user):
                execution = GroupExecution(db, context=context, question=question, budget=RunBudget(
                    max_steps=8, max_input_tokens=24000, max_output_tokens=5000, timeout_seconds=180, max_cost_usd=.5))
                events = [event async for event in execution.stream()]
            result = execution.result
            receipt.update(status=result.status, error=result.error_code, usage=result.usage,
                models_used=result.models_used, exchanges=result.collaboration,
                event_types=[event.event_type for event in events])
            if result.status == "completed":
                saved = await AgenticResultFinalizer(db).finalize(result=result, context=context,
                    conversation_id=conversation_id, requested_model=None)
                receipt.update(answer=saved.message.content, message_id=str(saved.message.id),
                    citations=len(saved.citations), source_constraint=saved.metadata.get("source_constraint"),
                    pass_checks={"peer_really_responded": len(result.collaboration) >= 2,
                        "two_models_calls_recorded": len(result.models_used) >= 2,
                        "one_final_answer": bool(saved.message.id), "no_fabricated_citations": not saved.citations})
                receipt["pass"] = all(receipt["pass_checks"].values())
        except Exception as exc:
            await db.rollback()
            receipt["error"] = type(exc).__name__
    receipt["finished_at"] = datetime.now(timezone.utc).isoformat()
    await async_engine.dispose()
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new receipt path")
    logging.basicConfig(level=logging.WARNING)
    receipt = asyncio.run(run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
    print(json.dumps({key: receipt.get(key) for key in ["pass", "status", "error", "run_id", "workspace_id", "models_used"]}))
    raise SystemExit(0 if receipt["pass"] else 1)


if __name__ == "__main__":
    main()
