"""Upload ten real files and audit the production ingestion/chat paths end to end."""

from __future__ import annotations

import argparse
import asyncio
import json
import mimetypes
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy import select, text

from app.core.security import create_access_token
from app.db.models import RefreshToken, User
from app.db.session import AsyncSessionLocal


DEFAULT_USER_ID = UUID("01ddb1f6-3c93-49d9-9fc2-c21b152561fb")
READY_STATES = {"READY", "READY_BASIC", "READY_ENRICHED"}
FAILED_STATES = {"FAILED", "DELETED"}


def _fixture_paths(repo_root: Path) -> list[Path]:
    relative = (
        "docs/README.md",
        "docs/API_REFERENCE.md",
        "docs/chat_modes_matrix.md",
        "docs/DOCUMENT_PREPROCESSING_PIPELINE.md",
        "docs/FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md",
        "docs/MANUAL_CHAT_TEST_PLAN.md",
        "docs/MEMORI-FRONTEND-GUIDE.md",
        "docs/SYSTEM_ARCHITECTURE_DIAGRAM.md",
        "server/evaluation/datasets/raw/multimodalqa/images/final_dataset_images/0005166025d29b7a2eaa10b3d78c227d.jpg",
        "server/evaluation/datasets/raw/multimodalqa/images/final_dataset_images/000487a1a0f36efac49107ea9a495ef9.JPG",
    )
    paths = [repo_root / value for value in relative]
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise RuntimeError(f"Missing E2E fixture files: {missing}")
    return paths


async def _auth(user_id: UUID) -> str:
    async with AsyncSessionLocal() as session:
        user = await session.get(User, user_id)
        if user is None or not user.is_active:
            raise RuntimeError(f"Active E2E user not found: {user_id}")
        session_id = await session.scalar(
            select(RefreshToken.id)
            .where(RefreshToken.user_id == user_id)
            .where(RefreshToken.revoked_at.is_(None))
            .where(RefreshToken.expires_at > datetime.now(timezone.utc))
            .order_by(RefreshToken.created_at.desc())
            .limit(1)
        )
        if session_id is None:
            raise RuntimeError("Sign in before running the E2E script; no active auth session exists")
        return create_access_token(str(user.id), user.role_global, str(session_id))


async def _refresh_auth(headers: dict[str, str], user_id: UUID) -> None:
    headers["Authorization"] = f"Bearer {await _auth(user_id)}"


async def _upload_files(
    client: httpx.AsyncClient,
    *,
    base_url: str,
    headers: dict[str, str],
    workspace_id: str,
    paths: list[Path],
) -> list[dict[str, Any]]:
    uploaded: list[dict[str, Any]] = []
    for path in paths:
        mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        started = time.perf_counter()
        with path.open("rb") as handle:
            response = await client.post(
                f"{base_url}/api/v1/workspaces/{workspace_id}/documents/upload",
                headers=headers,
                files={"file": (path.name, handle, mime_type)},
            )
        response.raise_for_status()
        document = response.json()
        uploaded.append(
            {
                "id": document["id"],
                "title": document["title"],
                "mime_type": document.get("mime_type"),
                "size": document.get("size"),
                "upload_latency_ms": round((time.perf_counter() - started) * 1000),
            }
        )
        print(f"UPLOADED {path.name} -> {document['id']}", flush=True)
    return uploaded


async def _active_job_count(workspace_id: str) -> int:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text(
                """
                SELECT count(*)
                FROM jobs
                WHERE workspace_id = :workspace_id
                  AND status NOT IN ('DONE', 'ERROR', 'CANCELED')
                """
            ),
            {"workspace_id": workspace_id},
        )
        return int(result.scalar() or 0)


async def _wait_for_ingestion(
    client: httpx.AsyncClient,
    *,
    base_url: str,
    headers: dict[str, str],
    workspace_id: str,
    expected_ids: set[str],
    user_id: UUID,
    timeout_seconds: float,
) -> list[dict[str, Any]]:
    deadline = time.monotonic() + timeout_seconds
    last_signature: tuple | None = None
    while time.monotonic() < deadline:
        response = await client.get(
            f"{base_url}/api/v1/documents",
            headers=headers,
            params={"workspace_id": workspace_id, "limit": 100},
        )
        if response.status_code == 401:
            await _refresh_auth(headers, user_id)
            continue
        response.raise_for_status()
        documents = [
            item
            for item in response.json().get("documents", [])
            if str(item.get("id")) in expected_ids
        ]
        statuses = Counter(str(item.get("status")) for item in documents)
        active_jobs = await _active_job_count(workspace_id)
        signature = (tuple(sorted(statuses.items())), active_jobs)
        if signature != last_signature:
            print(f"INGESTION statuses={dict(statuses)} active_jobs={active_jobs}", flush=True)
            last_signature = signature
        failed = [item for item in documents if str(item.get("status")) in FAILED_STATES]
        if failed:
            raise RuntimeError(
                "Ingestion failed: "
                + ", ".join(f"{item['title']}={item['status']}" for item in failed)
            )
        if (
            len(documents) == len(expected_ids)
            and all(str(item.get("status")) in READY_STATES for item in documents)
            and active_jobs == 0
        ):
            return documents
        await asyncio.sleep(5)
    raise TimeoutError(f"Ingestion did not finish within {timeout_seconds}s")


def _parse_sse(lines: list[str]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    event_type: str | None = None
    for line in lines:
        if line.startswith("event:"):
            event_type = line.partition(":")[2].strip()
        elif line.startswith("data:") and event_type:
            raw = line.partition(":")[2].strip()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                data = {"raw": raw, "parse_error": True}
            events.append({"type": event_type, "data": data})
    return events


def _answer(events: list[dict[str, Any]]) -> str:
    replacements = [
        item["data"].get("content", "")
        for item in events
        if item["type"] == "replace_response"
    ]
    if replacements:
        return replacements[-1]
    return "".join(
        item["data"].get("content", "")
        for item in events
        if item["type"] == "token"
    )


async def _run_chat_case(
    client: httpx.AsyncClient,
    *,
    base_url: str,
    headers: dict[str, str],
    workspace_id: str,
    user_id: UUID,
    case: dict[str, Any],
) -> dict[str, Any]:
    await _refresh_auth(headers, user_id)
    conversation_response = await client.post(
        f"{base_url}/api/v1/chat/workspaces/{workspace_id}/conversations",
        headers=headers,
        json={"title": f"E2E {case['id']}"},
    )
    conversation_response.raise_for_status()
    conversation_id = conversation_response.json()["id"]
    payload = {
        "question": case["prompt"],
        "workspace_id": workspace_id,
        "conversation_id": conversation_id,
        "document_ids": case.get("document_ids"),
        "model": "auto",
        "rag_only": case.get("rag_only", False),
        "llm_only": case.get("llm_only", False),
        "execution_mode": case.get("execution_mode", "auto"),
        "agent_variant": "p3",
        "max_agent_steps": 16,
        "max_replans": 1,
        "approval_mode": "auto",
        "top_k": 12,
    }
    started = time.perf_counter()
    lines: list[str] = []
    async with client.stream(
        "POST",
        f"{base_url}/api/v1/chat/stream",
        headers={**headers, "Accept": "text/event-stream"},
        json=payload,
    ) as response:
        response.raise_for_status()
        async for line in response.aiter_lines():
            lines.append(line)
    events = _parse_sse(lines)
    event_counts = Counter(item["type"] for item in events)
    answer = _answer(events)
    citations_events = [item for item in events if item["type"] == "citations"]
    citations = citations_events[-1]["data"].get("citations", []) if citations_events else []
    metadata_events = [item for item in events if item["type"] == "metadata"]
    metadata = metadata_events[-1]["data"] if metadata_events else {}
    terminal = [item for item in events if item["type"] in {"completed", "failed"}]
    checks = {
        "answer_nonempty": bool(answer.strip()),
        "saved_once": event_counts["saved"] == 1,
        "done_once": event_counts["done"] == 1,
        "no_error": event_counts["error"] == 0,
        "citation_expectation": bool(citations) is bool(case.get("expect_citations")),
        "agent_expectation": bool(event_counts["run_started"]) is bool(case.get("expect_agent")),
    }
    if case.get("expect_tool"):
        checks["tool_result_present"] = bool(metadata.get("tool_calls"))
    for term in case.get("answer_terms", ()):
        checks[f"answer_contains:{term}"] = term.casefold() in answer.casefold()
    for term in case.get("reject_answer_terms", ()):
        checks[f"answer_excludes:{term}"] = term.casefold() not in answer.casefold()
    if case.get("expect_agent"):
        checks["one_agent_terminal"] = len(terminal) == 1 and terminal[0]["type"] == "completed"
    result = {
        "case_id": case["id"],
        "conversation_id": conversation_id,
        "latency_ms": round((time.perf_counter() - started) * 1000),
        "passed": all(checks.values()),
        "checks": checks,
        "event_counts": dict(event_counts),
        "citation_count": len(citations),
        "answer": answer,
        "metadata": metadata,
    }
    print(
        f"CHAT {case['id']} passed={result['passed']} "
        f"latency_ms={result['latency_ms']} citations={len(citations)}",
        flush=True,
    )
    return result


async def _database_audit(workspace_id: str) -> dict[str, Any]:
    async with AsyncSessionLocal() as session:
        counts = (
            await session.execute(
                text(
                    """
                    SELECT
                      count(DISTINCT d.id) AS documents,
                      count(DISTINCT c.id) AS chunks,
                      count(DISTINCT ma.id) AS multimodal_assets,
                      count(DISTINCT mae.id) AS multimodal_embeddings
                    FROM documents d
                    LEFT JOIN document_versions dv ON dv.document_id = d.id
                    LEFT JOIN chunks c ON c.document_version_id = dv.id
                    LEFT JOIN multimodal_assets ma ON ma.document_version_id = dv.id
                    LEFT JOIN multimodal_asset_embeddings mae ON mae.asset_id = ma.id
                    WHERE d.workspace_id = :workspace_id
                      AND d.status <> 'DELETED'
                    """
                ),
                {"workspace_id": workspace_id},
            )
        ).mappings().one()
        job_rows = (
            await session.execute(
                text(
                    """
                    SELECT type, status, count(*) AS count
                    FROM jobs
                    WHERE workspace_id = :workspace_id
                    GROUP BY type, status
                    ORDER BY type, status
                    """
                ),
                {"workspace_id": workspace_id},
            )
        ).mappings().all()
        capability_rows = (
            await session.execute(
                text(
                    """
                    SELECT dic.capability, dic.status, count(*) AS count
                    FROM document_index_capabilities dic
                    JOIN document_versions dv ON dv.id = dic.document_version_id
                    JOIN documents d ON d.id = dv.document_id
                    WHERE d.workspace_id = :workspace_id
                    GROUP BY dic.capability, dic.status
                    ORDER BY dic.capability, dic.status
                    """
                ),
                {"workspace_id": workspace_id},
            )
        ).mappings().all()
    return {
        **{key: int(value or 0) for key, value in counts.items()},
        "jobs": [dict(row) for row in job_rows],
        "capabilities": [dict(row) for row in capability_rows],
    }


async def run(args: argparse.Namespace) -> Path:
    repo_root = Path(args.repo_root).resolve()
    user_id = UUID(args.user_id)
    token = await _auth(user_id)
    headers = {"Authorization": f"Bearer {token}"}
    base_url = args.base_url.rstrip("/")
    timeout = httpx.Timeout(args.request_timeout_seconds, connect=30.0)
    output_dir = Path(args.output_dir) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_dir.mkdir(parents=True, exist_ok=False)

    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        if args.workspace_id:
            workspace_id = str(UUID(args.workspace_id))
            workspace_response = await client.get(
                f"{base_url}/api/v1/workspaces/{workspace_id}", headers=headers
            )
            workspace_response.raise_for_status()
            workspace = workspace_response.json()
            document_response = await client.get(
                f"{base_url}/api/v1/documents",
                headers=headers,
                params={"workspace_id": workspace_id, "limit": 100},
            )
            document_response.raise_for_status()
            existing = document_response.json().get("documents", [])
            if len(existing) != 10:
                raise RuntimeError(
                    f"Resume workspace must contain exactly 10 documents, found {len(existing)}"
                )
            uploaded = [
                {
                    "id": item["id"],
                    "title": item["title"],
                    "mime_type": item.get("mime_type"),
                    "size": item.get("size"),
                    "resumed": True,
                }
                for item in existing
            ]
            print(f"RESUME WORKSPACE {workspace_id}", flush=True)
        else:
            fixtures = _fixture_paths(repo_root)
            workspace_response = await client.post(
                f"{base_url}/api/v1/workspaces",
                headers=headers,
                json={
                    "name": f"E2E Upload Chat {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}",
                    "answer_policy": "balanced",
                    "evidence_threshold": 0.6,
                    "allow_function_calling": True,
                },
            )
            workspace_response.raise_for_status()
            workspace = workspace_response.json()
            workspace_id = str(workspace["id"])
            print(f"WORKSPACE {workspace_id}", flush=True)
            uploaded = await _upload_files(
                client,
                base_url=base_url,
                headers=headers,
                workspace_id=workspace_id,
                paths=fixtures,
            )
        documents = await _wait_for_ingestion(
            client,
            base_url=base_url,
            headers=headers,
            workspace_id=workspace_id,
            expected_ids={item["id"] for item in uploaded},
            user_id=user_id,
            timeout_seconds=args.ingestion_timeout_seconds,
        )
        by_title = {item["title"]: str(item["id"]) for item in documents}
        text_ids = [
            str(item["id"])
            for item in documents
            if not str(item.get("mime_type") or "").startswith("image/")
        ]
        image_ids = [
            str(item["id"])
            for item in documents
            if str(item.get("mime_type") or "").startswith("image/")
        ]
        all_ids = [str(item["id"]) for item in documents]
        cases = (
            {
                "id": "rag_only_cross_document",
                "prompt": (
                    "Chỉ dựa trên các tài liệu đã chọn, hãy nêu ba chế độ chat của hệ thống, "
                    "sau đó tóm tắt pipeline xử lý tài liệu từ upload đến retrieval. Mỗi phần phải có citation."
                ),
                "document_ids": text_ids,
                "rag_only": True,
                "execution_mode": "rag",
                "expect_citations": True,
                "expect_agent": False,
            },
            {
                "id": "hybrid_document_tool",
                "prompt": "Kho học liệu này hiện có bao nhiêu tài liệu? Hãy liệt kê tên của chúng.",
                "document_ids": all_ids,
                "execution_mode": "rag",
                "expect_citations": False,
                "expect_agent": False,
                "expect_tool": True,
                "answer_terms": ("10",),
            },
            {
                "id": "p3_architecture_verification",
                "prompt": (
                    "Đối chiếu flow upload/retrieval với kiến trúc P3 bốn Agent trong các tài liệu đã chọn. "
                    "Lập bảng gồm bước, service hoặc Agent chịu trách nhiệm, dữ liệu đầu vào/đầu ra và giới hạn; "
                    "mọi khẳng định factual phải có citation và không được tự bổ sung ngoài nguồn."
                ),
                "document_ids": text_ids,
                "execution_mode": "multi_agent",
                "expect_citations": True,
                "expect_agent": True,
            },
            {
                "id": "p3_native_visual",
                "prompt": (
                    "Trong hai ảnh đã chọn, ảnh nào là bản đồ hoặc quả địa cầu có vùng được tô màu, "
                    "và ảnh nào chứa dòng chữ FAT GUY STUCK IN INTERNET? Mô tả ngắn từng ảnh và dẫn nguồn tương ứng."
                ),
                "document_ids": image_ids,
                "execution_mode": "multi_agent",
                "expect_citations": True,
                "expect_agent": True,
                "answer_terms": ("FAT GUY", "quả địa cầu"),
            },
            {
                "id": "llm_only_isolation",
                "prompt": "Trả lời đúng một câu: vì sao 2 + 2 bằng 4?",
                "document_ids": [],
                "llm_only": True,
                "execution_mode": "fast",
                "expect_citations": False,
                "expect_agent": False,
                "answer_terms": ("4",),
                "reject_answer_terms": ("không thể kết nối", "thử lại sau"),
            },
        )
        if args.case:
            requested_cases = set(args.case)
            known_cases = {case["id"] for case in cases}
            unknown_cases = requested_cases - known_cases
            if unknown_cases:
                raise RuntimeError(f"Unknown E2E case(s): {sorted(unknown_cases)}")
            cases = tuple(case for case in cases if case["id"] in requested_cases)
        chat_results = [
            await _run_chat_case(
                client,
                base_url=base_url,
                headers=headers,
                workspace_id=workspace_id,
                user_id=user_id,
                case=case,
            )
            for case in cases
        ]

    database = await _database_audit(workspace_id)
    ingestion_checks = {
        "ten_documents": len(documents) == 10 and database["documents"] == 10,
        "all_documents_ready": all(str(item.get("status")) in READY_STATES for item in documents),
        "chunks_created": database["chunks"] > 0,
        "visual_assets_created": database["multimodal_assets"] >= 2,
        "visual_embeddings_created": database["multimodal_embeddings"] >= 2,
        "no_failed_jobs": not any(
            row["status"] in {"FAILED", "ERROR"} for row in database["jobs"]
        ),
    }
    summary = {
        "schema_version": "upload-chat-e2e:v1",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "workspace": workspace,
        "workspace_retained": True,
        "uploaded": uploaded,
        "documents": documents,
        "database": database,
        "ingestion_checks": ingestion_checks,
        "chat_results": chat_results,
        "passed": all(ingestion_checks.values()) and all(item["passed"] for item in chat_results),
        "title_to_document_id": by_title,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"RESULT {output_dir} passed={summary['passed']}", flush=True)
    if not summary["passed"]:
        raise RuntimeError("Upload/chat E2E quality gate failed; inspect summary.json")
    return output_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default="/repo")
    parser.add_argument("--base-url", default="http://backend:8000")
    parser.add_argument("--user-id", default=str(DEFAULT_USER_ID))
    parser.add_argument("--workspace-id")
    parser.add_argument("--case", action="append")
    parser.add_argument("--ingestion-timeout-seconds", type=float, default=1800.0)
    parser.add_argument("--request-timeout-seconds", type=float, default=900.0)
    parser.add_argument("--output-dir", default="evaluation/results/upload_chat_e2e")
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
