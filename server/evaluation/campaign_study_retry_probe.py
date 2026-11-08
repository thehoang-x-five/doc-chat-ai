"""Retry an owned failed durable Study run through its public controller."""
from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path
from uuid import UUID

import httpx

from evaluation.study_all_types_e2e import source_fingerprint
from evaluation.upload_chat_e2e import _auth, _refresh_auth


async def run(args):
    out = Path(args.output)
    if out.exists():
        raise ValueError("Use a new evidence path")
    uid = UUID(args.user_id)
    headers = {"Authorization": f"Bearer {await _auth(uid)}"}
    before = source_fingerprint()
    receipt = {"scope": "Public durable retry and saved result; no direct status override or historical event deletion",
               "run_id": args.run_id, "source_before": before, "events": [], "passed": False}

    def save():
        receipt["source_after"] = source_fingerprint()
        receipt["source_unchanged"] = receipt["source_after"] == before
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    async with httpx.AsyncClient(timeout=60, trust_env=False) as client:
        route = args.base_url + "/api/v1/study/runs/" + args.run_id
        old = await client.get(route, headers=headers)
        old.raise_for_status()
        receipt["before_retry"] = old.json()
        if old.json()["status"] != "ERROR":
            raise ValueError("Expected an owned failed run")
        response = await client.post(route + "/retry", headers=headers)
        receipt["retry_http_status"] = response.status_code
        response.raise_for_status()
        save()
        deadline = time.monotonic() + args.timeout_seconds
        transport_errors = 0
        while time.monotonic() < deadline:
            await _refresh_auth(headers, uid)
            try:
                state = await client.get(route, headers=headers)
            except httpx.TransportError as exc:
                transport_errors += 1
                receipt["events"].append({"probe_transport_error": type(exc).__name__})
                save()
                if transport_errors >= 3:
                    receipt["error_type"] = type(exc).__name__
                    save()
                    return False
                await asyncio.sleep(5)
                continue
            transport_errors = 0
            state.raise_for_status()
            payload = state.json()
            receipt["events"].append({"status": payload["status"], "stage": payload.get("stage"), "progress": payload.get("progress")})
            receipt["final"] = payload
            save()
            print(payload["status"], payload.get("stage"), payload.get("progress"), flush=True)
            if payload["status"] in {"DONE", "ERROR", "CANCELED"}:
                if payload["status"] == "DONE":
                    kind = payload["artifact_type"]
                    output_id = (payload.get("result") or {}).get("output_id")
                    if not output_id:
                        receipt["error_type"] = "MissingSavedOutput"
                        save()
                        return False
                    collection = "quizzes" if kind == "quiz" else "flashcards" if kind == "flashcards" else "artifacts"
                    output = await client.get(args.base_url + f"/api/v1/study/{collection}/{output_id}", headers=headers)
                    output.raise_for_status()
                    saved = output.json()
                    receipt["output_verified"] = (
                        str(saved.get("id")) == str(output_id)
                        and str(saved.get("workspace_id")) == str(payload["workspace_id"])
                        and (kind in {"quiz", "flashcards"} or saved.get("artifact_type") == kind)
                        and bool(saved.get("questions") or saved.get("cards") or saved.get("content_markdown"))
                    )
                receipt["passed"] = payload["status"] == "DONE" and receipt.get("output_verified", False) and receipt["source_unchanged"]
                save()
                return receipt["passed"]
            await asyncio.sleep(15)
        receipt["timeout"] = True
        save()
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--timeout-seconds", type=int, default=1500)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
