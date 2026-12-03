"""Sequential, pinned-model CloudCode evaluation. Never rewrite earlier cohorts."""
import argparse
import asyncio
import ast
import base64
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import io
import json
import logging
from pathlib import Path
import re
import sys
import time
from unittest.mock import patch
from uuid import UUID, uuid4

import mixed_campaign as campaign
import local_runtime as runtime
import cloud_campaign as suites

logging.disable(logging.CRITICAL)
sys.path.insert(0, str(campaign.HERE / "official"))
MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.5-flash-thinking",
          "gemini-3-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash-lite",
          "gemini-3.1-flash-image"]
ROOT = campaign.HERE / "results" / "multimodel_20261203_v6"
CAP = 12000
SEED = 20261203
MODEL = None
MANAGER = None
ACCOUNT = None
LOCK = asyncio.Lock()
NEXT_SEND = 0.0
SERVICE_STREAK = 0
CIRCUITS = {}
MODEL_503 = Counter()
CURRENT_SEND = None
PLAN_NAME = "locked_mmqa_anchor_v3_plan.json"
ORIGINAL_SEND = None


def stamp():
    return datetime.now(timezone.utc).isoformat()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    temp.replace(path)


def append(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, default=str) + "\n")


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def emit(event, **kw):
    record = {"event": event, "at_utc": stamp(), **kw}
    append(ROOT / "events.jsonl", record)
    write(ROOT / "progress.json", record)
    print(json.dumps(record, ensure_ascii=True), flush=True)


def sends():
    return sum(len(rows(path)) for path in ROOT.parent.glob("multimodel_20261203_v*/physical_sends.jsonl"))


def open_circuit(model, reason):
    CIRCUITS[model] = reason
    suites.CIRCUIT = reason
    write(ROOT / "circuits.json", CIRCUITS)
    emit("model_circuit_open", model=model, reason=reason, physical_sends=sends())


def choose_model(model):
    global MODEL
    MODEL = model
    directory = ROOT / model
    directory.mkdir(parents=True, exist_ok=True)
    campaign.OUT = directory
    campaign.MODEL["local"] = model
    suites.MODEL = model
    suites.ROOT = directory
    suites.CIRCUIT = CIRCUITS.get(model)


def mmqa_inputs():
    import public_qa_final as qa
    plan = json.loads((campaign.HERE / PLAN_NAME).read_text(encoding="utf-8"))
    # All six text-capable models have identical 140 question IDs. A failed vision
    # pilot blocks the native multimodal cohort rather than dropping its hard rows.
    if MODEL.endswith("-image"):
        plan["cases"] = [c for c in plan["cases"] if c["modality"] != "text"]
    return qa, plan, qa.hydrate(plan, campaign.DATA / "multimodalqa")


def freeze():
    ROOT.mkdir(parents=True, exist_ok=True)
    names = [Path(__file__).name, "cloud_campaign.py", "product_local.py", "product_template.py",
             "product_protocol.json", "product_tasks.json", PLAN_NAME, "locked_critic_selection.json",
             "policy_cases.json", "local_runtime.py", "local_components.py", "mechanism_checks.py"]
    protocol = {
        "schema": "multimodel-cloud-evaluation:v1", "analysis_seed": SEED,
        "simulation_seed": 20261201, "provider_seed_supported": False,
        "generation_temperature": 0, "native_actor_json_mode": True,
        "native_json_canary_criterion": "Typed finish action with nonempty content; exact readiness-word punctuation is not a QA score",
        "cpu_threads": {"OMP_NUM_THREADS": 2, "MKL_NUM_THREADS": 2, "OPENBLAS_NUM_THREADS": 2},
        "retrieval_setup": "Read-only text/image warmup before timed product cases; setup timing saved separately",
        "models": MODELS, "maximum_physical_sends_including_retries": CAP,
        "provider_endpoint": "Daily only", "provider_boundary_adapter": True,
        "production_auto_model_selection_evaluated": False,
        "model_account_fallback": False, "retry_only_http_503": True,
        "maximum_attempts_per_logical_call": 3, "model_circuit_after_consecutive_503": 5,
        "product_calls_retry": False,
        "product_retry_reason": "Do not bypass the shared root token reservation for an unknown billed error",
        "pacing_seconds": {"normal": 5, "heavy": 8, "503_streak": [12, 30, 60, 180]},
        "deadline_includes_wait_and_retries": True,
        "text_models": MODELS[:-1], "vision_model": MODELS[-1],
        "per_text_model": {"qa_direct_rag_pairs": 280, "ragtruth_critic": 150,
                           "synthetic_policy_llm": 32, "product_task_method_pairs": 8},
        "vision_qa_direct_rag_pairs": 240,
        "product": {"independent_task_families": 2, "methods": ["rag", "agent", "team", "team_nopeer"],
                    "input": 64000, "output": 10000, "tools": 8, "seconds": 240, "steps": 20,
                    "interpretation": "exploratory known-development tasks, not 20 independent tasks"},
        "qa_scoring": "Official MultiModalQA EM/F1; errors and abstentions count as zero on all planned rows",
        "critic_scoring": "RAGTruth labels; precision/recall/F1 on valid outputs AND coverage",
        "policy_scoring": "Same 32 development constraints; not learning effectiveness",
        "simulation": "600 synthetic learners, 24000 events, no human participants",
        "learner_sakt": "Reference frozen learner-split benchmark; unaffected model not retrained",
        "end_to_end": "Existing authenticated learner integration software tests, not human learning gain",
        "source_hashes": {str(p.relative_to("/app")): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted(Path("/app/app").rglob("*.py"))},
        "input_and_code_hashes": {name: hashlib.sha256((campaign.HERE / name).read_bytes()).hexdigest() for name in names}}
    path = ROOT / "locked_protocol.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8")) != protocol:
        raise RuntimeError("FROZEN_CAMPAIGN_CHANGED_NEW_REVISION_REQUIRED")
    if not path.exists():
        write(path, protocol)
    for name in names:
        destination = ROOT / "reproduction" / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            destination.write_bytes((campaign.HERE / name).read_bytes())


def safe_code(value):
    return value if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", value) else None


def error_info(response):
    info = {"http_status": response.status_code}
    try:
        error = response.json().get("error", {})
        info["upstream_status"] = safe_code(error.get("status"))
        details = error.get("details", [])
        info["reason_codes"] = [code for d in details if isinstance(d, dict) and (code := safe_code(d.get("reason")))]
        for detail in details:
            delay = detail.get("retryDelay", "") if isinstance(detail, dict) else ""
            if re.fullmatch(r"\d+(?:\.\d+)?s", delay):
                info["retry_after_seconds"] = float(delay[:-1])
    except (ValueError, AttributeError, TypeError):
        pass
    header = response.headers.get("retry-after", "")
    if re.fullmatch(r"\d+(?:\.\d+)?", header):
        info["retry_after_seconds"] = max(info.get("retry_after_seconds", 0), float(header))
    return info


async def guard(client, request, **kwargs):
    global CURRENT_SEND, NEXT_SEND, SERVICE_STREAK
    host = request.url.host
    generation = "generatecontent" in request.url.path.lower()
    allowed = {"daily-cloudcode-pa.googleapis.com", "cloudcode-pa.googleapis.com", "oauth2.googleapis.com",
               "product.test", "localhost", "127.0.0.1", "minio", "thedocai-minio", "neo4j", "thedocai-neo4j"}
    if host not in allowed:
        raise RuntimeError("EVALUATION_EXTERNAL_HOST_FORBIDDEN")
    if not generation:
        return await ORIGINAL_SEND(client, request, **kwargs)
    if CURRENT_SEND is None or CURRENT_SEND.get("sent"):
        raise RuntimeError("UNTRACKED_OR_IMPLICIT_GENERATION_RETRY")
    body = json.loads(request.content)
    if host != "daily-cloudcode-pa.googleapis.com" or body.get("model") != MODEL:
        raise RuntimeError("MODEL_OR_ENDPOINT_CHANGED")
    if sends() >= CAP:
        raise RuntimeError("CAMPAIGN_SEND_CAP")
    CURRENT_SEND["sent"] = True
    row = {"physical_id": str(uuid4()), "logical_id": CURRENT_SEND["logical_id"],
           "attempt": CURRENT_SEND["attempt"], "key": campaign.CURRENT["key"], "model": MODEL,
           "at_utc": stamp(), "request_sha256": hashlib.sha256(request.content).hexdigest(),
           "payload_sha256": campaign.digest(body.get("request", {})), "endpoint": "Daily",
           "response_mime_type": body.get("request", {}).get("generationConfig", {}).get("responseMimeType")}
    append(ROOT / "physical_sends.jsonl", row)
    started = time.monotonic()
    try:
        response = await ORIGINAL_SEND(client, request, **kwargs)
        info = error_info(response)
        if response.status_code == 200:
            try:
                payload = response.json()
                usage = payload.get("response", payload).get("usageMetadata", {})
                info["usage_counters"] = {k: v for k, v in usage.items()
                    if k in {"promptTokenCount", "candidatesTokenCount", "thoughtsTokenCount", "totalTokenCount"}
                    and type(v) is int and v >= 0}
            except (ValueError, AttributeError, TypeError):
                pass
        CURRENT_SEND.update(info)
        if response.status_code == 503:
            SERVICE_STREAK += 1
            MODEL_503[MODEL] += 1
            delay = [12, 30, 60, 180][min(3, SERVICE_STREAK - 1)]
            NEXT_SEND = time.monotonic() + max(delay, info.get("retry_after_seconds", 0))
            if MODEL_503[MODEL] >= 5:
                open_circuit(MODEL, "PERSISTENT_HTTP_503_NOT_QUOTA")
        else:
            SERVICE_STREAK = 0
            MODEL_503[MODEL] = 0
            NEXT_SEND = time.monotonic() + max(CURRENT_SEND["spacing"], info.get("retry_after_seconds", 0))
        if response.status_code in (429, 401, 403):
            open_circuit(MODEL, "HTTP_" + str(response.status_code))
        append(ROOT / "http_outcomes.jsonl", {**row, **info, "finished_at_utc": stamp(), "wall_seconds": time.monotonic() - started})
        return response
    except BaseException as exc:
        NEXT_SEND = max(NEXT_SEND, time.monotonic() + CURRENT_SEND["spacing"])
        append(ROOT / "http_outcomes.jsonl", {**row, "transport_error_type": type(exc).__name__,
                                              "wall_seconds": time.monotonic() - started})
        raise


async def complete(messages, max_tokens=1536, timeout_seconds=180, **kwargs):
    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope
    from app.services.infrastructure.ai_providers.manager import record_generation_usage, current_model_used
    from app.services.core.tokenizer_cache import load_encoding
    global CURRENT_SEND
    deadline = time.monotonic() + min(180, timeout_seconds or 180)
    logical_id = str(uuid4())
    encoder = load_encoding("cl100k_base")
    estimated, images = runtime.prompt_estimate(messages, encoder)
    if max_tokens <= 0 or estimated + max_tokens > 64000:
        raise RuntimeError("UNSENT_CALL_CONTEXT_BUDGET")
    started = time.monotonic()
    record = {"key": campaign.CURRENT["key"], "request_id": logical_id, "model": MODEL, "provider": "cloudcode",
              "request_sha256": campaign.digest(messages), "max_tokens": max_tokens,
              "estimated_input_tokens": estimated, "image_count": images}
    campaign.append("calls_started.jsonl", record)
    attempts_made = 0
    maximum_attempts = 1 if campaign.CURRENT["key"].startswith("product:") else 3
    try:
        async with LOCK:
            for attempt in range(1, maximum_attempts + 1):
                if CIRCUITS.get(MODEL):
                    raise RuntimeError(CIRCUITS[MODEL])
                if sends() >= CAP:
                    raise RuntimeError("CAMPAIGN_SEND_CAP")
                wait = max(0, NEXT_SEND - time.monotonic())
                if time.monotonic() + wait + 1 >= deadline:
                    raise TimeoutError("UNSENT_BACKOFF_EXCEEDS_ORIGINAL_DEADLINE")
                if wait:
                    await asyncio.sleep(wait)
                CURRENT_SEND = {"logical_id": logical_id, "attempt": attempt,
                                "spacing": 8 if images or estimated >= 4000 else 5}
                attempts_made = attempt
                async with AsyncSessionLocal() as db:
                    user = await db.get(User, UUID(campaign.OWNER))
                    async with user_ai_provider_scope(db, user):
                        # Check current authorization on every call. Pin this account;
                        # never rotate to hide a quota error in a paired experiment.
                        authorized = [a for a in MANAGER._accounts_for_request() if a.id == ACCOUNT.id and a.is_available]
                        if not authorized:
                            raise RuntimeError("PINNED_ACCOUNT_NO_LONGER_AUTHORIZED")
                        token = await asyncio.wait_for(MANAGER._ensure_fresh_token(ACCOUNT),
                            timeout=max(.1, deadline - time.monotonic()))
                        result = await asyncio.wait_for(MANAGER._client.generate_content(access_token=token, model=MODEL,
                                messages=messages, system_prompt=None, max_tokens=max_tokens,
                                temperature=0, project_id=ACCOUNT.token.project_id),
                            timeout=max(.1, deadline - time.monotonic()))
                status = CURRENT_SEND.get("http_status")
                if status == 503 and attempt < maximum_attempts and not CIRCUITS.get(MODEL):
                    continue
                if not result.success or status != 200:
                    raise RuntimeError("HTTP_" + str(status) if status else "TRANSPORT_OR_PAYLOAD_FAILURE")
                if result.model != MODEL:
                    raise RuntimeError("RESPONSE_MODEL_MISMATCH")
                usage = {"input_tokens": result.prompt_tokens if result.prompt_tokens is not None else estimated,
                         "output_tokens": result.completion_tokens if result.completion_tokens is not None else len(encoder.encode(result.content or "", disallowed_special=()))}
                retry_input_unknown = estimated * (attempt - 1)
                usage["input_tokens"] += retry_input_unknown
                record_generation_usage(**usage)
                current_model_used.set(MODEL)
                campaign.append("calls.jsonl", {**record, "usage": usage,
                    "usage_source": "provider_plus_unknown_retry_input_estimate" if retry_input_unknown else "provider" if result.prompt_tokens is not None and result.completion_tokens is not None else "estimate",
                    "retry_input_tokens_unknown_estimate": retry_input_unknown,
                    "physical_attempts": attempt, "wall_seconds": time.monotonic() - started})
                return result.content or "", "cloudcode", MODEL
            raise RuntimeError("EXHAUSTED_BOUNDED_503_ATTEMPTS")
    except BaseException as exc:
        physical_attempts = sum(r['logical_id'] == logical_id for r in rows(ROOT / 'physical_sends.jsonl'))
        code = str(exc) if isinstance(exc, RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}', str(exc)) else type(exc).__name__
        campaign.append("calls.jsonl", {**record, "usage": None, "error": code,
                    "physical_attempts": physical_attempts, "wall_seconds": time.monotonic() - started,
                    "outcome_unknown_not_replayed": isinstance(exc, (TimeoutError, asyncio.CancelledError))})
        raise
    finally:
        CURRENT_SEND = None


async def pilot():
    import public_qa_final as qa
    from PIL import Image, ImageDraw
    path = campaign.OUT / "pilot.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    earlier = ROOT.parent / "multimodel_20261203_v4" / MODEL / "pilot.json"
    if earlier.exists():
        receipt = json.loads(earlier.read_text(encoding="utf-8"))
        if receipt.get('text') and receipt.get('vision'):
            receipt['capability_receipt_reused_from'] = 'multimodel_20261203_v4'
            receipt['new_api_calls'] = 0
            if not MODEL.endswith('-image'):
                receipt['native_actor_json'] = await actor_json_canary()
                receipt['new_api_calls'] = 1
            write(path, receipt)
            return receipt
    result = {"model": MODEL, "type": "synthetic_capability_canary_not_benchmark", "text": False, "vision": False}
    for modality in ("text", "vision"):
        if CIRCUITS.get(MODEL):
            break
        campaign.CURRENT["key"] = "pilot:" + modality
        instructions = ('Return ONLY this JSON shape, no Markdown: '
            '{"answers":["answer as a string"],"citations":"[1]"}. '
            'Every answer including a number MUST be a quoted JSON string. '
            'Use source 1; put citation markers only in citations. ')
        if modality == "text":
            content = instructions + 'Source 1: The launch code is ZEBRA42. Question: What is the launch code?'
            expected = "ZEBRA42"
        else:
            image = Image.new("RGB", (320, 120), "white")
            draw = ImageDraw.Draw(image)
            for x, color in [(20, "red"), (100, "green"), (180, "red")]:
                draw.rectangle((x, 30, x + 50, 85), fill=color)
            binary = io.BytesIO()
            image.save(binary, format="PNG")
            (ROOT / "pilot_shapes.png").write_bytes(binary.getvalue())
            content = [{"type": "text", "text": instructions + 'Source 1 is the attached image. How many RED rectangles are visible?'},
                       {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(binary.getvalue()).decode()}}]
            expected = "2"
        try:
            raw, _, _ = await complete([{"role": "system", "content": qa.SYSTEM},
                                       {"role": "user", "content": content}], max_tokens=1024)
            result[modality + "_visible_response"] = raw
            answers, citations = qa.parse_answer(raw, 1)
            result[modality] = answers == [expected] and bool(citations)
        except Exception as exc:
            result[modality + "_error"] = type(exc).__name__ if not isinstance(exc, RuntimeError) else str(exc)
        write(path, result)
        emit("pilot_result", model=MODEL, modality=modality, passed=result[modality], physical_sends=sends())
    write(path, result)
    return result


async def actor_json_canary():
    from app.services.agentic.actor_execution import parse_action
    campaign.CURRENT['key'] = 'pilot:native_actor_json'
    inbox = {'task': 'Return the finish action with content exactly Ready.',
        'action_schema': {'type': 'object', 'properties': {'action': {'const': 'finish'}, 'content': {'type': 'string'}},
                          'required': ['action', 'content'], 'additionalProperties': False},
        'response_protocol': {'version': 'actor-action-json:v4'}}
    try:
        text, _, _ = await complete([{'role': 'system', 'content': 'Return ONE JSON action matching action_schema.'},
                                    {'role': 'user', 'content': json.dumps(inbox)}], max_tokens=1024)
        action = parse_action(text)
        success = action.action == 'finish' and bool(action.content.strip())
        emit('native_json_canary', model=MODEL, passed=success, physical_sends=sends(),
             visible_response=text, literal_ready_match=action.content == 'Ready')
        return success
    except Exception as exc:
        emit('native_json_canary', model=MODEL, passed=False, error_type=type(exc).__name__)
        return False


async def warmup():
    from sqlalchemy import select, text
    from app.db.models import Document, WorkspaceUser
    from app.db.session import AsyncSessionLocal
    from app.services.search.hybrid_retriever_service import HybridRetriever
    destination = ROOT / 'retrieval_warmup.json'
    protocol = json.loads((campaign.HERE / 'product_protocol.json').read_text(encoding='utf-8'))
    workspace = UUID(protocol['workspace_id'])
    started = time.monotonic()
    records = []
    async with AsyncSessionLocal() as db:
        await db.execute(text('SET TRANSACTION READ ONLY'))
        membership = await db.scalar(select(WorkspaceUser).where(WorkspaceUser.workspace_id == workspace,
                                                             WorkspaceUser.user_id == UUID(campaign.OWNER)))
        if membership is None:
            raise RuntimeError('WARMUP_WORKSPACE_AUTHORIZATION_REQUIRED')
        identifiers = list(await db.scalars(select(Document.id).where(Document.workspace_id == workspace,
                                                Document.title.in_(protocol['sources']))))
        for query, modality in [('Current borrowing limit and loan duration', None),
                                ('Inspect the librarian screen image and button state', 'image')]:
            result = await HybridRetriever(db).retrieve(query, workspace, document_ids=identifiers, top_k=3,
                use_graph=False, use_hyde=False, use_rerank=False, required_modality=modality)
            records.append({'modality': modality, 'count': len(result),
                            'selected_scope_only': all(r.document_id in identifiers for r in result)})
        await db.rollback()
    write(destination, {'type': 'read_only_setup_not_scored_benchmark', 'cloud_calls': 0,
                        'wall_seconds': time.monotonic() - started, 'checks': records})
    emit('retrieval_warmup_finished', wall_seconds=round(time.monotonic() - started, 2))


async def preflight():
    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope
    global ACCOUNT
    async with AsyncSessionLocal() as db:
        user = await db.get(User, UUID(campaign.OWNER))
        if not user:
            raise RuntimeError("AUTHORIZED_OWNER_MISSING")
        async with user_ai_provider_scope(db, user):
            accounts = [a for a in MANAGER._accounts_for_request() if a.is_available]
            if not accounts:
                raise RuntimeError("NO_AUTHORIZED_AVAILABLE_ACCOUNT")
            preflight_path = ROOT / 'account_preflight.json'
            previous = json.loads(preflight_path.read_text(encoding='utf-8')) if preflight_path.exists() else {}
            pinned_hash = previous.get('pinned_account_sha256')
            if pinned_hash:
                accounts = [a for a in accounts if hashlib.sha256(str(a.id).encode()).hexdigest() == pinned_hash]
                if not accounts:
                    raise RuntimeError('PINNED_ACCOUNT_UNAVAILABLE_NO_IMPLICIT_ROTATION')
            ACCOUNT = max(accounts, key=lambda a: sum(q.effective_percentage for q in a.quotas.values()) / max(1, len(a.quotas)))
            token = await asyncio.wait_for(MANAGER._ensure_fresh_token(ACCOUNT), 30)
            catalog = await asyncio.wait_for(MANAGER._client._post_auxiliary(token, "fetchAvailableModels",
                {"project": ACCOUNT.token.project_id} if ACCOUNT.token.project_id else {}), 30)
            models = catalog.get("models", {})
            enabled = [m for m in MODELS if isinstance(models.get(m), dict) and models[m].get("disabled") is not True]
            write(ROOT / "account_preflight.json", {"at_utc": stamp(), "authorized_accounts": len(accounts),
                "pinned_account_identifier_not_exported": True, "requested_enabled_models": enabled,
                "pinned_account_sha256": hashlib.sha256(str(ACCOUNT.id).encode()).hexdigest(),
                "account_rotation": False, "availability_not_guaranteed_by_quota_metadata": True})
            for model in MODELS:
                if model not in enabled:
                    open_circuit(model, "MODEL_NOT_ENABLED_IN_FRESH_CATALOG")


def offline():
    import local_components
    output = ROOT / "offline"
    output.mkdir(exist_ok=True)
    campaign.OUT = output
    if not (output / "synthetic_learner" / "summary.json").exists():
        local_components.offline()
    # Execute the existing seeded check with a new output path, not its historical
    # hardcoded output directory. The algorithm and seed remain unchanged.
    budget_source = (campaign.HERE / "mechanism_checks.py").read_text(encoding="utf-8")
    tree = ast.parse(budget_source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ROOT" for t in node.targets):
            node.value = ast.Call(func=ast.Name(id="Path", ctx=ast.Load()), args=[ast.Constant(str(output))], keywords=[])
    exec(compile(ast.fix_missing_locations(tree), "<same-budget-check-new-output>", "exec"), {"__name__": "budget_replay"})
    write(output / "scope.json", {"simulation_not_human_study": True, "cloud_calls": 0,
        "budget_checks_are_software_tests_not_team_quality": True,
        "sakt_unchanged_reference": "../offline_20261202/sakt or original learner-split evidence; do not invent a new run"})
    emit("offline_finished", synthetic_events=24000, software_budget_cases=500)


def summarize():
    import public_qa_final as qa
    scorer = qa.load_scorer(campaign.HERE / "official")
    table = []
    for model in MODELS:
        directory = ROOT / model
        qa_rows = rows(directory / "qa.jsonl")
        for configuration in ("B0", "M02"):
            subset = [r for r in qa_rows if r["configuration"] == configuration]
            planned = 120 if model.endswith("-image") else 140
            em = f1 = 0.0
            for row in subset:
                if row["status"] != "answered" or not row.get("answers"):
                    continue
                # Gold is one complete list of acceptable answer spans, not a
                # separate alternative annotation per individual span.
                em += scorer.list_em(row["answers"], row["gold_answers"])
                f1 += scorer.list_f1(row["answers"], row["gold_answers"])
            table.append({"model": model, "group": "qa", "method": configuration, "planned": planned,
                          "attempted": len(subset), "valid": sum(r["status"] in ("answered", "abstained") for r in subset),
                          "em_all_planned": em / planned if len(subset) == planned else None,
                          "f1_all_planned": f1 / planned if len(subset) == planned else None,
                          "scores_pending_full_coverage": len(subset) != planned,
                          "not_attempted": planned - len(subset), "circuit": CIRCUITS.get(model)})
        critic = rows(directory / "critic.jsonl")
        valid = [r for r in critic if r["status"] == "valid"]
        tp = sum(r["expected_hallucination"] and r["predicted_hallucination"] for r in valid)
        fp = sum(not r["expected_hallucination"] and r["predicted_hallucination"] for r in valid)
        fn = sum(r["expected_hallucination"] and not r["predicted_hallucination"] for r in valid)
        if not model.endswith("-image"):
            table.append({"model": model, "group": "critic", "planned": 150, "attempted": len(critic), "valid": len(valid),
                          "precision_valid": tp / (tp + fp) if tp + fp else None,
                          "recall_valid": tp / (tp + fn) if tp + fn else None, "tp": tp, "fp": fp, "fn": fn})
            policy = rows(directory / "policy.jsonl")
            table.append({"model": model, "group": "policy_synthetic", "planned": 32, "attempted": len(policy),
                          "valid": sum(r["status"] == "valid" for r in policy), "passed_all_planned": sum(r.get("passed", False) for r in policy) / 32})
            state = directory / "product" / "state.json"
            product = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
            table.append({"model": model, "group": "product_exploratory", "planned": 8,
                          "attempted": len(product.get("cases", [])),
                          "statuses": dict(Counter(r.get("status") for r in product.get("cases", [])))})
    write(ROOT / "summary.json", {"at_utc": stamp(), "physical_sends": sends(), "maximum_sends": CAP,
        "status": "inspect_coverage_and_quality_not_automatic_pass", "circuits": CIRCUITS, "statistics": table})


async def main():
    import fcntl
    import httpx
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
    global MANAGER, ORIGINAL_SEND
    args = argparse.ArgumentParser()
    args.add_argument("phase", choices=["pilot", "full", "offline", "summary"])
    phase = args.parse_args().phase
    if Path.cwd() != Path("/app"):
        raise RuntimeError("RUN_FROM_APP_TO_KEEP_RELATIVE_AUTHORIZED_STORAGE_SCOPE")
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "runner.lock").open("a") as file:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        freeze()
        if phase == "summary":
            summarize()
            return
        if phase == "offline":
            offline()
            return
        CIRCUITS.update(json.loads((ROOT / "circuits.json").read_text(encoding="utf-8")) if (ROOT / "circuits.json").exists() else {})
        ORIGINAL_SEND = httpx.AsyncClient.send
        with ExitStack() as stack:
            stack.enter_context(patch.object(httpx.AsyncClient, "send", guard))
            stack.enter_context(patch.object(cc, "CLOUDCODE_FALLBACK_URLS", cc.CLOUDCODE_FALLBACK_URLS[:1]))
            MANAGER = await cc.init_cloudcode_manager()
            try:
                await preflight()
                suites.complete = complete
                suites.mmqa_inputs = mmqa_inputs
                runtime.complete = complete
                campaign.local = complete
                pilots = {}
                for model in MODELS:
                    choose_model(model)
                    pilots[model] = await pilot()
                if phase == "pilot":
                    return
                offline()
                await warmup()
                # Interleave phases across models so one long cohort cannot starve
                # all the other model controls. Calls remain globally sequential.
                for phase_name in ("product", "policy", "critic", "qa"):
                    for model in MODELS:
                        choose_model(model)
                        capability = pilots[model]
                        if CIRCUITS.get(model) or not capability.get("text"):
                            continue
                        if model.endswith("-image") and phase_name != "qa":
                            continue
                        if phase_name in ("product", "qa") and not capability.get("vision"):
                            emit("phase_blocked", model=model, phase=phase_name, reason="NATIVE_VISION_CANARY_NOT_PASSED_NO_QUESTION_DROPPING")
                            continue
                        if phase_name == 'product' and not capability.get('native_actor_json'):
                            emit('phase_blocked', model=model, phase=phase_name, reason='NATIVE_JSON_CANARY_NOT_PASSED')
                            continue
                        emit("phase_started", model=model, phase=phase_name, physical_sends=sends())
                        try:
                            if phase_name == "product":
                                import product_local
                                await product_local.run(model=model, cohort_id="multimodel-20261203-v6-" + model,
                                    allowed_provider_hosts={"daily-cloudcode-pa.googleapis.com", "cloudcode-pa.googleapis.com", "oauth2.googleapis.com"},
                                    provider_boundary="pinned raw CloudCode model ID; actual product routes, not production Auto chooser")
                            else:
                                await getattr(suites, phase_name + "_suite")()
                        except Exception as exc:
                            append(ROOT / "phase_errors.jsonl", {"model": model, "phase": phase_name, "error_type": type(exc).__name__})
                            emit("phase_interrupted", model=model, phase=phase_name, error_type=type(exc).__name__)
                        summarize()
                        if sends() >= CAP:
                            return
            finally:
                await MANAGER.close()
                summarize()
                emit("runner_finished", physical_sends=sends(), circuits=CIRCUITS,
                     instruction="Check attempted/planned and scores; unfinished or wrong outputs are not passes")


if __name__ == "__main__":
    asyncio.run(main())
