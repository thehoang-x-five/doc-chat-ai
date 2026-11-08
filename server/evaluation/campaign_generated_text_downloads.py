"""Verify real generated text artifacts download their exact persisted UTF-8."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import UUID

import httpx

from evaluation.upload_chat_e2e import _auth


async def run(args):
    output = Path(args.output)
    if output.exists():
        raise ValueError("Use a new evidence path")
    tasks = {}
    for name in args.receipt:
        receipt = json.loads(Path(name).read_text(encoding="utf-8"))
        if not receipt.get("source_unchanged"):
            raise ValueError("Stable generation receipt required")
        for kind, row in receipt["results"].items():
            if row.get("verified") and kind not in {"quiz", "flashcards", "audio_script", "five_min_lesson"}:
                tasks[kind] = row
    headers = {"Authorization": f"Bearer {await _auth(UUID(args.user_id))}"}
    checks = []
    async with httpx.AsyncClient(timeout=60, trust_env=False) as client:
        for kind, row in tasks.items():
            route = args.base_url + "/api/v1/study/artifacts/" + row["output_id"]
            response = await client.get(route, headers=headers)
            response.raise_for_status()
            artifact = response.json()
            if artifact["created_by"] != args.user_id or artifact["artifact_type"] != kind:
                raise ValueError("Owned artifact mismatch")
            expected = artifact["content_markdown"].encode("utf-8")
            download = await client.get(route + "/download", headers=headers)
            check = {"kind": kind, "artifact_id": artifact["id"], "http_status": download.status_code,
                     "exact_utf8_bytes": download.content == expected,
                     "content_type": download.headers.get("content-type"),
                     "markdown_filename": '.md' in download.headers.get("content-disposition", ""),
                     "sha256": hashlib.sha256(download.content).hexdigest(), "bytes": len(download.content)}
            check["passed"] = download.status_code == 200 and check["exact_utf8_bytes"] and check["markdown_filename"] and check["content_type"].startswith("text/markdown")
            checks.append(check)
            print(kind, check["passed"], flush=True)
    result = {"scope": "Owned real generated Markdown download equality/type/name; no independent factual judgment, media or browser interaction",
              "checks": checks, "passed": bool(checks) and all(c["passed"] for c in checks)}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", action="append", required=True)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
