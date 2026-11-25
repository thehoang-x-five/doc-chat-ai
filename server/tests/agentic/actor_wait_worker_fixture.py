"""Subprocess fixture refuses serving databases and never creates a real provider."""
import asyncio
from contextlib import asynccontextmanager
import json
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID
from sqlalchemy.engine import make_url

url = os.environ["TEST_DATABASE_URL"]
assert (make_url(url).database or "").startswith("agent_review_")
os.environ["DATABASE_URL"] = url
os.environ["AI_EXECUTION_STORE_ENABLED"] = "false"
from app.services.agentic import actor_execution
from app.queue.tasks import agentic

@asynccontextmanager
async def scope(*args):
    yield

model = SimpleNamespace(generate_completion=AsyncMock(return_value=(
    json.dumps({"action": "finish", "content": "Try a short worked example."}), "fixture", "fixture-text")))
actor_execution.get_ai_provider_manager = lambda: model
agentic.user_ai_provider_scope = scope
async def main():
    result = await agentic._resume_independent_wait(UUID(sys.argv[1]), delivery_id="fresh-subprocess")
    print(json.dumps({**result, "model_calls": model.generate_completion.await_count}))
asyncio.run(main())
