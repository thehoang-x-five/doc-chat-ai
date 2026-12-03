"""Real authenticated product routes; only the AI provider boundary is local."""
import ast
import asyncio
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import hashlib
import inspect
import json
from pathlib import Path
import secrets
import time
from unittest.mock import patch
from uuid import UUID

import mixed_campaign as campaign
import local_runtime as runtime


def load_template(model="qwen3.5:9b", cohort_id="product-local-20261202-v3"):
    protocol = json.loads((campaign.HERE / "product_protocol.json").read_text())
    protocol.update(cohort_id=cohort_id, model=model,
                    physical_sends_before_this_cohort=0, pilot_send_cap=2000)
    tasks = json.loads((campaign.HERE / "product_tasks.json").read_text())
    path = campaign.HERE / "product_template.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    # Import the archived route harness without executing its cloud-specific main.
    if not isinstance(tree.body[-1], ast.Expr):
        raise RuntimeError("PRODUCT_TEMPLATE_SHAPE_CHANGED")
    tree.body.pop()
    namespace = {"__name__": "local_product_template", "__file__": str(path),
                 "__PROTOCOL__": protocol, "__TASKS__": tasks}
    exec(compile(tree, str(path), "exec"), namespace)
    namespace["ROOT"] = campaign.OUT / "product"
    return namespace


async def run(model="qwen3.5:9b", cohort_id="product-local-20261202-v3",
              allowed_provider_hosts=(), provider_boundary="stdio Ollama bridge", selected_pairs=None):
    import httpx
    from fastapi import FastAPI
    from sqlalchemy import select, update
    from app.api.v1.chat import router as chat_router
    from app.api.v1.agents import router as agents_router
    from app.core.security import create_access_token
    from app.db.models import User, WorkspaceUser, RefreshToken
    from app.db.session import AsyncSessionLocal
    from app.services.infrastructure.ai_providers.manager import AIProviderManager

    template = load_template(model=model, cohort_id=cohort_id)
    base = template["Campaign"]
    # Cloud account metadata is not a local readiness test. Retain all actual
    # document, workspace, actor, member and runtime-limit validation below it.
    import textwrap
    tree = ast.parse(textwrap.dedent(inspect.getsource(base.preflight)))
    function = tree.body[0]
    first_db = next(i for i, node in enumerate(function.body) if isinstance(node, ast.AsyncWith))
    function.body = [node for node in function.body[:first_db] if isinstance(node, (ast.Import, ast.ImportFrom))] + function.body[first_db:]
    exec(compile(ast.fix_missing_locations(tree), "<local-only-product-preflight>", "exec"), template)

    class LocalCampaign(base):
        preflight = template["preflight"]

    runner = LocalCampaign()
    runner.phase = "preflight_pilot"
    generation_lock = asyncio.Lock()
    original_send = httpx.AsyncClient.send

    async def forbid_external(client, request, **kwargs):
        host = request.url.host or ""
        if host not in {"product.test", "localhost", "127.0.0.1", "minio", "thedocai-minio", "neo4j", "thedocai-neo4j", *allowed_provider_hosts}:
            raise RuntimeError("LOCAL_EVALUATION_EXTERNAL_HTTP_FORBIDDEN")
        return await original_send(client, request, **kwargs)

    async def completion(manager, messages, max_tokens=1536, **kwargs):
        from app.services.core.tokenizer_cache import load_encoding
        async with generation_lock:
            if runner.current is None:
                raise RuntimeError("PRODUCT_LOCAL_GENERATION_OUTSIDE_CASE")
            remaining = runner.deadline-time.monotonic()
            if remaining <= 0:
                raise TimeoutError("PRODUCT_ROOT_DEADLINE")
            estimated, images = runtime.prompt_estimate(messages, load_encoding("cl100k_base"))
            if runner.used_input+estimated > 64000 or runner.used_output+max_tokens > 10000:
                raise RuntimeError("PRODUCT_SHARED_BUDGET_PREFLIGHT")
            campaign.CURRENT["key"] = "product:" + runner.current["key"]
            current = runner.current
            start_index = len(campaign.existing("calls_started.jsonl"))
            try:
                return await runtime.complete(messages, max_tokens=max_tokens, timeout_seconds=min(600, remaining))
            finally:
                starts = campaign.existing("calls_started.jsonl")[start_index:]
                returned = {r.get("request_id"): r for r in campaign.existing("calls.jsonl")}
                for started in starts:
                    record = returned.get(started.get("request_id"), {**started, "status": "cancelled_usage_unknown"})
                    usage = record.get("usage") or {}
                    runner.used_input += usage.get("input_tokens", estimated)
                    runner.used_output += usage.get("output_tokens", max_tokens)
                    runner.state["calls"].append({"pair": current["key"], **record})
                runner.save()

    async def stream(manager, messages, **kwargs):
        # Actual generation is local. This transport sends the completed text to
        # the product stream; token-by-token UI latency is not measured here.
        content, _, _ = await completion(manager, messages, **kwargs)
        yield content

    started = time.monotonic()
    try:
        async with AsyncSessionLocal() as db:
            runner.user = await db.get(User, UUID(campaign.OWNER))
            membership = await db.scalar(select(WorkspaceUser).where(
                WorkspaceUser.user_id == UUID(campaign.OWNER), WorkspaceUser.workspace_id == template["WORKSPACE"]))
            if not runner.user or not runner.user.is_active or not membership:
                raise RuntimeError("AUTHORIZED_OWNER_REQUIRED")
            db.add(RefreshToken(id=runner.sid, user_id=runner.user.id,
                token_hash=hashlib.sha256(secrets.token_bytes(32)).hexdigest(),
                expires_at=datetime.now(timezone.utc)+timedelta(hours=2), ip_address="127.0.0.1"))
            await db.commit()
        app = FastAPI()
        app.include_router(chat_router, prefix="/api/v1")
        app.include_router(agents_router, prefix="/api/v1")
        token = create_access_token(str(runner.user.id), runner.user.role_global, str(runner.sid))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://product.test",
                headers={"Authorization": "Bearer "+token}, timeout=260) as client:
            runner.client = client
            with ExitStack() as stack:
                stack.enter_context(patch.object(httpx.AsyncClient, "send", forbid_external))
                stack.enter_context(patch.object(AIProviderManager, "generate_completion", completion))
                stack.enter_context(patch.object(AIProviderManager, "stream_chat_completion", stream))
                # Preserve the declared peer-context/message ablation.
                from app.services.agentic import actor_execution
                original_messages = actor_execution.AgentActor.messages
                original_mailbox = actor_execution.IndependentAgentExecution.mailbox
                original_team_send = actor_execution.IndependentAgentExecution.send_team_message
                def ablated():
                    return bool(runner.current and runner.current["method"] == "team_nopeer")
                def messages(actor):
                    value = original_messages(actor)
                    return template["isolate_worker_messages"](value)[0] if ablated() else value
                def mailbox(runtime_instance, actor_id):
                    return [] if ablated() else original_mailbox(runtime_instance, actor_id)
                async def send(runtime_instance, actor, action):
                    if ablated():
                        return {"success": False, "error_code": "EVALUATION_PEER_COMMUNICATION_DISABLED"}
                    return await original_team_send(runtime_instance, actor, action)
                stack.enter_context(patch.object(actor_execution.AgentActor, "messages", messages))
                stack.enter_context(patch.object(actor_execution.IndependentAgentExecution, "mailbox", mailbox))
                stack.enter_context(patch.object(actor_execution.IndependentAgentExecution, "send_team_message", send))
                await runner.preflight()
                for task_id, method in template["PROTOCOL"]["pilot_order"]:
                    key = task_id+":"+method
                    if selected_pairs is not None and key not in selected_pairs:
                        continue
                    if any(row["key"] == key for row in runner.state["cases"]):
                        continue
                    case_call_start = len(campaign.existing("calls.jsonl"))
                    try:
                        await runner.run_case(task_id, method)
                    except Exception as exc:
                        campaign.progress("product_local", key=key, error_type=type(exc).__name__)
                    campaign.progress("product_local", completed=len(runner.state["cases"]), planned=8,
                                      latest_status=runner.state["cases"][-1]["status"])
                    if any(row.get("error") and row["error"] != "LOCAL_TimeoutError"
                           for row in campaign.existing("calls.jsonl")[case_call_start:]):
                        raise ConnectionError("LOCAL_TRANSPORT_FAILURE_INSPECT_BEFORE_CONTINUING")
    finally:
        async with AsyncSessionLocal() as db:
            await db.execute(update(RefreshToken).where(RefreshToken.id == runner.sid).values(revoked_at=datetime.now(timezone.utc)))
            await db.commit()
        runner.state["provider_evaluation"] = {"wall_seconds": time.monotonic()-started,
            "real_model_inference": True, "provider_boundary": provider_boundary,
            "stream_latency_measured": False, "model": model,
            "scoring": "publication/task/budget outcomes, not independent human quality scoring"}
        runner.save()
