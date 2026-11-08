"""Read-only resource/config/worker inventory; never export secrets or run jobs."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import shutil
import subprocess
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import psutil

from app.core.config import settings
from app.db.session import async_engine
from app.queue.celery_app import celery_app
from app.services.memori.extraction import embed_texts_sync
from evaluation.product_acceptance_round import write_json
from evaluation.runner import _source_fingerprint


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    result = {"scope": "Read-only live resource/config/worker inspection. One local embedding of a synthetic sentence, no provider generation, OCR processing, scanner certification, restart, fault injection or load claim.", "checks": [], "errors": []}
    def check(name, passed, cases):
        result["checks"].append({"name": name, "passed": bool(passed), "case_ids": cases})
        print(name, "PASS" if passed else "FAIL", flush=True)
    fields = ("APP_ENV", "EMBEDDING_MODEL", "EMBEDDING_PROVIDER", "EMBEDDING_DIMENSION", "MAX_FILE_SIZE", "MALWARE_SCAN_MODE",
        "RAG_ORCHESTRATION_MODE", "AGENTIC_MAX_STEPS", "AGENTIC_MAX_REPLANS", "AGENTIC_MAX_TOOL_CALLS", "AGENTIC_MAX_INPUT_TOKENS",
        "AGENTIC_MAX_OUTPUT_TOKENS", "AGENTIC_TIMEOUT_SECONDS", "AGENTIC_STALE_RUN_SECONDS", "AGENTIC_RECONCILE_INTERVAL_SECONDS",
        "AGENTIC_OUTBOX_DISPATCH_INTERVAL_SECONDS", "CHAT_RAG_RETRIEVAL_TIMEOUT_SECONDS", "CHAT_RAG_ORCHESTRATION_TIMEOUT_SECONDS",
        "CHAT_LLM_FIRST_TOKEN_TIMEOUT_SECONDS", "CHAT_LLM_STREAM_IDLE_TIMEOUT_SECONDS", "CLAMAV_TIMEOUT_SECONDS")
    result["config"] = {name: getattr(settings, name) for name in fields}
    result["feature_flags"] = {name: getattr(settings, name) for name, field in type(settings).model_fields.items()
        if name.startswith(("ENABLE_", "AGENTIC_")) and isinstance(getattr(settings, name), bool)}
    result["resources"] = {"cpu_logical": psutil.cpu_count(), "ram": dict(psutil.virtual_memory()._asdict()),
        "app_disk": dict(shutil.disk_usage("/app")._asdict()), "process_rss_bytes": psutil.Process().memory_info().rss}
    result["package_versions"] = {}
    for package in ("torch", "sentence-transformers", "transformers", "paddleocr", "paddlepaddle", "docling", "faster-whisper", "asyncpg", "celery"):
        try:
            result["package_versions"][package] = version(package)
        except PackageNotFoundError:
            result["package_versions"][package] = None
    for binary, arguments in (("ffmpeg", ["-version"]), ("ffprobe", ["-version"]), ("tesseract", ["--list-langs"])):
        process = await asyncio.to_thread(subprocess.run, [binary, *arguments], capture_output=True, text=True, timeout=20)
        result[binary] = {"exit_code": process.returncode, "output_lines": (process.stdout + process.stderr).splitlines()[:12]}
        check(binary + "_available", process.returncode == 0, ["ENV-07"])
    cache = Path("/root/.cache/huggingface/hub")
    result["model_cache"] = [{"model_directory": item.name,
        "snapshots": [path.name for path in (item / "snapshots").iterdir()] if (item / "snapshots").is_dir() else []}
        for item in cache.iterdir() if item.is_dir() and item.name.startswith("models--")] if cache.is_dir() else []
    check("resources_and_local_model_cache_present", bool(result["model_cache"]) and result["resources"]["cpu_logical"] > 0
        and result["resources"]["ram"]["available"] > 0 and result["resources"]["app_disk"]["free"] > 0, ["ENV-07"])
    if settings.EMBEDDING_PROVIDER != "sentence-transformers":
        result["errors"].append("Local embedding inspection requires local provider; no external probe attempted")
    else:
        started = time.monotonic()
        vector = (await asyncio.wait_for(asyncio.to_thread(embed_texts_sync, "Synthetic resource acceptance: Alfa has three steps."), timeout=90))[0]
        result["embedding_probe"] = {"dimension": len(vector), "seconds": time.monotonic() - started,
            "finite_nonzero": all(math.isfinite(value) for value in vector) and any(value != 0 for value in vector),
            "vector_sha256": hashlib.sha256(json.dumps(vector).encode()).hexdigest(), "query_is_synthetic": True}
        check("local_embedding_matches_dimension", len(vector) == settings.EMBEDDING_DIMENSION and result["embedding_probe"]["finite_nonzero"], ["ENV-07", "INDEX-01"])
    inspector = celery_app.control.inspect(timeout=4)
    queues = await asyncio.to_thread(inspector.active_queues)
    registered = await asyncio.to_thread(inspector.registered)
    result["workers"] = {worker: {"queues": sorted(item["name"] for item in values),
        "registered_tasks": sorted((registered or {}).get(worker, []))} for worker, values in (queues or {}).items()}
    result["configured_routes"] = celery_app.conf.task_routes
    result["declared_queues"] = [queue.name for queue in celery_app.conf.task_queues]
    result["periodic_schedule_task_names"] = sorted(value["task"] for value in (celery_app.conf.beat_schedule or {}).values())
    seen = {queue for worker in result["workers"].values() for queue in worker["queues"]}
    check("all_declared_queues_have_a_worker", set(result["declared_queues"]).issubset(seen), ["ENV-05"])
    result["external_dependencies"] = ["PostgreSQL/pgvector", "Redis cache", "Redis durable broker/results", "MinIO", "Neo4j", "configured user AI provider upstreams", "optional ClamAV scanner"]
    result["source_before"], result["source_after"] = before, _source_fingerprint()
    result["passed"] = before == result["source_after"] and not result["errors"] and all(row["passed"] for row in result["checks"])
    write_json(out / "environment.json", result)
    await async_engine.dispose()
    print(json.dumps({"checks": len(result["checks"]), "passed": result["passed"]}))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
