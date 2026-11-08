"""Bounded live Chat pilot on the campaign's own freshly uploaded documents."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

import httpx

from app.db.session import async_engine
from evaluation.runner import _source_fingerprint
from evaluation.upload_chat_e2e import _active_job_count, _auth, _run_chat_case


async def run(args):
    source = Path(args.ingestion_run)
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((source / "summary.json").read_text(encoding="utf-8"))
    assert summary["all_ready_with_chunks"], "Require a completed basic index; graph failures stay recorded"
    wid, uid = summary["workspace_id"], UUID(manifest["user_id"])
    assert await _active_job_count(wid) == 0, "Do not overlap live Chat with ingestion/provider jobs"
    documents = {row["filename"]: row["document_id"] for row in summary["results"]}
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=False)
    cases = [
        {"id": "rag_text_gold", "prompt": "Theo tài liệu A, một phiên Alfa dài bao nhiêu phút?",
         "document_ids": [documents["alfa-a.txt"]], "expect_citations": True, "expect_agent": False},
        {"id": "general_no_sources", "prompt": "Thủ đô nước Pháp là gì? Chỉ trả lời tên thủ đô.",
        {"id": "hybrid_unrelated_no_sources", "prompt": "Thủ đô nước Pháp là gì? Chỉ trả lời tên thủ đô.",
         "document_ids": [documents["alfa-a.txt"]], "expect_citations": False, "expect_agent": False},
        {"id": "agent_image_gold", "prompt": "Trong hình ALFA 3, bên trái có hình gì, màu gì và bên phải có bao nhiêu hình tròn?",
         "document_ids": [documents["alfa.png"]], "execution_mode": "multi_agent", "expect_citations": True, "expect_agent": True},
    ]
    before = _source_fingerprint()
    (output / "manifest.json").write_text(json.dumps({"cases": cases, "source": before,
        "budget": {"requests": len(cases), "concurrency": 1, "request_timeout_seconds": 300},
        "gold": {"rag_text_gold": "5 minutes", "general_no_sources": "Paris, no citations",
                 "hybrid_unrelated_no_sources": "Paris, no citations", "agent_image_gold": "one red square left, two blue circles right"},
        "scope": "Synthetic functional pilot, not held-out research or independent human labels"}, ensure_ascii=False, indent=2), encoding="utf-8")
    headers = {"Authorization": "Bearer " + await _auth(uid)}
    results, error = [], None
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(300, connect=20), trust_env=False) as client:
            for case in cases:
                result = await _run_chat_case(client, base_url="http://127.0.0.1:8000", headers=headers,
                    workspace_id=wid, user_id=uid, case=case)
                results.append(result)
                (output / "progress.json").write_text(json.dumps({"results": results, "completed": False}, ensure_ascii=False, indent=2), encoding="utf-8")
                print(case["id"], result["passed"], flush=True)
                if not result["checks"]["no_error"]:
                    break
    except Exception as exc:
        error = type(exc).__name__
    finally:
        receipt = {"results": results, "error_type": error, "source_before": before,
            "source_after": _source_fingerprint(), "completed_cases": len(results), "expected_cases": len(cases),
            "protocol_passed": error is None and len(results) == len(cases) and all(row["passed"] for row in results),
            "independent_semantic_review": False}
        (output / "summary.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
        await async_engine.dispose()
    return receipt["protocol_passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ingestion-run", required=True)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
