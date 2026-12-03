"""Resume untouched vision pairs under a separately authorized cumulative cap."""
import asyncio
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
AUTH_NAME = "vision_authorization_20261202.json"


def validate_authorization(value):
    if (value.get("provider") != "cloudcode"
            or value.get("model") != "gemini-3.8-flash-tiered"
            or type(value.get("generation_call_cap")) is not int
            or value["generation_call_cap"] != 240
            or value.get("retry") is not False
            or value.get("model_fallback") is not False
            or value.get("endpoint_fallback_for_new_calls") is not False
            or value.get("includes_previous_vision_calls") is not True):
        raise RuntimeError("VISION_AUTHORIZATION_MISMATCH")
    return value


def validate_ledger(cases, calls, attempts, results):
    selected = [case for case in cases if case["modality"] != "text"]
    allowed = {"vision:" + case["case_id"] + ":" + config
               for case in selected for config in ("B0", "M02")}
    if len(selected) != 120 or len(allowed) != 240:
        raise RuntimeError("VISION_SELECTION_MISMATCH")
    calls = [row for row in calls if row.get("provider") == "cloudcode"]
    attempts = [row for row in attempts if row.get("phase") == "vision_qa.jsonl"]
    for rows in (calls, attempts, results):
        keys = [row["key"] for row in rows]
        if len(keys) != len(set(keys)):
            raise RuntimeError("VISION_DUPLICATE_LEDGER_KEY")
        if not set(keys) <= allowed:
            raise RuntimeError("VISION_FOREIGN_LEDGER_KEY")
    attempted = {row["key"] for row in attempts}
    if not {row["key"] for row in calls + results} <= attempted:
        raise RuntimeError("VISION_ORPHAN_LEDGER_ENTRY")
    return {"planned_pairs": 240, "prior_started_calls": len(calls),
            "prior_attempted_pairs": len(attempts), "prior_results": len(results),
            "untouched_pairs": len(allowed - attempted)}


def require_capacity(used, cap):
    if used >= cap:
        raise RuntimeError("VISION_CAP_EXHAUSTED")


def safe_error(error):
    text = str(error or "").lower()
    status = re.search(r"\b(429|401|403|503|502|504|404)\b", text)
    if status:
        return "CLOUDCODE_" + status.group(1)
    if any(token in text for token in ("quota", "rate limit", "rate_limit", "resource_exhausted")):
        return "CLOUDCODE_429"
    if any(token in text for token in ("unauthorized", "unauthenticated", "invalid_grant")):
        return "CLOUDCODE_401"
    return "CLOUDCODE_UNAVAILABLE"


async def main():
    import fcntl
    import mixed_campaign as campaign
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
    from app.db.session import AsyncSessionLocal
    from app.db.models import User
    from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope
    from uuid import UUID

    authorization = validate_authorization(json.loads((HERE / AUTH_NAME).read_text(encoding="utf-8")))
    # Process-scoped lock prevents two copies of this continuation sharing a cap.
    with (campaign.OUT / "vision_authorized.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = json.loads((HERE / "locked_mmqa_plan.json").read_text(encoding="utf-8"))
        initial = validate_ledger(plan["cases"], campaign.existing("calls_started.jsonl"),
                                  campaign.existing("attempts.jsonl"), campaign.existing("vision_qa.jsonl"))
        receipt = {"at_utc": datetime.now(timezone.utc).isoformat(), "authorization": authorization,
                   "initial_ledger": initial, "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   "plan_sha256": hashlib.sha256((HERE / "locked_mmqa_plan.json").read_bytes()).hexdigest(),
                   "historical_inputs_and_results_unchanged": True,
                   "prior_endpoint_attempts": "Not independently counted by the previous runner",
                   "new_generation_endpoints_per_call": 1}
        campaign.append("vision_authorization_receipts.jsonl", receipt)

        async def vision(messages, max_tokens=768):
            used = sum(row.get("provider") == "cloudcode" for row in campaign.existing("calls_started.jsonl"))
            require_capacity(used, authorization["generation_call_cap"])
            await cc.init_cloudcode_manager()
            manager = cc.get_cloudcode_manager()
            endpoints = tuple(cc.CLOUDCODE_FALLBACK_URLS)
            if not endpoints:
                raise RuntimeError("VISION_ENDPOINT_MISSING")
            campaign.append("calls_started.jsonl", {"key": campaign.CURRENT["key"], "provider": "cloudcode",
                "model": authorization["model"], "request_sha256": campaign.digest(messages),
                "max_tokens": max_tokens, "authorization": AUTH_NAME, "endpoint_attempt_limit": 1})
            async with AsyncSessionLocal() as db:
                user = await db.get(User, UUID(campaign.OWNER))
                async with user_ai_provider_scope(db, user):
                    # Evaluation-process only: serving API and workers are untouched.
                    with patch.object(cc, "CLOUDCODE_FALLBACK_URLS", (endpoints[0],)):
                        result = await manager.generate(messages=messages, model=authorization["model"],
                            max_tokens=max_tokens, temperature=0, max_retries=1, auto_fallback=False)
            campaign.append("calls.jsonl", {"key": campaign.CURRENT["key"], "provider": "cloudcode",
                "model": result.model, "success": result.success, "input_tokens": result.prompt_tokens,
                "output_tokens": result.completion_tokens})
            if not result.success:
                raise RuntimeError(safe_error(result.error))
            if result.model != authorization["model"]:
                raise RuntimeError("CLOUDCODE_MODEL_MISMATCH")
            return result.content, {"input_tokens": result.prompt_tokens, "output_tokens": result.completion_tokens}

        campaign.vision = vision
        await campaign.run_qa("vision")
        campaign.progress("vision_authorized", status="phase_finished_inspect_coverage")


if __name__ == "__main__":
    asyncio.run(main())
