"""Negative upload/URL API checks using fresh disposable accounts and workspace."""
from __future__ import annotations

import argparse
import asyncio
import io
from pathlib import Path
from uuid import UUID
from zipfile import ZipFile, ZIP_DEFLATED

from sqlalchemy import func, select

from app.db.models import Document, Job
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json


def office_archive(name, content):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        archive.writestr("word/document.xml", "<document>Safe rejection fixture</document>")
        archive.writestr(name, content)
    return buffer.getvalue()


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    error = None
    try:
        for actor in ("UO", "UV", "UX"):
            await probe.account(actor)
        wid = UUID(await probe.workspace("UO", "final-upload-boundary-" + out.name))
        code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/members",
            body={"email": probe.accounts["UV"]["email"], "role": "VIEWER"})
        assert code == 201
        async with AsyncSessionLocal() as db:
            count_before = await db.scalar(select(func.count(Document.id)).where(Document.workspace_id == wid))
            jobs_before = await db.scalar(select(func.count(Job.id)).where(Job.workspace_id == wid))
        for extension in ("mp4", "webm", "mov", "mkv", "avi", "mpeg", "mpg", "3gp", "3g2"):
            name = "blocked." + extension
            for route, data in ((f"/workspaces/{wid}/documents/upload", None), ("/documents/upload", {"workspace_id": str(wid)})):
                code, _ = await probe.request("UO", "POST", route, data=data,
                    files={"file": (name, b"\x00\x00\x00\x18ftypmp42", "video/mp4")})
                probe.record(f"video_{extension}_{'workspace' if data is None else 'direct'}", ["UPLOAD-11"], code == 415, http_status=code)
            code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/documents/presigned-upload",
                body={"filename": name, "size": 12, "mime_type": "video/mp4"})
            probe.record(f"video_{extension}_presigned", ["UPLOAD-11"], code == 415, http_status=code)
        fixtures = [
            ("empty.txt", b"", "text/plain", "UPLOAD-03"),
            ("missing_extension", b"Safe fixture", "text/plain", "UPLOAD-03"),
            ("spoof.pdf", b"Not PDF bytes", "application/pdf", "UPLOAD-04"),
            ("spoof.png", b"Not PNG bytes", "image/png", "UPLOAD-04"),
            ("safe.txt.exe", b"MZSafe executable signature fixture", "text/plain", "UPLOAD-04"),
            ("video.mp3", b"\x00\x00\x00\x18ftypmp42", "video/mp4", "UPLOAD-11"),
            ("macro.docx", office_archive("word/vbaProject.bin", b"Safe non-executable fixture"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "UPLOAD-05"),
            ("traversal.docx", office_archive("../../safe-owned.txt", b"Safe rejection fixture"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "UPLOAD-05"),
            ("ratio-bomb.docx", office_archive("word/padding.xml", b"a" * (2 * 1024 * 1024)), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "UPLOAD-05"),
        ]
        for name, body, mime, case in fixtures:
            code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/documents/upload",
                files={"file": (name, body, mime)})
            probe.record("reject_" + name, [case], code == 415, http_status=code)
            if 200 <= code < 300:
                raise RuntimeError("Unsafe fixture admitted; stop before further work")
        for actor in ("UV", "UX"):
            code, _ = await probe.request(actor, "POST", f"/workspaces/{wid}/documents/upload",
                files={"file": ("denied.txt", b"Safe role boundary fixture", "text/plain")})
            probe.record("upload_role_denied_" + actor, ["ACL-05"], code in {403, 404}, http_status=code)
        for label, url in (
            ("loopback", "http://127.0.0.1:8000/"),
            ("localhost", "http://localhost:8000/"),
            ("private", "http://10.0.0.1/"),
            ("linklocal", "http://169.254.169.254/latest/meta-data/"),
            ("ipv6", "http://[::1]/"),
            ("userinfo", "http://user:pass@127.0.0.1/"),
        ):
            code, _ = await probe.request("UO", "POST", f"/documents/upload-url?workspace_id={wid}", body={"url": url})
            probe.record("ssrf_denied_" + label, ["UPLOAD-14"], code in {400, 415, 422}, http_status=code)
            if 200 <= code < 300:
                raise RuntimeError("Private URL admitted; stop")
        async with AsyncSessionLocal() as db:
            count_after = await db.scalar(select(func.count(Document.id)).where(Document.workspace_id == wid))
            jobs_after = await db.scalar(select(func.count(Job.id)).where(Job.workspace_id == wid))
        probe.record("negative_uploads_created_no_document_or_job", ["UPLOAD-03", "UPLOAD-04", "UPLOAD-05", "UPLOAD-11", "UPLOAD-14"],
            count_before == count_after and jobs_before == jobs_after, counts_before=[count_before, jobs_before], counts_after=[count_after, jobs_after])
    except Exception as exc:
        error = type(exc).__name__
        print("upload boundary stopped", error, flush=True)
    finally:
        await probe.save(error_type=error)
        write_json(out / "source_check.json", {"source_before": before, "source_after": _source_fingerprint()})
        await async_engine.dispose()
    return error is None and all(row["status"] == "PASS" for row in probe.results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
