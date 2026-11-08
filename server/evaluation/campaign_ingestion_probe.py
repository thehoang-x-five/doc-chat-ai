"""Fresh, bounded ingestion fixtures through the real authenticated upload API.

Uses an explicitly selected user's existing valid session; it does not prove a
browser login or grant access to another user's provider credentials.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import time
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import select

from app.db.models import Chunk, Document, DocumentVersion
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.runner import _source_fingerprint
from evaluation.upload_chat_e2e import _auth, _database_audit, _refresh_auth

TEXT_A = "Trong khóa học mô phỏng, Alfa có ba bước: Đọc, Luyện, Tự kiểm. Một phiên Alfa dài 5 phút. Bêta yêu cầu đã học Alfa."
TEXT_B = "Một phiên Alfa dài 7 phút. Một phiên Bêta dài 10 phút. Đây là tài liệu B, cùng mức thẩm quyền với tài liệu A."
TABLE = [[1, "A", 1], [2, "A", 2], [3, "B", 3], [4, "C", 4]]


def save(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def fixtures(directory: Path) -> list[dict]:
    import fitz
    from docx import Document as WordDocument
    from openpyxl import Workbook
    from PIL import Image, ImageDraw, ImageFont
    from pptx import Presentation

    directory.mkdir()
    (directory / "alfa-a.txt").write_text(TEXT_A, encoding="utf-8")
    (directory / "alfa-b.txt").write_text(TEXT_B, encoding="utf-8")
    (directory / "alfa.md").write_text("# Alfa\n\n" + TEXT_A + "\n\n```text\nexample [99]\n```\n", encoding="utf-8")
    (directory / "samples.csv").write_text("id,class,x\n" + "\n".join(",".join(map(str, row)) for row in TABLE) + "\n", encoding="utf-8")
    (directory / "metadata.json").write_text(json.dumps({"classes": ["A", "B", "C"], "columns": {"id": "identifier", "class": "label", "x": "value"}, "note": None}), encoding="utf-8")
    wb = Workbook()
    ws = wb.active
    ws.title = "Samples"
    ws.append(["id", "class", "x"])
    for row in TABLE:
        ws.append(row)
    wb.save(directory / "samples.xlsx")
    word = WordDocument()
    word.add_heading("Alfa", 0)
    word.add_paragraph(TEXT_A)
    table = word.add_table(rows=1, cols=3)
    for cell, value in zip(table.rows[0].cells, ["id", "class", "x"]):
        cell.text = value
    for row in TABLE:
        for cell, value in zip(table.add_row().cells, row):
            cell.text = str(value)
    word.save(directory / "alfa.docx")
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Alfa"
    slide.placeholders[1].text = TEXT_A
    presentation.save(directory / "alfa.pptx")
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_font(fontname="fixture", fontfile=font_path)
    page.insert_textbox(fitz.Rect(40, 40, 550, 700), "Alfa\n\n" + TEXT_A, fontsize=15, fontname="fixture")
    pdf.save(directory / "alfa.pdf")
    pdf.close()
    bitmap = Image.new("RGB", (1000, 600), "white")
    draw = ImageDraw.Draw(bitmap)
    draw.text((40, 25), "ALFA 3", font=ImageFont.truetype(font_path, 48), fill="black")
    draw.rectangle((60, 180, 300, 420), fill="red")
    draw.ellipse((440, 180, 640, 380), fill="blue")
    draw.ellipse((720, 180, 920, 380), fill="blue")
    bitmap.save(directory / "alfa.png")
    return [{"filename": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size,
             "gold": {"text_a": TEXT_A, "text_b": TEXT_B, "table_rows": TABLE,
                      "image": "ALFA 3; one red square left, two blue circles right"}}
            for p in sorted(directory.iterdir())]


async def run(args) -> bool:
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    source_files = fixtures(output / "fixtures")
    save(output / "manifest.json", {"user_id": args.user_id, "source_before": before, "fixtures": source_files,
        "budget": {"uploads": len(source_files), "deadline_seconds": args.timeout, "chat_requests": 0,
                   "estimated_ingestion_llm_calls_upper_bound_not_enforced": 40},
        "scope": "Synthetic functionality fixtures, not research data or complete format feature coverage. Existing user session, no browser login claim."})
    user_id = UUID(args.user_id)
    headers = {"Authorization": "Bearer " + await _auth(user_id)}
    results, documents = [], []
    workspace = None
    error = None
    try:
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=30, trust_env=False) as client:
            # Stop before uploading if the caller has no usable provider route.
            catalog = await client.get("/api/v1/models", headers=headers)
            catalog.raise_for_status()
            body = catalog.json()
            model_rows = body.get("models", []) if isinstance(body, dict) else body
            available = [row.get("id") or row.get("name") for row in model_rows
                         if isinstance(row, dict) and row.get("available") is True]
            save(output / "provider_preflight.json", {"status": catalog.status_code, "available_model_ids": available})
            if not available:
                raise RuntimeError("No available provider route for selected caller")
            response = await client.post("/api/v1/workspaces", headers=headers, json={"name": args.workspace_name})
            response.raise_for_status()
            workspace = response.json()
            save(output / "workspace.json", {"id": workspace["id"], "owner_id": workspace["owner_id"], "name": workspace["name"]})
            for fixture in source_files:
                path = output / "fixtures" / fixture["filename"]
                with path.open("rb") as handle:
                    response = await client.post(f"/api/v1/workspaces/{workspace['id']}/documents/upload",
                        headers=headers, files={"file": (path.name, handle)})
                results.append({"filename": path.name, "upload_status": response.status_code,
                                "document_id": response.json().get("id") if response.is_success else None})
                save(output / "upload_checkpoint.json", results)
                if response.status_code == 429 or response.status_code >= 500:
                    raise RuntimeError("Upload capacity/provider failure; remaining uploads stopped")
                response.raise_for_status()
                print("uploaded", path.name, flush=True)
            deadline = time.monotonic() + args.timeout
            while time.monotonic() < deadline:
                await _refresh_auth(headers, user_id)
                response = await client.get("/api/v1/documents", headers=headers, params={"workspace_id": workspace["id"], "limit": 100})
                response.raise_for_status()
                documents = response.json()["documents"]
                audit = await _database_audit(workspace["id"])
                active_jobs = [job for job in audit["jobs"] if job["status"] in {"PENDING", "QUEUED", "RUNNING", "RETRY", "RETRYING", "STARTED"}]
                save(output / "progress.json", {"documents": [{k: d.get(k) for k in ("id", "title", "status")} for d in documents],
                                               "database_audit": audit, "active_jobs": active_jobs})
                if not active_jobs and len(documents) == len(results) and all(d["status"] in {"READY", "READY_BASIC", "READY_ENRICHED", "FAILED"} for d in documents):
                    break
                await asyncio.sleep(5)
            else:
                raise TimeoutError("Ingestion deadline exceeded; jobs/status retained, not rewritten")
            await _refresh_auth(headers, user_id)
            expected_hashes = {row["filename"]: row["sha256"] for row in source_files}
            for item in results:
                downloaded = await client.get(f"/api/v1/documents/{item['document_id']}/download", headers=headers)
                item.update(download_status=downloaded.status_code,
                            original_sha256_matches=downloaded.is_success and
                            hashlib.sha256(downloaded.content).hexdigest() == expected_hashes[item["filename"]])
            async with AsyncSessionLocal() as db:
                for item in results:
                    doc = await db.get(Document, UUID(item["document_id"]))
                    chunks = list((await db.scalars(select(Chunk.content).join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id)
                        .where(DocumentVersion.document_id == doc.id))).all())
                    text = "\n".join(chunks)
                    item.update(status=doc.status, chunks=len(chunks), indexed_characters=len(text),
                                content_terms={term: term.casefold() in text.casefold() for term in ["Alfa", "5", "7", "JavaScript"]})
                    # Retain actual canonical text for a separate source/gold review.
                    (output / (item["filename"] + ".extracted.txt")).write_text(text, encoding="utf-8")
            save(output / "database_audit.json", await _database_audit(workspace["id"]))
    except Exception as exc:
        error = type(exc).__name__
        print("probe stopped", error, flush=True)
    finally:
        after = _source_fingerprint()
        summary = {"error_type": error, "workspace_id": workspace["id"] if workspace else None,
            "results": results, "source_before": before, "source_after": after, "source_unchanged": before == after,
            "all_ready_with_chunks": bool(results) and len(results) == len(source_files)
                and all(r.get("chunks", 0) > 0 and r.get("status") in {"READY", "READY_BASIC", "READY_ENRICHED"} for r in results),
            "all_original_downloads_match": bool(results) and all(r.get("original_sha256_matches") is True for r in results),
            "all_enriched": bool(results) and all(r.get("status") == "READY_ENRICHED" for r in results),
            "semantic_gold_review_completed": False, "format_acceptance_completed": False}
        save(output / "summary.json", summary)
        await async_engine.dispose()
    return error is None and summary["all_ready_with_chunks"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--workspace-name", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--timeout", type=int, default=900)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
