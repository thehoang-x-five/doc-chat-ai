"""Real owned metadata tools; DB-seeded sources are not ingestion evidence."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select

from app.db.models import Document, DocumentVersion
from app.db.session import AsyncSessionLocal, async_engine
from app.services.tools.function_calling_service import FunctionCallingService
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json


async def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    error = None
    ids = []
    try:
        await probe.account("UO")
        await probe.account("UX")
        wid = await probe.workspace("UO", "to145-metadata-" + out.name)
        owner = UUID(probe.accounts["UO"]["id"])
        async with AsyncSessionLocal() as db:
            for title, status, size in [("Acceptance Alpha", "READY", 12),
                                        ("Acceptance Beta", "READY_ENRICHED", 23),
                                        ("Acceptance Archived", "ARCHIVED", 100)]:
                doc = Document(id=uuid4(), workspace_id=UUID(wid), title=title,
                               doc_type="txt", source="upload", status=status)
                db.add(doc)
                await db.flush()
                db.add(DocumentVersion(document_id=doc.id, version=1,
                    original_file_key="acceptance-metadata-only/no-object/" + str(doc.id),
                    mime_type="text/plain", size_bytes=size))
                ids.append(str(doc.id))
            await db.commit()
        commands = [
            ("count_documents", "How many documents are in my library?", "total", 2),
            ("list_documents", "List documents in my library", "total", 2),
            ("search_documents", 'Tìm tài liệu "Acceptance Alpha" trong kho.', "total", 1),
            ("get_document_info", 'Thông tin chi tiết tài liệu "Acceptance Alpha".', "found", True),
            ("get_recent_documents", "Liệt kê tài liệu mới nhất trong kho.", None, None),
            ("get_document_stats", "Thống kê tài liệu trong workspace.", "total_documents", 2),
        ]
        for name, question, field, expected in commands:
            async with AsyncSessionLocal() as db:
                result = await FunctionCallingService(db, UUID(wid)).process_question(question, user_id=owner)
            calls = result.get("tool_calls") or []
            actual = calls[0]["result"] if calls else {}
            correct = len(calls) == 1 and calls[0]["tool"] == name and calls[0]["outcome"] == "success"
            if field:
                correct = correct and actual.get(field) == expected
            if name in {"list_documents", "search_documents", "get_recent_documents"}:
                expected_ids = ids[:1] if name == "search_documents" else ids[:2]
                correct = correct and {d["id"] for d in actual.get("documents", [])} == set(expected_ids)
            if name == "get_document_info":
                correct = correct and actual["document"]["id"] == ids[0]
            if name == "get_document_stats":
                correct = correct and actual["total_size_bytes"] == 35 and actual["total_chunks"] == 0
            evidence = actual.get("evidence", {})
            correct = correct and evidence.get("kind") == "workspace_database" and evidence.get("workspace_id") == wid
            correct = correct and evidence.get("citation_policy") == "database_provenance" and bool(evidence.get("observed_at"))
            correct = correct and result.get("short_circuit") and bool(result.get("answer"))
            correct = correct and result.get("citations") == [] and result.get("context") == ""
            correct = correct and result.get("usage") == {"prompt_tokens": 0, "completion_tokens": 0}
            probe.record("metadata_" + name, ["TOOL-01"], correct,
                         evidence_kind="INTEGRATION (real PostgreSQL, in-process router)",
                         tool=name, labelled_fixture=True)
        for actor in ("UO", "UX", None):
            for route in ("/documents/count", "/documents/list", "/documents/search?query=Acceptance",
                          "/documents/recent", "/documents/stats"):
                suffix = "&" if "?" in route else "?"
                code, payload = await probe.request(actor, "GET", f"/tools{route}{suffix}workspace_id={wid}")
                okay = code == 200 if actor == "UO" else code in (401, 403, 404)
                if actor == "UO" and route == "/documents/count":
                    okay = okay and payload.get("total") == 2
                probe.record(f"metadata_http_{actor}_{route}", ["TOOL-01"], okay, http_status=code)
        async with AsyncSessionLocal() as db:
            remaining = list((await db.scalars(select(Document.id).where(Document.id.in_([UUID(i) for i in ids])))).all())
        probe.record("denied_reads_preserve_all_fixture_rows", ["TOOL-01"], len(remaining) == 3)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        await probe.save(error)
        after = _source_fingerprint()
        write_json(out / "summary.json", {"source_before": before, "source_after": after,
            "error_type": error, "passed": error is None and before == after and bool(probe.results)
                and all(row["status"] == "PASS" for row in probe.results),
            "documents": ids, "fixture_seeded_not_ingested": True, "provider_calls": 0,
            "scope": "Six metadata tools on owned real DB rows, five HTTP tool routes with owner/outsider/anonymous. No upload, generation, browser, semantic or research claim."})
        await async_engine.dispose()
    return error is None and before == after and all(row["status"] == "PASS" for row in probe.results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
