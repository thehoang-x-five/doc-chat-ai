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
DEFAULT_INSTRUCTION = "Tạo học liệu bằng tiếng Việt dựa trên nguồn đã chọn về bộ dữ liệu Iris và quy trình phân loại. Ghi rõ giới hạn nguồn; không bịa dữ kiện."


def source_fingerprint() -> str:
    root = Path(__file__).resolve().parents[1]
    digest = hashlib.sha256()
    for path in sorted((root / "app").rglob("*.py")) + [Path(__file__).resolve()]:
        digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()


async def run(args: argparse.Namespace) -> Path:
    initial_source = source_fingerprint()
    artifact_types = tuple(dict.fromkeys(args.artifact_type or ARTIFACT_TYPES))
    instructions = None
    instructions_sha256 = None
    if getattr(args, "instructions_file", None):
        raw = Path(args.instructions_file).read_bytes()
        snapshot = json.loads(raw)
        if snapshot.get("language") != args.output_language:
            raise ValueError("Prompt snapshot language does not match requested output language")
        instructions = snapshot["instructions"]
        if not isinstance(instructions, dict) or any(not isinstance(instructions.get(kind), str) or not instructions[kind].strip()
               for kind in artifact_types):
            raise ValueError("Prompt snapshot must contain every requested task")
        instructions_sha256 = hashlib.sha256(raw).hexdigest()
    comparison_documents = list(dict.fromkeys(args.document_id + getattr(args, "comparison_document_id", [])))
    if "compare_sources" in artifact_types and len(comparison_documents) < 2:
        raise ValueError("Comparison requires two different documents; add --comparison-document-id")
    workspace_id = str(UUID(args.workspace_id))
    user_id = UUID(args.user_id)
    headers = {"Authorization": f"Bearer {await _auth(user_id)}"}
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    results: dict[str, dict] = {}
    if output.exists():
        previous = json.loads(output.read_text(encoding="utf-8"))
        expected = {
            "workspace_id": workspace_id, "document_ids": args.document_id,
            "run_label": args.run_label, "instruction": args.instruction,
            "model_requested": args.model or "auto", "output_language": args.output_language,
            "instructions_sha256": instructions_sha256,
            "comparison_document_ids": comparison_documents if "compare_sources" in artifact_types else None,
        }
        if any(previous.get(name) != value for name, value in expected.items()):
            raise ValueError("Resume configuration changed; use a new label and output file")
        results = previous.get("results", {})
        # A resumed run must not forget a source change between processes.
        initial_source = previous.get("source_fingerprint_start")
    base = args.base_url.rstrip("/") + "/api/v1/study"
    timeout = httpx.Timeout(90.0, connect=30.0)

    def save() -> None:
        observed_source = source_fingerprint()
        output.write_text(
            json.dumps(
                {
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "workspace_id": workspace_id,
                    "artifact_types": list(artifact_types),
                    "run_label": args.run_label,
                    "document_ids": args.document_id,
                    "instruction": args.instruction,
                    "instructions_sha256": instructions_sha256,
                    "comparison_document_ids": comparison_documents if "compare_sources" in artifact_types else None,
                    "instructions_by_type": instructions,
                    "model_requested": args.model or "auto",
                    "output_language": args.output_language,
                    "source_fingerprint_start": initial_source,
                    "source_fingerprint_observed": observed_source,
                    "source_unchanged": initial_source == observed_source,
                    "results": results,
                },
                ensure_ascii=False,
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )

    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        for offset in range(0, len(artifact_types), args.batch_size):
            batch = artifact_types[offset : offset + args.batch_size]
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
                    "instruction": instructions[kind] if instructions else args.instruction,
                    "document_ids": comparison_documents if kind == "compare_sources" else args.document_id,
                    "model": args.model,
                    "count": 3,
                    "output_language": args.output_language,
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

    passed = sum(bool(results.get(kind, {}).get("verified")) for kind in artifact_types)
    print(f"SUMMARY verified={passed}/{len(artifact_types)} file={output}", flush=True)
    return output


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--document-id", action="append", required=True)
    parser.add_argument("--comparison-document-id", action="append", default=[], help="Extra source used only by the comparison task")
    parser.add_argument("--artifact-type", action="append", choices=ARTIFACT_TYPES)
    parser.add_argument("--instruction", default=DEFAULT_INSTRUCTION)
    parser.add_argument("--instructions-file", help="Snapshot of per-task UI prompts; never mix with another resume config")
    parser.add_argument("--model", help="Explicit text model; omitted means production Auto")
    parser.add_argument("--output-language", choices=("vi", "en"), default="vi")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--user-id", default=str(DEFAULT_USER_ID))
    parser.add_argument("--run-label", default="full55-20261005")
    parser.add_argument("--batch-size", type=int, default=4, choices=(1, 2, 3, 4))
    parser.add_argument("--batch-timeout-seconds", type=float, default=1800)
    parser.add_argument("--output", required=True)
    return parser.parse_args()


if __name__ == "__main__":
    evidence = json.loads(asyncio.run(run(parse_args())).read_text(encoding="utf-8"))
    raise SystemExit(0 if evidence["source_unchanged"] and all(
        evidence["results"].get(kind, {}).get("verified") for kind in evidence["artifact_types"]
    ) else 1)
