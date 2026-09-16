import hashlib
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import delete

from app.api.deps import get_current_user, get_db
from app.api.v1.agent_runs import router
from app.db.models import AgentRun
from app.services.agentic.contracts import (
    AgentStepPlan,
    ExecutionContext,
    RunBudget,
    RunProvenance,
)
from app.services.agentic.persistence import AgentRunRepository


def _provenance() -> RunProvenance:
    digest = hashlib.sha256(b"api-test").hexdigest()
    return RunProvenance(
        agent_versions={"coordinator": "test"},
        prompt_versions={"draft": "test"},
        prompt_hashes={"draft": digest},
        tool_versions={"search": "v1"},
        policy_version="test",
        retrieval_config_version="test",
        retrieval_config_hash=digest,
        code_commit_sha="test",
    )


@pytest.mark.asyncio
async def test_agent_run_trace_api_enforces_acl_and_event_cursor(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
    )
    plan = [
        AgentStepPlan(
            step_key="collect",
            sequence=1,
            agent="MultimodalEvidenceAgent",
            objective="Collect evidence.",
        )
    ]
    repository = AgentRunRepository(db_session)
    try:
        await repository.create_run(
            context=context,
            goal="API trace test",
            plan=plan,
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="api-trace",
        )
        await repository.start_step(context.run_id, plan[0])

        app = FastAPI()
        app.include_router(router)

        async def database():
            yield db_session

        app.dependency_overrides[get_db] = database
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            run_response = await client.get(f"/agent-runs/{context.run_id}")
            assert run_response.status_code == 200
            assert run_response.json()["provenance"]["code_commit_sha"] == "test"

            steps_response = await client.get(f"/agent-runs/{context.run_id}/steps")
            assert steps_response.status_code == 200
            assert [item["step_key"] for item in steps_response.json()] == ["collect"]

            first_page = await client.get(
                f"/agent-runs/{context.run_id}/events",
                params={"after_sequence": 0, "limit": 1},
            )
            assert first_page.status_code == 200
            assert first_page.json()["next_sequence"] == 1
            second_page = await client.get(
                f"/agent-runs/{context.run_id}/events",
                params={"after_sequence": 1},
            )
            assert [item["sequence"] for item in second_page.json()["items"]] == [2]

            app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uuid4())
            denied = await client.get(f"/agent-runs/{context.run_id}")
            assert denied.status_code == 404
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()
