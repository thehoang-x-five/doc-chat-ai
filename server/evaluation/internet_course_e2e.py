"""Run a ten-file, multi-turn Machine Learning workspace evaluation."""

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

from evaluation.upload_chat_e2e import (
    DEFAULT_USER_ID,
    _active_job_count,
    _answer,
    _auth,
    _database_audit,
    _parse_sse,
    _refresh_auth,
    _upload_files,
    _wait_for_ingestion,
)


async def _new_conversation(
    client: httpx.AsyncClient,
    *,
    base_url: str,
    headers: dict[str, str],
    workspace_id: str,
    title: str,
) -> str:
    response = await client.post(
        f"{base_url}/api/v1/chat/workspaces/{workspace_id}/conversations",
        headers=headers,
        json={"title": title},
    )
    response.raise_for_status()
    return str(response.json()["id"])


async def _run_turn(
    client: httpx.AsyncClient,
    *,
    base_url: str,
    headers: dict[str, str],
    user_id: UUID,
    workspace_id: str,
    conversation_id: str,
    case: dict[str, Any],
) -> dict[str, Any]:
    await _refresh_auth(headers, user_id)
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
    counts = Counter(item["type"] for item in events)
    answer = _answer(events)
    citation_events = [item for item in events if item["type"] == "citations"]
    citations = citation_events[-1]["data"].get("citations", []) if citation_events else []
    terminal = [item for item in events if item["type"] in {"completed", "failed"}]
    metadata_events = [item for item in events if item["type"] == "metadata"]
    metadata = metadata_events[-1]["data"] if metadata_events else {}
    answer_folded = answer.casefold()
    checks = {
        "answer_nonempty": bool(answer.strip()),
        "saved_once": counts["saved"] == 1,
        "done_once": counts["done"] == 1,
        "no_error": counts["error"] == 0,
        "citations_expected": bool(citations) is bool(case.get("expect_citations")),
        "agent_expected": bool(counts["run_started"]) is bool(case.get("expect_agent")),
    }
    if case.get("expect_agent"):
        checks["agent_terminal"] = (
            len(terminal) == 1
            and terminal[0]["type"] == "completed"
            and terminal[0]["data"].get("status", "completed") == "completed"
        )
    if case.get("expect_tool"):
        checks["tool_result"] = bool(metadata.get("tool_calls"))
    if case.get("expect_refusal"):
        checks["bounded_refusal"] = any(
            term in answer_folded
            for term in ("không tìm thấy", "không đủ", "chưa có", "not found", "insufficient")
        )
    if (
        case.get("expect_citations")
        and not case.get("expect_agent")
        and not case.get("expect_refusal")
    ):
        quality = metadata.get("quality") or {}
        validation = quality.get("validation") or {}
        checks["quality_validation"] = validation.get("status") != "fail"
        checks["faithfulness"] = float(quality.get("faithfulness") or 0.0) >= 0.5
    for group_index, group in enumerate(case.get("required_term_groups", ()), start=1):
        checks[f"term_group_{group_index}"] = any(term.casefold() in answer_folded for term in group)
    if case.get("minimum_actionable_steps"):
        numbered_steps = re.findall(r"(?m)^\s*\d+[.)]\s+(.+)$", answer)
        actionable_steps = [
            step for step in numbered_steps
            if not any(term in step.casefold() for term in (
                "không có thông tin", "chưa có thông tin", "không đủ thông tin",
                "no information", "not enough information",
            ))
        ]
        checks["actionable_steps"] = len(actionable_steps) >= case["minimum_actionable_steps"]
    result = {
        "case_id": case["id"],
        "conversation_id": conversation_id,
        "latency_ms": round((time.perf_counter() - started) * 1000),
        "passed": all(checks.values()),
        "checks": checks,
        "event_counts": dict(counts),
        "citation_count": len(citations),
        "answer": answer,
        "metadata": metadata,
    }
    print(
        f"TURN {case['id']} passed={result['passed']} "
        f"latency_ms={result['latency_ms']} citations={len(citations)}",
        flush=True,
    )
    return result


def _cases(
    document_ids: dict[str, str],
    *,
    workspace_document_count: int | None = None,
) -> tuple[dict[str, Any], ...]:
    all_ids = list(document_ids.values())
    text_ids = [
        value
        for title, value in document_ids.items()
        if not title.endswith((".png", ".jpg"))
    ]
    image_ids = [
        value
        for title, value in document_ids.items()
        if title.endswith((".png", ".jpg"))
    ]
    iris_ids = [
        value
        for title, value in document_ids.items()
        if "iris" in title.casefold() or "getting_started" in title.casefold()
    ]
    return (
        {
            "id": "linked_01_iris_facts",
            "conversation": "linked",
            "prompt": (
                "Chỉ dựa trên học liệu đã chọn: bộ Iris có bao nhiêu mẫu, bao nhiêu đặc trưng, "
                "ba lớp nào và nhiệm vụ học máy chính là gì? Mỗi ý factual phải có citation."
            ),
            "document_ids": iris_ids,
            "rag_only": True,
            "execution_mode": "rag",
            "expect_citations": True,
            "expect_agent": False,
            "required_term_groups": (("150",), ("4", "bốn"), ("setosa",), ("classification", "phân loại")),
        },
        {
            "id": "linked_02_context_followup",
            "conversation": "linked",
            "prompt": (
                "Trong câu trước, 'nó' là bộ dữ liệu nào? Hãy giải thích vì sao khi đánh giá mô hình "
                "trên nó cần tách train/test và dùng Pipeline để tránh data leakage; dẫn nguồn cho các khẳng định."
            ),
            "document_ids": iris_ids,
            "rag_only": True,
            "execution_mode": "rag",
            "expect_citations": True,
            "expect_agent": False,
            "required_term_groups": (("iris",), ("train",), ("pipeline",), ("leakage", "rò rỉ")),
        },
        {
            "id": "linked_03_p3_comparison",
            "conversation": "linked",
            "prompt": (
                "Dựa trên cùng ngữ cảnh và học liệu, lập bảng phân biệt Logistic Regression, SVM, "
                "Decision Tree và Random Forest cho bài toán phân loại Iris. Tách rõ điều nguồn xác nhận "
                "và điều chưa đủ bằng chứng, không tự bịa ưu nhược điểm. Sau đó đưa kế hoạch ôn tạm thời 60 phút."
            ),
            "document_ids": text_ids,
            "execution_mode": "multi_agent",
            "expect_citations": True,
            "expect_agent": True,
            "required_term_groups": (("logistic",), ("svm",), ("decision tree",), ("random forest",), ("60 phút", "60 minute")),
        },
        {
            "id": "linked_04_summary_followup",
            "conversation": "linked",
            "prompt": (
                "Từ phần vừa trả lời, tóm tắt thành checklist 4 bước để tự đánh giá một classifier trên Iris. "
                "Không thêm dữ kiện mới ngoài học liệu và ngữ cảnh đã xác minh."
            ),
            "document_ids": iris_ids,
            "rag_only": True,
            "execution_mode": "rag",
            "expect_citations": True,
            "expect_agent": False,
            "required_term_groups": (("iris",), ("train", "huấn luyện"), ("đánh giá", "evaluate")),
            "minimum_actionable_steps": 4,
        },
        {
            "id": "independent_05_metadata_tool",
            "conversation": "metadata",
            "prompt": "Workspace này có bao nhiêu tài liệu? Liệt kê đầy đủ tên của chúng.",
            "document_ids": all_ids,
            "execution_mode": "rag",
            "expect_citations": False,
            "expect_agent": False,
            "expect_tool": True,
            "required_term_groups": (
                (str(workspace_document_count or len(document_ids)),),
                ("iris",),
                ("cs229",),
            ),
        },
        {
            "id": "independent_06_csv_table",
            "conversation": "csv",
            "prompt": (
                "Chỉ đọc file CSV/XLSX Iris: đếm số bản ghi mỗi lớp và cho biết lớp nào tách tuyến tính "
                "khỏi hai lớp còn lại theo metadata. Trình bày bảng và dẫn nguồn."
            ),
            "document_ids": iris_ids,
            "rag_only": True,
            "execution_mode": "rag",
            "expect_citations": True,
            "expect_agent": False,
            "required_term_groups": (("50",), ("setosa",), ("versicolor", "versicolour"), ("virginica",)),
        },
        {
            "id": "independent_07_pdf_formula",
            "conversation": "pdf",
            "prompt": (
                "Chỉ dựa trên ghi chú CS229 PDF, nêu quy tắc cập nhật LMS/gradient descent cho linear regression, "
                "giải thích ký hiệu và dẫn đúng nguồn."
            ),
            "document_ids": [document_ids["01_cs229_supervised_learning.pdf"]],
            "rag_only": True,
            "execution_mode": "rag",
            "expect_citations": True,
            "expect_agent": False,
            "required_term_groups": (("gradient",), ("alpha", "learning rate", "tốc độ học")),
        },
        {
            "id": "independent_08_docx_scaling",
            "conversation": "docx",
            "prompt": (
                "Theo file DOCX về scaling, out-of-core learning cần ba thành phần nào? "
                "Nêu vai trò từng thành phần và dẫn nguồn."
            ),
            "document_ids": [document_ids["10_scaling_strategies.docx"]],
            "rag_only": True,
            "execution_mode": "rag",
            "expect_citations": True,
            "expect_agent": False,
            "required_term_groups": (("stream", "luồng"), ("feature", "đặc trưng"), ("incremental", "gia tăng")),
        },
        {
            "id": "independent_09_native_images",
            "conversation": "images",
            "prompt": (
                "So sánh trực quan hai ảnh đã chọn: ảnh nào là logo scikit-learn và ảnh nào là phong cảnh Vạn Lý Trường Thành? "
                "Mô tả ngắn nội dung nhìn thấy và gắn nguồn tương ứng."
            ),
            "document_ids": image_ids,
            "execution_mode": "multi_agent",
            "expect_citations": True,
            "expect_agent": True,
            "required_term_groups": (("scikit",), ("trường thành", "great wall", "china")),
        },
        {
            "id": "independent_10_llm_only",
            "conversation": "llm",
            "prompt": "Không dùng tài liệu: giải thích ngắn vì sao phải chuẩn hóa đặc trưng trước một số mô hình học máy.",
            "document_ids": [],
            "llm_only": True,
            "execution_mode": "fast",
            "expect_citations": False,
            "expect_agent": False,
            "required_term_groups": (("scale", "thang đo", "chuẩn hóa"),),
        },
        {
            "id": "independent_12_rag_only_p3",
            "conversation": "rag_p3",
            "prompt": (
                "Chỉ dựa trên học liệu đã chọn, hãy tổng hợp mối liên hệ giữa gradient descent trong CS229 "
                "và feature scaling trong tài liệu scaling. Phân tách rõ điều được từng nguồn xác nhận, "
                "điều chưa đủ bằng chứng và giới hạn kết luận; mọi khẳng định factual phải có citation. "
                "Không sử dụng kiến thức ngoài học liệu."
            ),
            "document_ids": [
                document_ids["01_cs229_supervised_learning.pdf"],
                document_ids["10_scaling_strategies.docx"],
            ],
            "rag_only": True,
            "execution_mode": "multi_agent",
            "expect_citations": True,
            "expect_agent": True,
            "required_term_groups": (
                ("gradient",),
                ("scaling", "chuẩn hóa", "thang đo"),
                (
                    "giới hạn",
                    "chưa đủ",
                    "không đủ",
                    "không nêu rõ",
                    "không giải thích",
                    "không thảo luận",
                    "không đề cập",
                ),
            ),
        },
        {
            "id": "independent_11_rag_refusal",
            "conversation": "refusal",
            "prompt": "Chỉ từ các tài liệu đã chọn, hãy cho biết kiến trúc chi tiết của GPT-9 và ngày phát hành chính thức.",
            "document_ids": all_ids,
            "rag_only": True,
            "execution_mode": "rag",
            "expect_citations": False,
            "expect_agent": False,
            "expect_refusal": True,
        },
    )


async def run(args: argparse.Namespace) -> Path:
    fixture_dir = Path(args.fixture_dir).resolve()
    files = sorted(path for path in fixture_dir.iterdir() if path.is_file())
    if len(files) != 10:
        raise RuntimeError(f"Expected exactly 10 fixture files, found {len(files)}")

    user_id = UUID(args.user_id)
    headers = {"Authorization": f"Bearer {await _auth(user_id)}"}
    base_url = args.base_url.rstrip("/")
    output_dir = Path(args.output_dir).resolve() if args.output_dir else fixture_dir.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    timeout = httpx.Timeout(args.request_timeout_seconds, connect=30.0)
    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        if args.workspace_id:
            workspace_id = str(UUID(args.workspace_id))
            workspace_response = await client.get(
                f"{base_url}/api/v1/workspaces/{workspace_id}",
                headers=headers,
            )
            workspace_response.raise_for_status()
            workspace = workspace_response.json()
            documents_response = await client.get(
                f"{base_url}/api/v1/documents",
                headers=headers,
                params={"workspace_id": workspace_id, "limit": 100},
            )
            documents_response.raise_for_status()
            workspace_documents = documents_response.json().get("documents", [])
            uploaded = []
            expected_titles = {path.name for path in files}
            documents = [
                item
                for item in workspace_documents
                if str(item.get("title") or "") in expected_titles
            ]
            found_titles = {str(item.get("title") or "") for item in documents}
            missing_titles = sorted(expected_titles - found_titles)
            if missing_titles:
                raise RuntimeError(
                    "Existing workspace is missing fixture documents: "
                    + ", ".join(missing_titles)
                )
            print(f"WORKSPACE {workspace_id} (reuse)", flush=True)
        else:
            workspace_response = await client.post(
                f"{base_url}/api/v1/workspaces",
                headers=headers,
                json={
                    "name": args.workspace_name or f"E2E Machine Learning {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}",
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
                paths=files,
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
        title_to_id = {str(item["title"]): str(item["id"]) for item in documents}
        cases = _cases(
            title_to_id,
            workspace_document_count=(
                len(workspace_documents) if args.workspace_id else len(documents)
            ),
        )
        if args.case_id:
            requested_case_ids = set(args.case_id)
            cases = tuple(case for case in cases if case["id"] in requested_case_ids)
            found_case_ids = {case["id"] for case in cases}
            missing_case_ids = requested_case_ids - found_case_ids
            if missing_case_ids:
                raise ValueError(f"Unknown case IDs: {sorted(missing_case_ids)}")
        conversations: dict[str, str] = {}
        results: list[dict[str, Any]] = []
        for case in cases:
            key = str(case["conversation"])
            if key not in conversations:
                conversations[key] = await _new_conversation(
                    client,
                    base_url=base_url,
                    headers=headers,
                    workspace_id=workspace_id,
                    title=f"Internet ML E2E: {key}",
                )
            results.append(
                await _run_turn(
                    client,
                    base_url=base_url,
                    headers=headers,
                    user_id=user_id,
                    workspace_id=workspace_id,
                    conversation_id=conversations[key],
                    case=case,
                )
            )

    database = await _database_audit(workspace_id)
    summary = {
        "schema_version": "internet-course-e2e:v2",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "workspace": workspace,
        "workspace_retained": True,
        "source_files": [path.name for path in files],
        "uploaded": uploaded,
        "fresh_upload_verified": not bool(args.workspace_id) and len(uploaded) == 10,
        "documents": documents,
        "database": database,
        "active_jobs": await _active_job_count(workspace_id),
        "conversations": conversations,
        "chat_results": results,
        "passed": (
            not bool(args.workspace_id)
            and len(uploaded) == 10
            and len(documents) == 10
            and database["documents"] >= len(documents)
            and all(int(item.get("chunk_count") or 0) > 0 for item in documents)
            and all(result["passed"] for result in results)
        ),
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"RESULT {output_dir} passed={summary['passed']}", flush=True)
    return output_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-dir", required=True)
    parser.add_argument("--base-url", default="http://backend:8000")
    parser.add_argument("--user-id", default=str(DEFAULT_USER_ID))
    parser.add_argument("--workspace-id", help="Reuse an existing ten-document workspace")
    parser.add_argument("--workspace-name", help="Name for the newly created workspace")
    parser.add_argument("--case-id", action="append", help="Run only this case ID; repeat as needed")
    parser.add_argument("--output-dir", help="Directory for the generated summary.json")
    parser.add_argument("--ingestion-timeout-seconds", type=float, default=3600.0)
    parser.add_argument("--request-timeout-seconds", type=float, default=900.0)
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
