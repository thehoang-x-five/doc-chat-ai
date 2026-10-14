"""Exercise every durable Study artifact type against an existing test workspace."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import httpx

from evaluation.upload_chat_e2e import DEFAULT_USER_ID, _auth, _refresh_auth


ARTIFACT_TYPES = (
    "summary", "study_guide", "key_concepts", "faq", "quiz", "flashcards",
    "compare_sources", "mind_map", "audio_script", "mock_exam", "study_plan",
    "annotated_reading", "canvas_board", "case_study", "exam_outline",
    "five_min_lesson",
)
TERMINAL = {"DONE", "ERROR", "CANCELED"}


async def run(args: argparse.Namespace) -> Path:
    workspace_id = str(UUID(args.workspace_id))
    user_id = UUID(args.user_id)
    headers = {"Authorization": f"Bearer {await _auth(user_id)}"}
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    results: dict[str, dict] = {}
    if output.exists():
        results = json.loads(output.read_text(encoding="utf-8")).get("results", {})
    base = args.base_url.rstrip("/") + "/api/v1/study"
    timeout = httpx.Timeout(90.0, connect=30.0)

    def save() -> None:
        output.write_text(
            json.dumps(
                {
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "workspace_id": workspace_id,
                    "results": results,
                },
                ensure_ascii=False,
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )

    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        for offset in range(0, len(ARTIFACT_TYPES), args.batch_size):
            batch = ARTIFACT_TYPES[offset : offset + args.batch_size]
            for kind in batch:
                if results.get(kind, {}).get("verified"):
                    continue
                await _refresh_auth(headers, user_id)
                key = hashlib.sha256(
                    f"{args.run_label}:{workspace_id}:{kind}".encode()
                ).hexdigest()[:32]
                payload = {
                    "workspace_id": workspace_id,
                    "artifact_type": kind,
                    "title": f"Full55 {kind}",
                    "instruction": (
                        "Tạo học liệu bằng tiếng Việt dựa trên nguồn đã chọn về bộ dữ liệu Iris "
                        "và quy trình phân loại. Ghi rõ giới hạn nguồn; không bịa dữ kiện."
                    ),
                    "document_ids": args.document_id,
                    "model": None,
                    "count": 3,
                    "output_language": "vi",
                    "idempotency_key": key,
                }
                response = await client.post(base + "/runs", headers=headers, json=payload)
                if response.status_code != 202:
                    results[kind] = {
                        "http_status": response.status_code,
                        "error": response.text[:500],
                        "verified": False,
                    }
                    save()
                    print(f"CREATE {kind} HTTP {response.status_code}", flush=True)
                    continue
                run_id = response.json()["id"]
                results[kind] = {"run_id": run_id, "status": response.json()["status"]}
                save()
                print(f"CREATE {kind} {run_id}", flush=True)

            deadline = time.monotonic() + args.batch_timeout_seconds
            pending = {kind for kind in batch if results.get(kind, {}).get("run_id") and not results[kind].get("verified")}
            while pending and time.monotonic() < deadline:
                await asyncio.sleep(8)
                await _refresh_auth(headers, user_id)
                for kind in tuple(pending):
                    run_id = results[kind]["run_id"]
                    response = await client.get(base + f"/runs/{run_id}", headers=headers)
                    response.raise_for_status()
                    run_state = response.json()
                    results[kind].update(
                        status=run_state["status"],
                        stage=run_state.get("stage"),
                        error=run_state.get("error"),
                        quality=run_state.get("quality"),
                    )
                    if run_state["status"] not in TERMINAL:
                        continue
                    pending.remove(kind)
                    output_id = (run_state.get("result") or {}).get("output_id")
                    results[kind]["output_id"] = output_id
                    if run_state["status"] == "DONE" and output_id:
                        route = (
                            f"/quizzes/{output_id}" if kind == "quiz"
                            else f"/flashcards/{output_id}" if kind == "flashcards"
                            else f"/artifacts/{output_id}"
                        )
                        artifact_response = await client.get(base + route, headers=headers)
                        results[kind]["reload_status"] = artifact_response.status_code
                        if artifact_response.is_success:
                            artifact = artifact_response.json()
                            results[kind]["output_size"] = len(
                                artifact.get("questions") or artifact.get("cards")
                                or artifact.get("content_markdown") or ""
                            )
                            results[kind]["verified"] = results[kind]["output_size"] > 0
                    save()
                    print(
                        f"RESULT {kind} {run_state['status']} verified={results[kind].get('verified', False)}",
                        flush=True,
                    )
            if pending:
                for kind in pending:
                    results[kind]["timeout"] = True
                save()
                print(f"TIMEOUT {sorted(pending)}", flush=True)

    passed = sum(bool(item.get("verified")) for item in results.values())
    print(f"SUMMARY verified={passed}/{len(ARTIFACT_TYPES)} file={output}", flush=True)
    return output


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--document-id", action="append", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--user-id", default=str(DEFAULT_USER_ID))
    parser.add_argument("--run-label", default="full55-20261005")
    parser.add_argument("--batch-size", type=int, default=4, choices=(1, 2, 3, 4))
    parser.add_argument("--batch-timeout-seconds", type=float, default=1800)
    parser.add_argument("--output", required=True)
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
