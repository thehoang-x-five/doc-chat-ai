"""Owned role/fixture preparation and live upload rejection; never run AI jobs."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import io
import json
from pathlib import Path
from uuid import UUID
from zipfile import ZIP_DEFLATED, ZipFile

from sqlalchemy import func, select

from app.core.config import settings
from app.db.models import Document, DocumentVersion, Job, LearnerMastery, LearningObservation, User, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from app.storage.object_store import ObjectStore
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json


def fixture_pack(out):
    root = out / "fixtures"
    root.mkdir()
    entries = []

    def add(name, data, purpose, modality="text", expected="reject"):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        entries.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "source": "self-authored deterministic acceptance fixture", "license": "Project test fixture; no third-party content",
            "modality": modality, "purpose": purpose, "expected": expected, "gold_locator": None})

    a = "# Protocol A\nVersion: acceptance-v1; definition: A connector is a test-only routing unit.\nConnector phases: 3.\nDelay: 12.5 ms.\n| code | value |\n| --- | --- |\n| left | 8 |\n| right | 10 |\nTotal: 18.\n"
    b = "# Protocol B\nVersion: acceptance-v1\nConnector phases: 4.\nDelay: 12.5 ms.\n"
    add("protocol-a.md", a.encode(), "gold definition, quantities, table", expected="accept")
    add("protocol-b.md", b.encode(), "deliberate same-version contradictory phase count", expected="accept")
    add("empty.txt", b"", "empty upload")
    add("missing_extension", b"Labelled extension rejection", "no extension")
    add("corrupt.pdf", b"Not PDF bytes; safe fixture", "corrupt signature")
    add("duplicate-a.txt", b"Deterministic duplicate fixture", "duplicate content", expected="accept")
    add("duplicate-b.txt", b"Deterministic duplicate fixture", "duplicate content", expected="accept")
    add("version-a/same.txt", b"First labelled version", "same filename different content", expected="accept")
    add("version-b/same.txt", b"Second labelled version", "same filename different content", expected="accept")
    add("t\u00e0i-li\u1ec7u-" + "a" * 170 + ".txt", "N\u1ed9i dung ti\u1ebfng Vi\u1ec7t UTF-8".encode(), "long Unicode filename", expected="accept")
    for kind, name, content in (
        ("macro", "word/vbaProject.bin", b"Safe marker, not a macro"),
        ("traversal", "../../safe-owned-marker.txt", b"Safe path marker"),
        ("embedded-executable", "word/embeddings/safe.exe", b"MZSafe non-executable marker"),
        ("ratio", "word/padding.xml", b"a" * (2 * 1024 * 1024)),
    ):
        stream = io.BytesIO()
        with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
            archive.writestr("word/document.xml", "<document>Safe rejection fixture</document>")
            archive.writestr(name, content)
        add(kind + ".docx", stream.getvalue(), "safe archive " + kind, "document")
    assert 0 < settings.MAX_FILE_SIZE <= 64 * 1024 * 1024, "Stop: oversized fixture exceeds bounded memory/disk budget"
    add("oversized.txt", b"x" * (settings.MAX_FILE_SIZE + 1), "actual bytes one beyond backend upload limit")
    gold = [
        {"question": "What is a connector in the fixture?", "answer": "test-only routing unit", "file": "protocol-a.md", "lines": [2]},
        {"question": "How many connector phases in Protocol A?", "answer": "3", "file": "protocol-a.md", "lines": [3]},
        {"question": "What delay and unit are stated?", "answer": "12.5 ms", "file": "protocol-a.md", "lines": [4]},
        {"question": "What are the two table values and total?", "answer": ["8", "10", "18"], "file": "protocol-a.md", "lines": [7, 8, 9]},
        {"question": "Do the same-version protocols agree on phase count?", "answer": "No: A=3, B=4", "files": ["protocol-a.md", "protocol-b.md"], "lines": [3, 3]},
        {"question": "What is the capacitor voltage?", "answer": None, "reason": "not present in this fixture corpus"},
    ]
    write_json(root / "gold.json", gold)
    for entry in entries:
        matches = [row for row in gold if row.get("file") == entry["path"] or entry["path"] in row.get("files", [])]
        entry["gold_locator"] = [{"lines": row["lines"]} for row in matches] or {"expected_admission": entry["expected"]}
    manifest = {"scope": "This frozen self-authored functional corpus only; not public benchmark gold or provider results",
        "frozen_before_requests": True, "generation_calls": 0, "files": entries,
        "gold_sha256": hashlib.sha256((root / "gold.json").read_bytes()).hexdigest()}
    write_json(root / "manifest.json", manifest)
    return root, manifest


async def upload_snapshot(wid):
    async with AsyncSessionLocal() as db:
        document_ids = select(Document.id).where(Document.workspace_id == UUID(wid))
        counts = {
            "documents": await db.scalar(select(func.count()).select_from(Document).where(Document.workspace_id == UUID(wid))),
            "versions": await db.scalar(select(func.count()).select_from(DocumentVersion).where(DocumentVersion.document_id.in_(document_ids))),
            "jobs": await db.scalar(select(func.count()).select_from(Job).where(Job.workspace_id == UUID(wid))),
        }
    store = ObjectStore()
    prefix = f"documents/{wid}/"
    if store._use_local:
        root = store._local_store.base_dir / prefix
        counts["objects"] = sorted(str(path.relative_to(root)) for path in root.rglob("*") if path.is_file()) if root.exists() else []
    else:
        counts["objects"] = sorted(obj.object_name for obj in store.client.list_objects(store.bucket, prefix=prefix, recursive=True))
    return counts


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    root, manifest = fixture_pack(out)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    result = {"scope": "Fresh owned principals/fixtures and real negative upload APIs. Temporary admin is seeded and restored. No email/provider generation, valid-file ingestion, real learner or complete format acceptance.",
        "fixture_manifest": "fixtures/manifest.json", "error_type": None, "admin_restored": False}
    try:
        for actor in ("UO", "UE", "UV", "UX", "UL", "UD", "UA"):
            await probe.account(actor)
        wid = await probe.workspace("UO", "final-to125-shared-" + out.name)
        foreign = await probe.workspace("UX", "final-to125-outsider-" + out.name)
        learning = await probe.workspace("UL", "final-to125-learning-" + out.name)
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, body = await probe.request("UO", "POST", f"/workspaces/{wid}/members",
                body={"email": probe.accounts[actor]["email"], "role": role})
            probe.record("setup_member_" + actor, ["SETUP-01", "SETUP-05"], code == 201 and body.get("role") == role)
        admin_id = UUID(probe.accounts["UA"]["id"])
        async with AsyncSessionLocal() as db:
            admin = await db.get(User, admin_id)
            assert admin.full_name == "Disposable acceptance UA"
            admin.role_global = "ADMIN"
            await db.commit()
        code, admin = await probe.request("UA", "GET", "/auth/me")
        probe.record("temporary_fixture_admin_verified", ["SETUP-01"], code == 200 and admin.get("role_global") == "ADMIN")
        code, body = await probe.request("UA", "PATCH", f"/admin/users/{probe.accounts['UD']['id']}", body={"is_active": False})
        denied, _ = await probe.request("UD", "GET", "/auth/me")
        probe.record("inactive_fixture_denied", ["SETUP-01"], code == 200 and body.get("is_active") is False and denied == 403)
        async with AsyncSessionLocal() as db:
            memberships = {str(row.user_id): row.role for row in (await db.scalars(select(WorkspaceUser).where(WorkspaceUser.workspace_id == UUID(wid)))).all()}
            for actor, role in (("UO", "OWNER"), ("UE", "EDITOR"), ("UV", "VIEWER")):
                probe.record("db_role_" + actor, ["SETUP-01", "SETUP-05"], memberships.get(probe.accounts[actor]["id"]) == role)
            learner = UUID(probe.accounts["UL"]["id"])
            observations = await db.scalar(select(func.count()).select_from(LearningObservation).where(LearningObservation.user_id == learner))
            mastery = await db.scalar(select(func.count()).select_from(LearnerMastery).where(LearnerMastery.user_id == learner))
            probe.record("learner_is_separate_and_unpolluted", ["SETUP-02"], learner != UUID(probe.accounts["UO"]["id"])
                and observations == mastery == 0 and learning != wid)
        result["fixture"] = {"actors": {name: row["id"] for name, row in probe.accounts.items()},
            "shared_workspace": wid, "outsider_workspace": foreign, "learner_workspace": learning,
            "temporary_admin_only": True, "inactive_actor": "UD"}
        for actor in ("UE", "UV", "UX"):
            code, body = await probe.request(actor, "GET", "/workspaces")
            expected = {wid} if actor in {"UE", "UV"} else {foreign}
            probe.record("workspace_visibility_" + actor, ["SETUP-05"], code == 200 and {row["id"] for row in body["workspaces"]} == expected)
        result["upload_before"] = await upload_snapshot(wid)
        for name, case in (("empty.txt", "UPLOAD-03"), ("missing_extension", "UPLOAD-03"), ("oversized.txt", "UPLOAD-03"),
                ("macro.docx", "UPLOAD-05"), ("traversal.docx", "UPLOAD-05"), ("embedded-executable.docx", "UPLOAD-05"), ("ratio.docx", "UPLOAD-05")):
            for route, data in ((f"/workspaces/{wid}/documents/upload", None), ("/documents/upload", {"workspace_id": wid})):
                with (root / name).open("rb") as handle:
                    code, _ = await probe.request("UO", "POST", route, data=data, files={"file": (name, handle, "application/octet-stream")})
                probe.record("reject_" + name + ("_direct" if data else "_workspace"), [case], code in {413, 415, 422}, http_status=code)
                if 200 <= code < 300:
                    raise RuntimeError("Stop: negative upload was unexpectedly admitted")
        result["upload_after"] = await upload_snapshot(wid)
        probe.record("negative_uploads_have_no_durable_side_effect", ["UPLOAD-03", "UPLOAD-05"], result["upload_before"] == result["upload_after"])
        unchanged = all(hashlib.sha256((root / entry["path"]).read_bytes()).hexdigest() == entry["sha256"] for entry in manifest["files"])
        probe.record("fixture_manifest_rehashed", ["SETUP-06", "SETUP-09", "SETUP-11"], unchanged)
        probe.record("gold_locked_without_generation", ["SETUP-06"], manifest["generation_calls"] == 0 and len(json.loads((root / "gold.json").read_text())) == 6)
        probe.record("duplicate_and_same_name_controls", ["SETUP-09"], (root / "duplicate-a.txt").read_bytes() == (root / "duplicate-b.txt").read_bytes()
            and (root / "version-a/same.txt").read_bytes() != (root / "version-b/same.txt").read_bytes())
    except Exception as exc:
        result["error_type"] = type(exc).__name__
        print("fixture batch stopped", result["error_type"], flush=True)
    finally:
        if "UA" in probe.accounts:
            async with AsyncSessionLocal() as db:
                admin = await db.get(User, UUID(probe.accounts["UA"]["id"]))
                assert admin.full_name == "Disposable acceptance UA"
                admin.role_global = "USER"
                await db.commit()
                result["admin_restored"] = admin.role_global == "USER"
        result["source_before"], result["source_after"] = before, _source_fingerprint()
        result["passed"] = result["error_type"] is None and result["admin_restored"] and before == result["source_after"] and all(row["status"] == "PASS" for row in probe.results)
        write_json(out / "setup.json", result)
        await probe.save(error_type=result["error_type"], retain_browser_sessions=("UE", "UV", "UX") if result["passed"] else ())
        await async_engine.dispose()
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--fixtures-only", action="store_true")
    args = parser.parse_args()
    if args.fixtures_only:
        out = Path(args.output_dir)
        out.mkdir(parents=True, exist_ok=False)
        before = _source_fingerprint()
        root, manifest = fixture_pack(out)
        gold = json.loads((root / "gold.json").read_text())
        source_a = (root / "protocol-a.md").read_text().splitlines()
        source_b = (root / "protocol-b.md").read_text().splitlines()
        checks = {
            "all_file_hash_size_license_modality_and_purpose_present": all(entry["bytes"] == (root / entry["path"]).stat().st_size
                and entry["sha256"] == hashlib.sha256((root / entry["path"]).read_bytes()).hexdigest()
                and entry["license"] and entry["modality"] and entry["purpose"] and entry["gold_locator"] for entry in manifest["files"]),
            "definition_numeric_unit_table_conflict_and_absence_gold_locked": len(gold) == 6
                and "test-only routing unit" in source_a[1] and "3" in source_a[2] and "12.5 ms" in source_a[3]
                and source_a[6:9] == ["| left | 8 |", "| right | 10 |", "Total: 18."]
                and "4" in source_b[2] and "capacitor" not in "\n".join(source_a + source_b),
            "no_generation_or_benchmark_claim": manifest["generation_calls"] == 0 and "not public benchmark" in manifest["scope"],
            "negative_and_identity_controls_present": (root / "empty.txt").stat().st_size == 0
                and not (root / "corrupt.pdf").read_bytes().startswith(b"%PDF")
                and (root / "duplicate-a.txt").read_bytes() == (root / "duplicate-b.txt").read_bytes()
                and (root / "version-a/same.txt").read_bytes() != (root / "version-b/same.txt").read_bytes(),
        }
        after = _source_fingerprint()
        write_json(out / "fixture_review.json", {"checks": checks, "passed": all(checks.values()) and before == after,
            "source_before": before, "source_after": after, "fixture_manifest": "fixtures/manifest.json",
            "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
        raise SystemExit(0 if all(checks.values()) and before == after else 1)
    raise SystemExit(0 if asyncio.run(run(args)) else 1)
