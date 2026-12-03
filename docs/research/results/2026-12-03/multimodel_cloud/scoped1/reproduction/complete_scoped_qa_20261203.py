"""Append-only recovery of audited text QA transport failures; no model swap."""
import asyncio
from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

import multimodel_20261203 as base
from scoped_completion_rules_20261203 import transport_recovery_keys

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SCOPED = RESULTS / "multimodel_20261203_v6_scoped1"
ROOT = RESULTS / "multimodel_20261203_v6_completion2"
PARENTS = [RESULTS / "multimodel_20261203_v6", RESULTS / "multimodel_20261203_v6_recovery1", SCOPED]
MODEL = "gemini-2.5-flash"
MAX_SENDS = 12


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def selection():
    manifest = read(SCOPED / "scope_manifest.json")
    expected = {"gemini-qa:" + c["case_id"] + ":" + method
                for c in manifest["question_subsampling"]["selected_cases"] for method in ["B0", "M02"]}
    parents = PARENTS + [ROOT]
    calls = sum([base.rows(p / MODEL / "calls.jsonl") for p in parents], [])
    sends = sum([base.rows(p / "physical_sends.jsonl") for p in parents], [])
    outcomes = sum([base.rows(p / "http_outcomes.jsonl") for p in parents], [])
    recorded = {r["key"] for p in parents for r in base.rows(p / MODEL / "qa.jsonl")}
    result = transport_recovery_keys(MODEL, expected, calls, sends, outcomes, recorded)
    # This is transport recovery only. An existing row in this attempt must
    # never be replayed on relaunch, including a second 503 outcome.
    attempted = {r["key"] for r in base.rows(ROOT / MODEL / "attempts.jsonl")}
    result["selected"] = [key for key in result["selected"] if key not in attempted]
    return result


async def main():
    import httpx
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc

    if Path.cwd() != Path("/app"):
        raise RuntimeError("RUN_FROM_APP")
    ROOT.mkdir(exist_ok=True)
    with ExitStack() as stack:
        for parent in [*PARENTS, ROOT]:
            lock = stack.enter_context((parent / "runner.lock").open("a"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = read(PARENTS[0] / "locked_protocol.json")
        hashes = {str(p.relative_to("/app")): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(Path("/app/app").rglob("*.py"))}
        if hashes != original["source_hashes"]:
            raise RuntimeError("PRODUCT_SOURCE_CHANGED_NO_BASELINE_RECOVERY")
        chosen = selection()
        if len(chosen["selected"]) > 4:
            raise RuntimeError("RECOVERY_SCOPE_EXCEEDS_FOUR_AUDITED_CASES")
        if "--inspect" in sys.argv:
            print(json.dumps({**chosen, "model": MODEL, "provider_calls": 0,
                              "maximum_physical_sends": MAX_SENDS}), flush=True)
            return
        protocol = {"model": MODEL, "selection": chosen,
            "parent_scope_sha256": hashlib.sha256((SCOPED / "scope_manifest.json").read_bytes()).hexdigest(),
            "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "same_model_account_endpoint_sources_and_budget": True, "maximum_physical_sends": MAX_SENDS,
            "image_model_blocked_by_http_429": True, "quality_errors_not_automatically_replayed": True}
        if (ROOT / "job.json").exists():
            raise RuntimeError("COMPLETION_ATTEMPT_ALREADY_STARTED_NO_REPLAY")
        base.write(ROOT / "locked_protocol.json", protocol)
        base.write(ROOT / "job.json", {"pid": os.getpid(), "started_at_utc": base.stamp(),
                                      "model": MODEL, "status": "running"})
        base.ROOT = ROOT
        base.MODELS = [MODEL]
        base.choose_model(MODEL)
        base.write(ROOT / "account_preflight.json", read(SCOPED / "account_preflight.json"))
        for parent in PARENTS:
            base.CIRCUITS.update(read(parent / "circuits.json", {}))
        if base.CIRCUITS.get(MODEL):
            raise RuntimeError("PINNED_TEXT_MODEL_CIRCUIT_OPEN_NO_CALLS")
        history = [r for parent in PARENTS for r in base.rows(parent / "http_outcomes.jsonl")
                   if r.get("model") == MODEL]
        if history:
            last = history[-1]
            ended = datetime.fromisoformat(last.get("finished_at_utc", last["at_utc"]))
            elapsed = (datetime.now(timezone.utc) - ended).total_seconds()
            delay = max(180 if last.get("http_status") == 503 else 8, last.get("retry_after_seconds", 0))
            base.NEXT_SEND = time.monotonic() + max(0, delay - elapsed)
        real_existing = base.campaign.existing
        full = read(HERE / base.PLAN_NAME)["cases"]
        all_keys = {"gemini-qa:" + c["case_id"] + ":" + m for c in full for m in ["B0", "M02"]}
        allowed = set(chosen["selected"])

        def existing(name):
            result = real_existing(name)
            if name == "attempts.jsonl":
                result += [{"phase": "qa", "key": k, "excluded_by_locked_scope": True}
                           for k in all_keys - allowed]
            return result

        async def guard(client, request, **kwargs):
            if "generatecontent" in request.url.path.lower():
                if (base.campaign.CURRENT["key"] not in allowed or base.MODEL != MODEL
                        or len(base.rows(ROOT / "physical_sends.jsonl")) >= MAX_SENDS):
                    raise RuntimeError("COMPLETION_SCOPE_OR_SEND_CAP")
            return await base.guard(client, request, **kwargs)

        async def complete(messages, **kwargs):
            wait = max(0, base.NEXT_SEND - time.monotonic())
            if wait:
                base.emit("queue_cooldown", model=MODEL, seconds=round(wait, 2))
                await asyncio.sleep(wait)
            return await base.complete(messages, **kwargs)

        base.ORIGINAL_SEND = httpx.AsyncClient.send
        stack.enter_context(patch.object(httpx.AsyncClient, "send", guard))
        stack.enter_context(patch.object(cc, "CLOUDCODE_FALLBACK_URLS", cc.CLOUDCODE_FALLBACK_URLS[:1]))
        stack.enter_context(patch.object(base.campaign, "existing", existing))
        base.MANAGER = await cc.init_cloudcode_manager()
        try:
            await base.preflight()
            base.suites.complete = complete
            base.suites.mmqa_inputs = base.mmqa_inputs
            base.emit("completion_started", selected_keys=sorted(allowed), model=MODEL)
            await base.suites.qa_suite()
        finally:
            await base.MANAGER.close()
            base.emit("completion_finished", recorded=len(base.rows(ROOT / MODEL / "qa.jsonl")),
                      physical_sends=len(base.rows(ROOT / "physical_sends.jsonl")), circuits=base.CIRCUITS)


if __name__ == "__main__":
    asyncio.run(main())
