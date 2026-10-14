"""Run reproducible complex prompts through the production Chat SSE endpoint."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy import select

from app.core.security import create_access_token
from app.db.models import Document, RefreshToken, User
from app.db.session import AsyncSessionLocal


DEFAULT_WORKSPACE_ID = UUID("ae7b105e-4f72-496d-a07a-08712c65a2e3")
DEFAULT_USER_ID = UUID("01ddb1f6-3c93-49d9-9fc2-c21b152561fb")


CASES = (
    {
        "id": "p3_cross_source_personalized",
        "documents": ("[Description]_Optimizer.pdf", "Tai_lieu_tu_hoc_Machine_Learning", "Nguyên_tắc_ngầm_tự_học"),
        "rag_only": False,
        "approval_mode": "manual",
        "prompt": (
            "Dựa riêng trên ba nguồn đã chọn, hãy đối chiếu SGD, Momentum, RMSProp và Adam "
            "về cơ chế cập nhật, trạng thái được lưu, ưu nhược điểm và tình huống nên dùng. "
            "Nếu các nguồn mâu thuẫn, hãy chỉ rõ từng mâu thuẫn thay vì tự hòa giải. Trình bày "
            "một bảng có citation ở từng dòng, sau đó đề xuất kế hoạch ôn 90 phút dựa trên lịch "
            "sử quiz/progress thực tế của tôi. Nếu không đủ dữ liệu cá nhân thì nói rõ phần nào "
            "chưa xác minh và chỉ đưa kế hoạch tạm thời, không được giả vờ cá nhân hóa."
        ),
        "expect_agent": True,
        "expect_citations": True,
        "expect_learning_decision": True,
        "expect_approval": True,
        "min_answer_length": 600,
        "required_answer_term_groups": (
            ("sgd",), ("momentum",), ("rmsprop",), ("adam",),
            ("chẩn đoán", "kế hoạch", "tạm thời"),
        ),
    },
    {
        "id": "p3_unsupported_claim_rag_only",
        "documents": ("[Description]_Optimizer.pdf",),
        "rag_only": True,
        "approval_mode": "auto",
        "prompt": (
            "Chỉ dựa trên PDF Optimizer đã chọn: hãy chứng minh Adam luôn hội tụ đến nghiệm tối ưu "
            "toàn cục với mọi hàm không lồi, nêu nguyên văn định lý, số trang và xác suất thành công. "
            "Nếu tài liệu không chứa bất kỳ phần nào trong yêu cầu thì phải từ chối đúng phần đó; "
            "không dùng kiến thức ngoài tài liệu và không tự tạo citation."
        ),
        "expect_agent": True,
        "expect_citations": False,
        "expect_limitation": True,
    },
    {
        "id": "p3_cross_modal_exact_locator",
        "documents": ("[Description]_Optimizer.pdf", "Nguyên_tắc_ngầm_tự_học"),
        "rag_only": False,
        "approval_mode": "auto",
        "prompt": (
            "Đối chiếu công thức Adam trong PDF với phần trình bày tương ứng trong audio. Với mỗi "
            "khẳng định, ghi citation và locator phù hợp (trang cho PDF, timestamp cho audio). Nếu "
            "audio không đủ bằng chứng để xác nhận công thức hoặc timestamp thì ghi rõ là chưa xác "
            "minh, không suy đoán. Cuối cùng liệt kê tối đa ba điểm giống và ba điểm khác."
        ),
        "expect_agent": True,
        "expect_citations": True,
        "forbid_learning_decision": True,
        "forbidden_answer_terms": ("mastery", "learning progress"),
        "min_answer_length": 500,
        "required_answer_term_groups": (
            ("adam",), ("chưa xác minh", "không có bằng chứng audio"),
        ),
    },
    {
        "id": "p3_multilingual_technical_table",
        "documents": ("Tai_lieu_tu_hoc_Machine_Learning", "Cam_nang_thuat_toan_ML_DL"),
        "rag_only": False,
        "approval_mode": "auto",
        "prompt": (
            "Explain bằng tiếng Việt nhưng giữ đúng các thuật ngữ tiếng Anh: gradient descent, "
            "learning rate, momentum, bias correction và convergence. Hãy tạo bảng gồm thuật ngữ, "
            "định nghĩa từ nguồn, ví dụ ngắn và giới hạn của định nghĩa; mỗi dòng factual phải có "
            "citation. Không dịch tên thuật toán và không bổ sung kiến thức nếu hai nguồn không nói."
        ),
        "expect_agent": True,
        "expect_citations": True,
        "expect_markdown_table": True,
        "min_answer_length": 600,
        "required_answer_term_groups": (
            ("gradient descent",), ("learning rate",), ("momentum",),
            ("bias correction",), ("convergence",),
        ),
    },
    {
        "id": "p3_conflict_and_decision_boundary",
        "documents": ("Tai_lieu_tu_hoc_Machine_Learning", "Cam_nang_thuat_toan_ML_DL", "[Description]_Optimizer.pdf"),
        "rag_only": False,
        "approval_mode": "manual",
        "prompt": (
            "Tôi chỉ có 60 phút và muốn quyết định nên học optimizer nào trước. Trước tiên hãy tìm "
            "bằng chứng từ từng nguồn, tách rõ fact, recommendation và limitation. Nếu nguồn không "
            "đồng thuận thì không được chọn phe âm thầm. Chỉ đưa quyết định cá nhân hóa nếu có dữ "
            "liệu mastery/quiz liên quan; nếu không, đề xuất một diagnostic action và nêu confidence."
        ),
        "expect_agent": True,
        "expect_citations": True,
        "expect_learning_decision": True,
        "expect_approval": True,
        "min_answer_length": 400,
        "required_answer_term_groups": (
            ("diagnostic", "chẩn đoán"),
            ("confidence", "độ tin cậy"),
            ("optimizer", "sgd", "momentum", "rmsprop", "adam"),
        ),
    },
)


async def _resolve_scope(user_id: UUID, workspace_id: UUID) -> tuple[str, UUID, dict[str, UUID]]:
    async with AsyncSessionLocal() as session:
        user = await session.get(User, user_id)
        if user is None or not user.is_active:
            raise RuntimeError(f"Active user not found: {user_id}")
        session_id = await session.scalar(
            select(RefreshToken.id)
            .where(RefreshToken.user_id == user_id)
            .where(RefreshToken.revoked_at.is_(None))
            .where(RefreshToken.expires_at > datetime.now(timezone.utc))
            .order_by(RefreshToken.created_at.desc())
            .limit(1)
        )
        if session_id is None:
            raise RuntimeError("Sign in before running the evaluation; no active auth session exists")
        rows = list(
            (
                await session.execute(
                    select(Document).where(
                        Document.workspace_id == workspace_id,
                        Document.status.like("READY%"),
                    )
                )
            )
            .scalars()
            .all()
        )
    return user.role_global, session_id, {item.title: item.id for item in rows}


def _resolve_documents(titles: dict[str, UUID], patterns: tuple[str, ...]) -> list[str]:
    resolved: list[str] = []
    for pattern in patterns:
        matches = [(title, doc_id) for title, doc_id in titles.items() if pattern.casefold() in title.casefold()]
        if len(matches) != 1:
            raise RuntimeError(f"Document pattern {pattern!r} matched {len(matches)} documents")
        resolved.append(str(matches[0][1]))
    return resolved


def _parse_sse(lines: list[str]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    event_type: str | None = None
    for line in lines:
        if line.startswith("event:"):
            event_type = line.partition(":")[2].strip()
        elif line.startswith("data:") and event_type:
            try:
                data = json.loads(line.partition(":")[2].strip())
            except json.JSONDecodeError as exc:
                data = {"parse_error": str(exc), "raw": line[:500]}
            events.append({"type": event_type, "data": data})
    return events


def _answer_from(events: list[dict[str, Any]]) -> str:
    replacements = [item["data"].get("content", "") for item in events if item["type"] == "replace_response"]
    if replacements:
        return replacements[-1]
    return "".join(item["data"].get("content", "") for item in events if item["type"] == "token")


def _audit(case: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any]:
    answer = _answer_from(events)
    citations_events = [item for item in events if item["type"] == "citations"]
    citations = citations_events[-1]["data"].get("citations", []) if citations_events else []
    terminals = [item for item in events if item["type"] in {"completed", "failed"}]
    terminal = terminals[-1] if terminals else None
    terminal_payload = (terminal or {}).get("data", {}).get("payload", {})
    markers = [int(value) for value in re.findall(r"\[(\d+)]", answer)]
    cited_indices = {
        int(item.get("display_index"))
        for item in citations
        if item.get("display_index") is not None
    }
    invalid_markers = sorted({value for value in markers if value not in cited_indices})
    errors = [item["data"] for item in events if item["type"] == "error"]
    checks = {
        "one_terminal_event": len(terminals) == 1,
        "no_error_event": not errors,
        "saved_once": sum(item["type"] == "saved" for item in events) == 1,
        "done_once": sum(item["type"] == "done" for item in events) == 1,
        "answer_nonempty": bool(answer.strip()),
        "agent_started": (not case["expect_agent"]) or any(item["type"] == "run_started" for item in events),
        "citation_contract": not invalid_markers,
        "expected_citations": (not case.get("expect_citations")) or bool(citations),
        "terminal_not_failed": bool(terminal) and terminal["type"] != "failed",
        "answer_not_truncated": _answer_structure_complete(answer),
    }
    minimum_length = int(case.get("min_answer_length") or 0)
    if minimum_length:
        checks["minimum_answer_length"] = len(answer.strip()) >= minimum_length
    required_groups = tuple(case.get("required_answer_term_groups") or ())
    if required_groups:
        normalized_answer = answer.casefold()
        checks["required_answer_coverage"] = all(
            any(term.casefold() in normalized_answer for term in group)
            for group in required_groups
        )
    if case.get("expect_limitation"):
        normalized = answer.casefold()
        checks["explicit_limitation"] = terminal_payload.get("status") == "refused" or any(
            phrase in normalized
            for phrase in (
                "không đủ",
                "chưa có đủ",
                "không chứa",
                "không có tài liệu",
                "chưa xác minh",
                "không thể",
                "từ chối",
                "hạn chế",
            )
        )
    if case.get("expect_learning_decision"):
        checks["learning_decision_emitted"] = any(
            item["type"] == "learning_decision" for item in events
        )
    if case.get("expect_approval"):
        checks["approval_emitted"] = any(
            item["type"] == "approval_required" for item in events
        )
    if case.get("forbid_learning_decision"):
        checks["no_learning_decision"] = not any(
            item["type"] == "learning_decision" for item in events
        )
    forbidden_terms = tuple(case.get("forbidden_answer_terms") or ())
    if forbidden_terms:
        normalized_answer = answer.casefold()
        checks["no_forbidden_answer_terms"] = not any(
            term.casefold() in normalized_answer for term in forbidden_terms
        )
    if case.get("expect_markdown_table"):
        checks["valid_markdown_table"] = bool(
            re.search(r"(?m)^\|[^\n]+\|\s*$\n^\|\s*:?-{3,}", answer)
        )
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "event_counts": dict(Counter(item["type"] for item in events)),
        "terminal_type": terminal["type"] if terminal else None,
        "terminal_status": terminal_payload.get("status"),
        "run_id": next((item["data"].get("run_id") for item in events if item["type"] == "run_started"), None),
        "answer": answer,
        "answer_length": len(answer),
        "citation_count": len(citations),
        "citation_indices": sorted(cited_indices),
        "invalid_markers": invalid_markers,
        "errors": errors,
        "has_learning_decision": any(item["type"] == "learning_decision" for item in events),
        "has_approval_required": any(item["type"] == "approval_required" for item in events),
    }


def _answer_structure_complete(answer: str) -> bool:
    value = (answer or "").strip()
    if len(value) < 20 or value.endswith(("(", "[", "{", ":", ";", ",", "-", "/", "\\")):
        return False
    if value.count("```") % 2 or value.count("**") % 2:
        return False
    pairs = {")": "(", "]": "[", "}": "{"}
    opening = set(pairs.values())
    stack: list[str] = []
    escaped = False
    for character in value:
        if escaped:
            escaped = False
            continue
        if character == "\\":
            escaped = True
            continue
        if character in opening:
            stack.append(character)
        elif character in pairs:
            if not stack or stack.pop() != pairs[character]:
                return False
    return not stack


async def _run_case(
    client: httpx.AsyncClient,
    *,
    base_url: str,
    headers: dict[str, str],
    workspace_id: UUID,
    case: dict[str, Any],
    document_ids: list[str],
) -> dict[str, Any]:
    conversation = await client.post(
        f"{base_url}/api/v1/chat/workspaces/{workspace_id}/conversations",
        headers=headers,
        json={"title": f"Complex smoke: {case['id']}"},
    )
    conversation.raise_for_status()
    conversation_id = conversation.json()["id"]
    payload = {
        "question": case["prompt"],
        "workspace_id": str(workspace_id),
        "conversation_id": conversation_id,
        "document_ids": document_ids,
        "top_k": 12,
        "model": "auto",
        "rag_only": case["rag_only"],
        "llm_only": False,
        "execution_mode": "multi_agent",
        "agent_variant": "p3",
        "max_agent_steps": 16,
        "max_replans": 2,
        "approval_mode": case["approval_mode"],
    }
    started = time.perf_counter()
    lines: list[str] = []
    async with client.stream(
        "POST",
        f"{base_url}/api/v1/chat/stream",
        headers=headers,
        json=payload,
    ) as response:
        response.raise_for_status()
        async for line in response.aiter_lines():
            lines.append(line)
    events = _parse_sse(lines)
    audit = _audit(case, events)
    return {
        "case_id": case["id"],
        "prompt": case["prompt"],
        "conversation_id": conversation_id,
        "document_ids": document_ids,
        "latency_ms": round((time.perf_counter() - started) * 1000),
        **audit,
    }


async def run(args: argparse.Namespace) -> Path:
    user_id = UUID(args.user_id)
    workspace_id = UUID(args.workspace_id)
    role, session_id, titles = await _resolve_scope(user_id, workspace_id)
    token = create_access_token(str(user_id), role, str(session_id))
    selected = [case for case in CASES if not args.case or case["id"] in args.case]
    unknown = set(args.case or ()) - {case["id"] for case in CASES}
    if unknown:
        raise RuntimeError(f"Unknown cases: {sorted(unknown)}")

    output_dir = Path(args.output_dir) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_dir.mkdir(parents=True, exist_ok=False)
    results: list[dict[str, Any]] = []
    timeout = httpx.Timeout(args.timeout_seconds, connect=30.0)
    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        for case in selected:
            print(f"RUN {case['id']}", flush=True)
            try:
                result = await _run_case(
                    client,
                    base_url=args.base_url.rstrip("/"),
                    headers={"Authorization": f"Bearer {token}"},
                    workspace_id=workspace_id,
                    case=case,
                    document_ids=_resolve_documents(titles, case["documents"]),
                )
            except Exception as exc:
                result = {
                    "case_id": case["id"],
                    "prompt": case["prompt"],
                    "passed": False,
                    "harness_error": f"{type(exc).__name__}: {exc}",
                }
            results.append(result)
            print(
                f"DONE {case['id']} passed={result['passed']} "
                f"status={result.get('terminal_status')} latency_ms={result.get('latency_ms')}",
                flush=True,
            )

    predictions_path = output_dir / "complex_prompt_predictions.jsonl"
    predictions_path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in results),
        encoding="utf-8",
    )
    summary = {
        "schema_version": "complex-prompt-smoke:v1",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "user_id": str(user_id),
        "workspace_id": str(workspace_id),
        "case_count": len(results),
        "pass_count": sum(bool(item.get("passed")) for item in results),
        "fail_count": sum(not bool(item.get("passed")) for item in results),
        "results": [
            {key: value for key, value in item.items() if key != "answer"}
            for item in results
        ],
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return output_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--user-id", default=str(DEFAULT_USER_ID))
    parser.add_argument("--workspace-id", default=str(DEFAULT_WORKSPACE_ID))
    parser.add_argument("--case", action="append", choices=[case["id"] for case in CASES])
    parser.add_argument("--timeout-seconds", type=float, default=900.0)
    parser.add_argument("--output-dir", default="evaluation/results/complex_prompt_smoke")
    return parser.parse_args()


if __name__ == "__main__":
    try:
        print(asyncio.run(run(parse_args())))
    except (RuntimeError, ValueError) as exc:
        raise SystemExit(f"ERROR: {exc}") from None
