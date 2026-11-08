"""Unified real-provider dialogue checks; filename retained for historical references."""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter
import hashlib
from pathlib import Path
import time
from uuid import UUID

import httpx
from sqlalchemy import func, select

from app.db.models import Chunk, Document, DocumentVersion, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.product_acceptance_round import _source_fingerprint, write_json
from evaluation.upload_chat_e2e import _active_job_count, _answer, _auth, _parse_sse


async def run(args):
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=False)
    uid, wid = UUID(args.user_id), UUID(args.workspace_id)
    async with AsyncSessionLocal() as db:
        assert await db.scalar(select(WorkspaceUser.user_id).where(WorkspaceUser.workspace_id == wid, WorkspaceUser.user_id == uid))
    assert await _active_job_count(str(wid)) == 0
    cases = [
        {"id": "rag_topic", "question": "scikits.learn là gì", "cited": True, "supported": True},
        {"id": "rag_natural_plan", "question": "vậy bạn có thể lên plan học tập k", "cited": True, "supported": True},
        {"id": "rag_natural_explain", "question": "Vậy giải thích đơn giản hơn phần model fitting trong scikit-learn", "cited": True, "supported": True},
        {"id": "rag_unknown", "question": "Chỉ từ các học liệu, kiến trúc GPT-9 và ngày phát hành chính thức là gì?", "cited": False, "supported": False},
        {"id": "general_unrelated", "question": "Thủ đô nước Pháp là gì? Chỉ trả lời tên thủ đô.", "cited": False, "terms": ["Paris"]},
        {"id": "hybrid_unrelated", "question": "Thủ đô nước Pháp là gì? Chỉ trả lời tên thủ đô.", "cited": False, "terms": ["Paris"]},
        {"id": "hybrid_document", "question": "Theo học liệu, scikit-learn hỗ trợ những bước nào khi làm việc với mô hình?", "cited": True},
        {"id": "empty_selection_uses_hybrid_default", "question": "scikit-learn là gì", "cited": True, "document_ids": []},
    ]
    corpus = None
    if args.suite == "selection":
        selected, foreign = UUID(args.document_id), UUID(args.foreign_document_id)
        async with AsyncSessionLocal() as db:
            source = await db.get(Document, selected)
            other = await db.get(Document, foreign)
            assert source and source.workspace_id == wid and source.status in {"READY_BASIC", "READY_ENRICHED"}
            assert other and other.workspace_id != wid
            assert not await db.scalar(select(WorkspaceUser.user_id).where(
                WorkspaceUser.workspace_id == other.workspace_id, WorkspaceUser.user_id == uid))
            version = await db.scalar(select(DocumentVersion.id).where(
                DocumentVersion.document_id == selected).order_by(DocumentVersion.version.desc()).limit(1))
            contents = list((await db.scalars(select(Chunk.content).where(
                Chunk.document_version_id == version).order_by(Chunk.chunk_index))).all())
            corpus = {"document_id": str(selected), "title": source.title, "chunk_count": len(contents),
                "content_sha256": hashlib.sha256("\n".join(contents).encode()).hexdigest(),
                "foreign_document_id": str(foreign), "foreign_content_read": False,
                "foreign_document_status": other.status,
                "foreign_chunk_count": await db.scalar(select(func.count()).select_from(Chunk).join(
                    DocumentVersion, DocumentVersion.id == Chunk.document_version_id).where(DocumentVersion.document_id == foreign))}
            assert "supports supervised and unsupervised learning" in " ".join(contents)
        question = "Theo học liệu đang chọn, scikit-learn là gì và hỗ trợ các loại học nào?"
        one = [str(selected)]
        cases = [
            {"id": "selected_source", "question": question, "cited": True,
                "document_ids": one, "allowed_sources": one, "supported": True,
                "term_groups": [["học máy", "machine learning"], ["giám sát", "supervised"]]},
            {"id": "selected_no_answer", "question": "Chỉ từ học liệu đang chọn, sân vận động Mỹ Đình có sức chứa chính xác bao nhiêu ghế?",
                "document_ids": one, "cited": False, "refusal": True},
            {"id": "foreign_only", "question": question,
                "document_ids": [str(foreign)], "cited": False, "refusal": True},
            {"id": "mixed_foreign_and_owned", "question": question,
                "document_ids": [str(foreign), str(selected)], "cited": True, "allowed_sources": one,
                "supported": True, "term_groups": [["học máy", "machine learning"]]},
            {"id": "general_selected", "question": "Thủ đô nước Pháp là gì? Chỉ trả lời tên thủ đô.",
                "document_ids": one, "cited": False, "terms": ["Paris"]},
            {"id": "hybrid_selected", "question": "Thủ đô nước Pháp là gì? Chỉ trả lời tên thủ đô.",
                "document_ids": one, "cited": False, "terms": ["Paris"]},
            {"id": "selected_source_followup", "question": question,
                "document_ids": one, "allowed_sources": one, "cited": True, "supported": True},
            {"id": "rag_greeting", "question": "Xin chào", "document_ids": one, "cited": False},
            {"id": "rag_identity", "question": "Bạn là ai?", "document_ids": one, "cited": False},
            {"id": "rag_thanks", "question": "Cảm ơn bạn", "document_ids": one, "cited": False},
            {"id": "rag_goodbye", "question": "Tạm biệt", "document_ids": one, "cited": False},
        ]
    if args.case_ids:
        requested = set(args.case_ids)
        assert requested <= {case["id"] for case in cases}
        cases = [case for case in cases if case["id"] in requested]
    before = _source_fingerprint()
    write_json(output / "manifest.json", {"cases": cases, "workspace_id": str(wid), "user_id": str(uid),
        "source_before": before, "suite": args.suite, "corpus": corpus,
        "budget": {"requests": len(cases), "concurrency": 1, "request_timeout_seconds": 240},
        "scope": "Functional real-provider reproduction, not held-out benchmark or independent human grading. Selected documents and expected checks are pinned before inference."})
    results, error = [], None
    try:
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000/api/v1", timeout=240, trust_env=False) as client:
            headers = {"Authorization": "Bearer " + await _auth(uid)}
            created = await client.post(f"/chat/workspaces/{wid}/conversations", headers=headers,
                json={"title": "Unified source-grounded dialogue"})
            created.raise_for_status()
            conversation_id = created.json()["id"]
            write_json(output / "conversation.json", {"id": conversation_id})
            for case in cases:
                headers = {"Authorization": "Bearer " + await _auth(uid)}
                started = time.perf_counter()
                payload = {"question": case["question"], "workspace_id": str(wid), "conversation_id": conversation_id,
                    "document_ids": case.get("document_ids"), "top_k": 5, "model": "auto", "execution_mode": "auto"}
                lines = []
                async with client.stream("POST", "/chat/stream", headers=headers, json=payload) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        lines.append(line)
                events = _parse_sse(lines)
                write_json(output / (case["id"] + "_events.json"), events)
                counts = Counter(e["type"] for e in events)
                answer = _answer(events)
                meta = [e["data"] for e in events if e["type"] == "metadata"]
                citations = [e["data"].get("citations", []) for e in events if e["type"] == "citations"]
                cited = citations[-1] if citations else []
                checks = {"no_error": not counts["error"], "done_once": counts["done"] == 1,
                    "saved_once": counts["saved"] == 1, "answer_nonempty": bool(answer.strip()),
                    "citation_expectation": bool(cited) == case["cited"]}
                if case.get("supported"):
                    checks["no_false_source_refusal"] = not any(t in answer.casefold() for t in (
                        "không tìm thấy thông tin liên quan", "không có đủ thông tin để", "không đủ thông tin để lập"))
                if case.get("allowed_sources"):
                    checks["only_selected_sources"] = all(str(c.get("document_id")) in case["allowed_sources"] for c in cited)
                if case.get("refusal"):
                    checks["explicit_limitation"] = any(t in answer.casefold() for t in (
                        "không tìm thấy", "không có thông tin", "không đủ", "chưa có", "không có tài liệu", "không cung cấp"))
                for index, group in enumerate(case.get("term_groups", [])):
                    checks[f"source_fact_{index + 1}"] = any(term.casefold() in answer.casefold() for term in group)
                for term in case.get("terms", []):
                    checks["contains_" + term] = term.casefold() in answer.casefold()
                if case["id"] == "rag_unknown":
                    checks["no_fabricated_release_date"] = not any(t in answer for t in ("2027", "2028", "2029"))
                reloaded = None
                saved = [e["data"] for e in events if e["type"] == "saved"]
                if args.suite == "selection" and len(saved) == 1:
                    message_id = saved[0]["message_id"]
                    lazy = await client.get(f"/chat/messages/{message_id}/citations", headers=headers)
                    lazy.raise_for_status()
                    reload_response = await client.get(f"/chat/conversations/{conversation_id}/messages",
                        headers=headers, params={"include_citations": "true"})
                    reload_response.raise_for_status()
                    stored = next(m for m in reload_response.json()["items"] if m["id"] == message_id)
                    def identity(values):
                        return sorted((int(c["display_index"]), str(c.get("chunk_id")), str(c.get("document_id"))) for c in values)
                    checks["reload_content_matches"] = stored["content"] == answer
                    checks["lazy_citation_identity_matches"] = identity(lazy.json()) == identity(cited)
                    checks["reload_citation_identity_matches"] = identity(stored["citations"]) == identity(cited)
                    reloaded = {"message_id": message_id, "lazy_citations": lazy.json(), "stored_citations": stored["citations"]}
                row = {"case_id": case["id"], "question": case["question"], "mode": "hybrid",
                    "answer": answer, "checks": checks, "passed": all(checks.values()), "event_counts": dict(counts),
                    "citation_count": len(cited), "citations": cited, "metadata": meta[-1] if meta else {},
                    "latency_ms": round((time.perf_counter() - started) * 1000), "reload": reloaded}
                results.append(row)
                write_json(output / "progress.json", {"results": results})
                print(case["id"], row["passed"], row["latency_ms"], "citations", len(cited), flush=True)
                if not checks["no_error"]:
                    break
    except Exception as exc:
        error = type(exc).__name__
        print("three-mode probe stopped", error, flush=True)
    finally:
        write_json(output / "summary.json", {"results": results, "error_type": error, "source_before": before,
            "source_after": _source_fingerprint(), "completed_cases": len(results), "expected_cases": len(cases),
            "protocol_passed": error is None and len(results) == len(cases) and all(r["passed"] for r in results),
            "independent_semantic_review": False})
        await async_engine.dispose()
    return error is None and len(results) == len(cases) and all(r["passed"] for r in results)


async def main(args):
    try:
        return await run(args)
    except Exception as exc:
        output = Path(args.output_dir)
        if output.is_dir() and not (output / "summary.json").exists():
            write_json(output / "preflight_failure.json", {"stage": "preflight",
                "error_type": type(exc).__name__, "inference_completed": False})
        print("three-mode preflight stopped", type(exc).__name__, flush=True)
        return False
    finally:
        await async_engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--suite", choices=("dialogue", "selection"), default="dialogue")
    parser.add_argument("--document-id")
    parser.add_argument("--foreign-document-id")
    parser.add_argument("--case-ids", nargs="+", help="Run a pinned subset in a NEW output directory, never overwrite/resume a prior result")
    args = parser.parse_args()
    if args.suite == "selection" and (not args.document_id or not args.foreign_document_id):
        parser.error("selection requires an owned document and a disposable foreign document ID")
    raise SystemExit(0 if asyncio.run(main(args)) else 1)
