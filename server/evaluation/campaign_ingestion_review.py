"""Read-only review of the campaign's explicitly owned, fresh upload fixtures."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import re
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import select

from app.db.models import Chunk, Document, DocumentVersion, Job, MultimodalAsset, MultimodalAssetEmbedding
from app.db.session import AsyncSessionLocal, async_engine
from app.core.config import settings
from evaluation.upload_chat_e2e import _auth, _database_audit


async def run(args):
    root = Path(args.run_dir)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    workspace = json.loads((root / "workspace.json").read_text(encoding="utf-8"))
    uploads = json.loads((root / "upload_checkpoint.json").read_text(encoding="utf-8"))
    wid, uid = UUID(workspace["id"]), UUID(manifest["user_id"])
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=False)
    hashes = {row["filename"]: row["sha256"] for row in manifest["fixtures"]}
    rows = []
    async with AsyncSessionLocal() as db:
        jobs = list((await db.scalars(select(Job).where(Job.workspace_id == wid))).all())
        job_review = []
        for job in jobs:
            message = job.error_message or ""
            job_review.append({"id": str(job.id), "type": job.type, "status": job.status,
                "step": job.step, "attempt": job.attempt, "has_error": bool(message),
                "error_sha256": hashlib.sha256(message.encode()).hexdigest() if message else None,
                "error_signals": sorted(set(re.findall(r"\b(?:[A-Z]\w*(?:Error|Exception)|GRAPH_[A-Z_]+|[45]\d{2})\b", message))),
                "started_at": str(job.started_at), "finished_at": str(job.finished_at)})
        for upload in uploads:
            doc = await db.get(Document, UUID(upload["document_id"]))
            assert doc.workspace_id == wid and doc.created_by == uid
            chunks = list((await db.scalars(select(Chunk).join(DocumentVersion)
                .where(DocumentVersion.document_id == doc.id))).all())
            text = "\n".join(chunk.content or "" for chunk in chunks)
            (output / (upload["filename"] + ".extracted.txt")).write_text(text, encoding="utf-8")
            vectors = [chunk.embedding for chunk in chunks if chunk.embedding is not None]
            vector_checks = {"chunks": len(chunks), "vectors": len(vectors),
                "dimensions": sorted(set(len(v) for v in vectors)),
                "all_finite_nonzero": bool(vectors) and all(all(math.isfinite(float(x)) for x in v)
                    and any(float(x) != 0 for x in v) for v in vectors),
                "token_counts": [chunk.token_count for chunk in chunks],
                "chunk_lengths": [len(chunk.content or "") for chunk in chunks]}
            rows.append({"document_id": str(doc.id), "filename": upload["filename"], "status": doc.status,
                "source_checksum_matches": doc.content_checksum_sha256 == hashes[upload["filename"]],
                "vector_checks": vector_checks,
                "locators": [{"page_start": c.page_start, "page_end": c.page_end,
                    "section": c.section_path, "source_metadata": c.source_metadata,
                    "parser": c.parser, "chunk_type": c.chunk_type} for c in chunks]})
        native = list((await db.scalars(select(MultimodalAssetEmbedding)
            .join(MultimodalAsset, MultimodalAsset.id == MultimodalAssetEmbedding.asset_id)
            .join(DocumentVersion, DocumentVersion.id == MultimodalAsset.document_version_id)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(Document.workspace_id == wid))).all())
        native_summary = {"count": len(native), "dimensions": sorted(set(len(row.embedding) for row in native)),
            "all_finite_nonzero": bool(native) and all(all(math.isfinite(float(x)) for x in row.embedding)
                and any(float(x) != 0 for x in row.embedding) for row in native)}
    headers = {"Authorization": "Bearer " + await _auth(uid)}
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", trust_env=False, timeout=30) as client:
        for row in rows:
            response = await client.get(f"/api/v1/documents/{row['document_id']}/download", headers=headers)
            row.update(download_status=response.status_code, download_hash_matches=response.is_success
                and hashlib.sha256(response.content).hexdigest() == hashes[row["filename"]])
    status_file = Path(settings.STORAGE_DIR) / "rag_storage" / "workspaces" / str(wid) / ("ws_" + wid.hex) / "kv_store_doc_status.json"
    duplicates = []
    if status_file.is_file():
        statuses = json.loads(status_file.read_text(encoding="utf-8"))
        owned_ids = {row["document_id"] for row in uploads}
        for key, value in statuses.items():
            if not isinstance(value, dict):
                continue
            metadata = value.get("metadata") or {}
            if metadata.get("is_duplicate") and value.get("file_path") in owned_ids:
                original = statuses.get(metadata.get("original_doc_id"), {})
                duplicates.append({"row_id": key, "file_path": value["file_path"],
                    "duplicate_kind": metadata.get("duplicate_kind"), "original_doc_id": metadata.get("original_doc_id"),
                    "original_status": original.get("status")})
    result = {"workspace_id": str(wid), "rows": rows, "jobs": job_review, "native_vectors": native_summary,
        "graph_duplicate_records": duplicates,
        "database_audit": await _database_audit(str(wid)),
        "scope": "Read-only bytes/vector/locator audit of ten synthetic upload fixtures, not full format or semantic acceptance."}
    (output / "review.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    await async_engine.dispose()
    print(json.dumps({"documents": len(rows), "download_matches": sum(row["download_hash_matches"] for row in rows),
        "states": {state: sum(row["status"] == state for row in rows) for state in sorted(set(row["status"] for row in rows))},
        "native_vectors": native_summary, "job_errors": [r for r in job_review if r["has_error"]]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    asyncio.run(run(parser.parse_args()))
