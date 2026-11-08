"""Capture unaccepted generated drafts to diagnose Study format failures."""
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
    prompts = json.loads(Path(args.prompts).read_text())["instructions"]
    headers = {"Authorization": f"Bearer {await _auth(UUID(args.user_id))}"}
    receipt = {"scope": "Diagnostic unaccepted drafts, not durable workflow success", "results": {}}
    async with httpx.AsyncClient(timeout=240, trust_env=False) as client:
        for kind in args.kind:
            response = await client.post(args.base_url + "/api/v1/study/artifacts/generate", headers=headers, json={
                "workspace_id": args.workspace_id, "document_ids": args.document_id,
                "artifact_type": kind, "title": "Acceptance format diagnostic " + kind,
                "instruction": prompts[kind], "output_language": "vi",
            })
            row = {"http_status": response.status_code}
            if response.is_success:
                payload = response.json()
                text = payload.get("content_markdown", "")
                row.update(payload=payload, markdown_sha256=hashlib.sha256(text.encode()).hexdigest())
            else:
                row["error"] = response.text[:500]
            receipt["results"][kind] = row
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
            print(json.dumps({"kind": kind, "http_status": response.status_code, "id": row.get("payload", {}).get("id")}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--document-id", action="append", required=True)
    parser.add_argument("--kind", action="append", choices=("audio_script", "study_plan"), required=True)
    parser.add_argument("--prompts", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    asyncio.run(run(parser.parse_args()))
