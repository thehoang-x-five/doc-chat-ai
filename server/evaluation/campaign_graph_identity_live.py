"""Two fresh identical-text PPTX sources, real ingestion and scoped deletion."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import time
import traceback
from uuid import UUID, uuid4

import httpx
from sqlalchemy import select

from app.core.config import settings
from app.db.models import Chunk, Document, DocumentVersion
from app.db.session import AsyncSessionLocal, async_engine
from app.services.core.rag.factory import graph_workspace_namespace
from app.storage.object_store import ObjectStore
from evaluation.campaign_ingestion_probe import TEXT_A
from evaluation.runner import _source_fingerprint
from evaluation.upload_chat_e2e import _auth, _refresh_auth


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


async def run(args):
    from pptx import Presentation

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    user_id = UUID(args.user_id)
    headers = {"Authorization": "Bearer " + await _auth(user_id)}
    checks, documents = [], []
    workspace, error, failure_location = None, None, None
    deadline = time.monotonic() + args.timeout

    def check(name, okay, **facts):
        checks.append({"name": name, "passed": bool(okay), **facts})
        print(name, "PASS" if okay else "FAIL", flush=True)
        if not okay:
            raise RuntimeError("Acceptance assertion failed: " + name)

    def graph_rows():
        root = settings.STORAGE_DIR / "rag_storage/workspaces" / workspace["id"] / graph_workspace_namespace(workspace["id"])
        def read(name):
            path = root / f"kv_store_{name}.json"
            return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        return read("doc_status"), read("text_chunks")

    async def snapshot(document_id):
        async with AsyncSessionLocal() as db:
            doc = await db.get(Document, UUID(document_id))
            version = (await db.execute(select(DocumentVersion).where(
                DocumentVersion.document_id == doc.id).order_by(DocumentVersion.version.desc()))).scalars().first()
            chunks = list((await db.scalars(select(Chunk).where(Chunk.document_version_id == version.id).order_by(Chunk.chunk_index))).all()) if version else []
            metadata = {}
            if version and version.structured_json_key:
                raw = await asyncio.to_thread(ObjectStore().download, version.structured_json_key)
                metadata = json.loads(raw)
            return {"document_id": document_id, "status": doc.status,
                "graph_id": metadata.get("raganything_doc_id"),
                "identity_policy": metadata.get("raganything_source_identity_policy"),
                "canonical_text": "\n".join(c.content for c in chunks), "canonical_chunk_ids": [str(c.id) for c in chunks]}

    try:
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=40, trust_env=False) as client:
            response = await client.post("/api/v1/workspaces", headers=headers, json={"name": "graph-identity-" + out.name})
            response.raise_for_status()
            workspace = response.json()
            save(out / "manifest.json", {"source_before": before, "workspace_id": workspace["id"],
                "owner_id": args.user_id, "gold": TEXT_A, "uploads": 2, "deadline_seconds": args.timeout,
                "scope": "Real upload/OCR/index/enrichment of two synthetic PPTX files. Only the new first document is deleted. No semantic benchmark or general retrieval-quality claim."})
            for index in range(2):
                deck = Presentation()
                slide = deck.slides.add_slide(deck.slide_layouts[1])
                slide.shapes.title.text = "Alfa"
                slide.placeholders[1].text = TEXT_A
                deck.core_properties.identifier = "labelled-binary-identity-" + str(uuid4())
                path = out / f"alfa-{index}.pptx"
                deck.save(path)
                raw = path.read_bytes()
                await _refresh_auth(headers, user_id)
                response = await client.post(f"/api/v1/workspaces/{workspace['id']}/documents/upload",
                    headers=headers, files={"file": (path.name, raw)})
                response.raise_for_status()
                doc_id = response.json()["id"]
                documents.append({"document_id": doc_id, "filename": path.name, "sha256": hashlib.sha256(raw).hexdigest()})
                while time.monotonic() < deadline:
                    row = await snapshot(doc_id)
                    save(out / "progress.json", {"documents": documents, "latest": row})
                    if row["status"] == "READY_ENRICHED":
                        documents[-1].update(row)
                        break
                    if row["status"] in {"FAILED", "DELETED"}:
                        raise RuntimeError("Ingestion failed; original status retained")
                    await asyncio.sleep(4)
                else:
                    raise TimeoutError("Ingestion deadline exceeded; jobs retained")
                check(f"pptx_{index}_genuinely_enriched", row["status"] == "READY_ENRICHED" and
                      row["identity_policy"] == "document_scoped_custom_chunks_v1" and row["canonical_chunk_ids"])
            check("different_binary_files", documents[0]["sha256"] != documents[1]["sha256"])
            check("identical_extracted_text", documents[0]["canonical_text"] == documents[1]["canonical_text"])
            statuses, chunks = graph_rows()
            a, b = (statuses[d["graph_id"]] for d in documents)
            check("both_graph_sources_completed", a["status"] == b["status"] == "processed")
            check("graph_chunk_ids_are_source_scoped", bool(a["chunks_list"]) and bool(b["chunks_list"]) and
                  set(a["chunks_list"]).isdisjoint(b["chunks_list"]))
            for index, doc in enumerate(documents):
                source_chunks = [chunks[key] for key in statuses[doc["graph_id"]]["chunks_list"]]
                check(f"graph_{index}_keeps_source_provenance", all(c["full_doc_id"] == doc["graph_id"] and
                    doc["document_id"] in c["file_path"] for c in source_chunks))
            save(out / "published_sources.json", {"documents": documents, "statuses": {d["graph_id"]: statuses[d["graph_id"]] for d in documents}})
            await _refresh_auth(headers, user_id)
            response = await client.delete(f"/api/v1/documents/{documents[0]['document_id']}", headers=headers)
            check("delete_only_new_first_document", response.status_code in {200, 204})
            while time.monotonic() < deadline:
                statuses, chunks = graph_rows()
                if documents[0]["graph_id"] not in statuses:
                    break
                await asyncio.sleep(3)
            else:
                raise TimeoutError("Graph cleanup deadline exceeded")
            check("second_graph_survives_first_deletion", documents[1]["graph_id"] in statuses and
                  all(key in chunks for key in b["chunks_list"]))
            remaining = await snapshot(documents[1]["document_id"])
            check("second_canonical_source_survives", remaining["status"] == "READY_ENRICHED" and
                  remaining["canonical_text"] == documents[1]["canonical_text"])
            response = await client.get(f"/api/v1/documents/{documents[1]['document_id']}/download", headers=headers)
            check("second_original_download_is_unchanged", response.status_code == 200 and
                  hashlib.sha256(response.content).hexdigest() == documents[1]["sha256"])
    except Exception as exc:
        error = type(exc).__name__
        failure_location = [{"file": Path(frame.filename).name, "line": frame.lineno, "function": frame.name}
                            for frame in traceback.extract_tb(exc.__traceback__)]
        print("Probe stopped:", error, flush=True)
    finally:
        after = _source_fingerprint()
        save(out / "summary.json", {"checks": checks, "error_type": error, "failure_location": failure_location,
            "workspace_id": workspace["id"] if workspace else None, "documents": documents,
            "source_before": before, "source_after": after,
            "passed": not error and before == after and bool(checks) and all(c["passed"] for c in checks)})
        await async_engine.dispose()
    return error is None and before == after


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--timeout", type=int, default=900)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
