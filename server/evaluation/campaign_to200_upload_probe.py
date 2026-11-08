"""Owned negative multipart controls and explicitly seeded legacy-video readback."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4

from app.db.models import Document, DocumentVersion
from app.db.session import AsyncSessionLocal, async_engine
from app.storage.object_store import ObjectStore
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json
from evaluation.campaign_to125_fixture_probe import upload_snapshot


async def run(output):
    output.mkdir(exist_ok=False)
    probe = AcceptanceProbe(output)
    before = _source_fingerprint()
    error = None
    try:
        await probe.account("UO")
        await probe.account("UX")
        wid = await probe.workspace("UO", "to200-owned-upload-" + output.name)
        baseline = await upload_snapshot(wid)
        for name, data, mime in [("spoof.pdf", b"Not PDF", "application/pdf"),
            ("spoof.png", b"Not PNG", "image/png"), ("safe.txt.exe", b"MZsafe-marker", "text/plain"),
            ("safe.exe.pdf", b"MZsafe-marker", "application/pdf"), ("null\x00.pdf", b"Not PDF", "application/pdf")]:
            for suffix, route, fields in [("workspace", f"/workspaces/{wid}/documents/upload", None),
                                          ("direct", "/documents/upload", {"workspace_id": wid})]:
                status, _ = await probe.request("UO", "POST", route, data=fields,
                                                files={"file": (name, data, mime)})
                probe.record(f"reject_{name.replace(chr(0), 'NUL')}_{suffix}", ["UPLOAD-04"],
                             status in {400, 415, 422}, http_status=status)
                if status < 300:
                    raise RuntimeError("Unexpected admitted negative fixture")
        probe.record("negative_uploads_have_no_db_or_object_side_effect", ["UPLOAD-04"],
                     baseline == await upload_snapshot(wid))
        with TemporaryDirectory(prefix="to200-video-") as temporary:
            path = Path(temporary) / "legacy-fixture.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=green:s=160x90:r=5",
                            "-t", "0.4", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
                           check=True, timeout=30, capture_output=True)
            video = path.read_bytes()
        doc_id, version_id = uuid4(), uuid4()
        key = f"documents/{wid}/{doc_id}/{version_id}/legacy-fixture.mp4"
        ObjectStore().upload(key, video, "video/mp4")
        async with AsyncSessionLocal() as db:
            db.add(Document(id=doc_id, workspace_id=UUID(wid), title="Seeded legacy video fixture.mp4",
                doc_type="video", source="upload", status="READY", created_by=UUID(probe.accounts["UO"]["id"])))
            await db.flush()
            db.add(DocumentVersion(id=version_id, document_id=doc_id, version=1,
                original_file_key=key, mime_type="video/mp4", size_bytes=len(video)))
            await db.commit()
        for actor in ("UO", "UX", None):
            response = await probe.client.get(f"/api/v1/documents/{doc_id}/download", headers={
                "Authorization": "Bearer " + probe.accounts[actor]["token"]} if actor else {})
            okay = response.status_code == 200 and response.content == video if actor == "UO" else response.status_code in {401, 403, 404}
            probe.record("legacy_video_download_" + str(actor), ["UPLOAD-12"], okay,
                         http_status=response.status_code, seeded_legacy_not_ingested=True)
        baseline = await upload_snapshot(wid)
        status, _ = await probe.request("UO", "POST", f"/documents/{doc_id}/reindex")
        probe.record("legacy_video_reindex_rejected_without_new_job_or_version", ["UPLOAD-12"],
                     status in {400, 409, 415, 422} and baseline == await upload_snapshot(wid), http_status=status)
        write_json(output / "fixture.json", {"document_id": str(doc_id), "version_id": str(version_id),
            "key": key, "bytes": len(video), "sha256": hashlib.sha256(video).hexdigest(),
            "seeded_legacy_not_ingested": True})
    except Exception as exc:
        error = type(exc).__name__
    finally:
        await probe.save(error)
        write_json(output / "summary.json", {"source_before": before, "source_after": _source_fingerprint(),
            "error_type": error, "passed": error is None and all(r["status"] == "PASS" for r in probe.results),
            "scope": "Real owned upload rejection and auth download/reindex of explicitly seeded legacy MP4; not new video ingestion or browser preview. Only local FFmpeg fixture; no AI generation."})
        await async_engine.dispose()
    return error is None and all(r["status"] == "PASS" for r in probe.results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
