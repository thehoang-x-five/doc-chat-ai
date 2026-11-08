"""Inventory all mounted operations and safely probe declared auth boundaries.

Anonymous mutation bodies are deliberately empty: no mail, provider generation
or known resource IDs. Validation-before-auth is recorded as partial coverage,
not a demonstrated authorization bypass or a complete endpoint acceptance.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from uuid import uuid4

import httpx
import psutil

from app.core.config import settings
from evaluation.product_acceptance_round import preflight, write_json
from app.db.session import async_engine
from evaluation.runner import _source_fingerprint

OPTIONAL_MODEL_READS = {
    "/api/v1/models", "/api/v1/models/available",
    "/api/v1/models/by-provider/{provider}", "/api/v1/models/by-type/{model_type}",
}


def parameter_value(schema: dict):
    if schema.get("enum"):
        return schema["enum"][0]
    if schema.get("format") == "uuid":
        return str(uuid4())
    if schema.get("type") == "integer":
        return max(1, int(schema.get("minimum", 1)))
    if schema.get("type") == "boolean":
        return False
    return "owned-nonexistent-fixture"


async def run(args) -> bool:
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    await preflight(out)
    config_names = ("embedding_model", "EMBEDDING_MODEL", "STORAGE_DIR", "AGENTIC_TIMEOUT_SECONDS",
                    "MALWARE_SCAN_MODE", "smtp_timeout_seconds", "otp_expire_minutes")
    config = {name: (str(value) if isinstance(value, Path) else value)
              for name in config_names for value in [getattr(settings, name, None)]}
    from importlib.metadata import distributions
    packages = sorted([{"name": item.metadata["Name"], "version": item.version} for item in distributions()], key=lambda row: row["name"].lower())
    ffmpeg = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=10)
    write_json(out / "environment.json", {"config": config, "packages": packages,
        "disk_free": shutil.disk_usage("/app").free, "cpu_count": psutil.cpu_count(),
        "memory": dict(psutil.virtual_memory()._asdict()), "ffmpeg_version": ffmpeg.stdout.splitlines()[0],
        "secret_values_included": False})
    rows = []
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=20, trust_env=False, follow_redirects=False) as client:
        response = await client.get("/openapi.json")
        response.raise_for_status()
        spec = response.json()
        for path, operations in spec["paths"].items():
            for method, operation in operations.items():
                if method not in {"get", "post", "put", "patch", "delete"}:
                    continue
                row = {"path": path, "method": method.upper(), "tags": operation.get("tags", []),
                    "declared_security": operation.get("security", spec.get("security", [])),
                    "coverage": "inventory_only", "mutation_body": "empty" if method != "get" else None}
                rows.append(row)
                if not row["declared_security"]:
                    row["not_probed_reason"] = "Public/undeclared auth needs explicit handler policy; no blind invocation"
                    continue
                actual_path = path
                params = {}
                for parameter in operation.get("parameters", []):
                    schema = parameter.get("schema", {})
                    value = parameter_value(schema)
                    if parameter["in"] == "path":
                        actual_path = actual_path.replace("{" + parameter["name"] + "}", str(value))
                    elif parameter["in"] == "query" and parameter.get("required"):
                        params[parameter["name"]] = value
                actual_path = re.sub(r"\{[^}]+\}", lambda _: str(uuid4()), actual_path)
                try:
                    result = await client.request(method, actual_path, params=params,
                        **({"json": {}} if method != "get" else {}))
                    row["http_status"] = result.status_code
                    row["response_sha256"] = hashlib.sha256(result.content).hexdigest()
                    row["response_bytes"] = len(result.content)
                    row["coverage"] = ("anonymous_denied" if result.status_code in {401, 403}
                        else "validation_before_auth_partial" if result.status_code == 422
                        else "unexpected_result_requires_review")
                    if method == "get" and path in OPTIONAL_MODEL_READS and result.status_code == 200:
                        payload = result.json()
                        if payload == {"models": [], "total": 0}:
                            row["coverage"] = "reviewed_optional_auth_empty_catalog"
                            row["policy_source"] = "models.py:get_current_user_optional; anonymous fixture must have empty catalog"
                except httpx.HTTPError as error:
                    row.update(coverage="transport_failure", error_type=type(error).__name__)
                write_json(out / "operations.json", rows)
                if row.get("http_status", 999) < 300 and row["coverage"] != "reviewed_optional_auth_empty_catalog":
                    row["stop_reason"] = "Declared protected operation returned success anonymously; stop for safety"
                    break
            else:
                continue
            break
    summary = {"operation_count": len(rows), "anonymous_denials": sum(r["coverage"] == "anonymous_denied" for r in rows),
        "validation_partial": sum(r["coverage"] == "validation_before_auth_partial" for r in rows),
        "unexpected": [r for r in rows if r["coverage"] in {"unexpected_result_requires_review", "transport_failure"}],
        "source_before": before, "source_after": _source_fingerprint(),
        "scope": "OpenAPI inventory and anonymous boundary sweep only. No member/role/owner pass inferred; no full endpoint or 644-case acceptance."}
    write_json(out / "operations.json", rows)
    write_json(out / "summary.json", summary)
    await async_engine.dispose()
    print(json.dumps(summary))
    return not summary["unexpected"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
