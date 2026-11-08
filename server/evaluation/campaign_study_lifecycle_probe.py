"""Manual Study lifecycle and object-boundary checks on disposable principals."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select

from app.db.models import StudyArtifact, StudyFlashcardDeck, StudyQuizSet
from app.db.session import AsyncSessionLocal, async_engine
from app.storage.object_store import ObjectStore
from evaluation.product_acceptance_round import AcceptanceProbe, write_json
from evaluation.runner import _source_fingerprint


def content_fixtures():
    common = "# Labelled manual fixture\n\n## Source note\n**Alfa** has *three* steps.\n\n> Only synthetic acceptance data.\n\n- Read\n- Compare\n\n| Item | Count |\n|---|---|\n| Alfa | 3 |\n\n```text\nAlfa -> Read -> Compare\n```\n\n$x^2=4$\n"
    return {
        "summary": common, "study_guide": common,
        "key_concepts": "# Concepts\n\n| Concept | Definition | Example |\n|---|---|---|\n| Alfa | A synthetic process | Three steps |\n| Beta | A synthetic comparison | Two columns |\n",
        "faq": "### Câu 1: Alfa có bao nhiêu bước?\n**Gợi ý:** Đếm số bước trong nguồn.\n**Đáp án:** Ba bước.\n**Giải thích sâu:** Đây là dữ kiện fixture.\n**Ví dụ:** Read, compare, verify.\n",
        "mock_exam": "# Đề thi fixture\n\nThời lượng: 15 phút. Tổng điểm: 4.\n\n## Phần I - Trắc nghiệm\n### Câu 1 [Trắc nghiệm] (1 điểm)\nAlfa có bao nhiêu bước?\nA. Một\nB. Ba\nC. Năm\nD. Bảy\n\n## Phần II - Tự luận\n### Câu 2 [Tự luận] (3 điểm)\na) Nêu bước đọc. b) Nêu bước đối chiếu.\n\n## Đáp án và hướng dẫn chấm\n**Câu 1:** B\nGiải thích: Alfa có ba bước trong fixture.\n\n**Câu 2:**\n| Nội dung cần đạt | Điểm |\n|---|---|\n| Đọc nguồn | 1.5 |\n| Đối chiếu | 1.5 |\n",
        "case_study": "## Bối cảnh\nMột nhóm phân tích quy trình Alfa.\n\n## Dữ kiện\n- Alfa có ba bước trong fixture.\n\n## Nhiệm vụ\n- Đề xuất thứ tự đọc và đối chiếu.\n\n## Gợi ý theo tầng\n- Đọc dữ kiện trước khi so sánh.\n\n## Tiêu chí đánh giá\n- Không thêm dữ kiện ngoài fixture.\n",
        "mind_map": "# Alfa\n\n## Read\n- Source\n- Evidence\n\n## Compare\n- Verify\n",
        "canvas_board": "# Alfa board\n\n## Input\n- Source\n\n## Processing\n- Read\n- Compare\n\n## Output\n- Verified note\n",
        "compare_sources": "# Comparison\n\n## Matrix\n| Criterion | Source A | Source B |\n|---|---|---|\n| Steps | Three | Three |\n| Example | Alfa | Beta |\n\n## Synthesis\n- Both are labelled synthetic fixtures.\n",
        "annotated_reading": "# Annotated fixture\n\n## Excerpt 1\n> Alfa has three steps.\n\n**Annotation:** Preserve the stated count.\n**Question:** How many steps?\n",
        "audio_script": "# Podcast fixture\n## Segment 1\n**Giảng viên:** Alfa has three steps.\n**Người học:** Which step comes first?\n**Giảng viên:** Read the source before comparing.\n",
        "five_min_lesson": "# Lesson fixture, not a rendered video\n\n## Scene 1 - Alfa\n**Duration:** 15 seconds\n**Message:** Alfa has three steps.\n**Narration:** Read the source before comparing evidence.\n**Visual cue:** Three labelled process blocks.\n",
        "study_plan": "# Study plan fixture\n\n## Day 1 - Alfa\n**Objective:** Explain the three steps.\n**Duration:** 5 minutes\n**Content:**\n- [ ] Read the source.\n**Practice:**\n- [ ] Compare the steps.\n**Deliverable:**\n- [ ] Write one note.\n\n## Day 2 - Verify\n**Objective:** Verify the count.\n**Duration:** 5 minutes\n**Content:**\n- [ ] Recheck the note.\n",
        "exam_outline": "# Exam outline fixture\n\n## Chủ đề 1 - Alfa\n**Ưu tiên:** Cao\n**Trọng số:** 60%\n**Kiến thức cần làm chủ:** Ba bước của Alfa.\n**Dạng câu hỏi:** Giải thích.\n**Lỗi thường gặp:** Đổi số bước.\n**Cách ôn:** Đọc và đối chiếu.\n**Tự xác nhận:** Kể tên các bước.\n\n## Chủ đề 2 - Beta\n**Ưu tiên:** Vừa\n**Trọng số:** 40%\n**Kiến thức cần làm chủ:** Phép so sánh fixture.\n**Dạng câu hỏi:** Tự luận.\n**Cách ôn:** So sánh hai cột.\n",
    }


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    fixture = {"manual_not_generated": True, "foreground_ai_calls": 0, "artifacts": {}}
    error = None
    cleanup_keys = []
    store = None
    try:
        for actor in ("UO", "UE", "UV", "UX"):
            await probe.account(actor)
        wid = await probe.workspace("UO", "study-lifecycle-" + out.name)
        foreign = await probe.workspace("UX", "study-foreign-" + out.name)
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/members", body={"email": probe.accounts[actor]["email"], "role": role})
            if code != 201:
                raise RuntimeError("Membership setup failed")
        fixture.update(workspace_id=wid, foreign_workspace_id=foreign, user_ids={name: row["id"] for name, row in probe.accounts.items()})
        for kind, content in content_fixtures().items():
            title = "Labelled lifecycle " + kind
            code, payload = await probe.request("UO", "POST", "/study/artifacts", body={"workspace_id": wid, "artifact_type": kind,
                "title": title, "content_markdown": content, "meta": {"acceptance_fixture": True, "output_language": "en"}})
            okay = code == 200 and payload.get("content_markdown") == content and payload.get("created_by") == probe.accounts["UO"]["id"]
            probe.record("manual_artifact_create_" + kind, ["STUDY-14"], okay, http_status=code)
            if not okay:
                continue
            aid = payload["id"]
            fixture["artifacts"][kind] = {"id": aid, "title": title, "content_sha256": hashlib.sha256(content.encode()).hexdigest()}
            progress = {"kind": kind, "acceptance_marker": str(uuid4()), "completed_tasks": {"0-0": True}}
            code, _ = await probe.request("UO", "PATCH", f"/study/artifacts/{aid}/progress", body={"progress": progress})
            read_code, loaded = await probe.request("UO", "GET", f"/study/artifacts/{aid}")
            probe.record("progress_reload_" + kind, ["STUDY-14"], code == read_code == 200 and loaded["meta"].get("learning_progress") == progress
                and loaded["content_markdown"] == content, http_status=code)
            response = await probe.client.get(f"/api/v1/study/artifacts/{aid}/download", headers={"Authorization": "Bearer " + probe.accounts["UO"]["token"]})
            media = kind in {"audio_script", "five_min_lesson"}
            probe.record("download_native_contract_" + kind, ["STUDY-14", "MEDIA-15"], response.status_code == 409 if media else
                response.status_code == 200 and response.content == content.encode() and "text/markdown" in response.headers.get("content-type", "")
                and "filename*=UTF-8" in response.headers.get("content-disposition", ""), http_status=response.status_code)
        aid = fixture["artifacts"]["study_plan"]["id"]
        for actor in ("UE", "UV", "UX", None):
            for method, suffix, body in (("GET", "", None), ("PATCH", "/progress", {"progress": {"must_not_write": True}}),
                ("GET", "/download", None), ("GET", "/export/status", None), ("POST", "/export", None), ("DELETE", "", None)):
                code, _ = await probe.request(actor, method, f"/study/artifacts/{aid}{suffix}", body=body)
                probe.record(f"artifact_scope_{actor}_{method}_{suffix}", ["ACL-07", "ACL-14", "STUDY-14", "MEDIA-15"],
                    code == (401 if actor is None else 404), http_status=code)
        for kind in fixture["artifacts"]:
            code, payload = await probe.request("UO", "GET", f"/study/artifacts?workspace_id={wid}&artifact_type={kind}")
            probe.record("artifact_filter_exact_" + kind, ["STUDY-14"], code == 200 and payload.get("total") == 1
                and payload["items"][0]["id"] == fixture["artifacts"][kind]["id"])
        # Two independent disposable principals own the objects below. Never probe real-user keys.
        code, payload = await probe.request("UX", "POST", "/study/artifacts", body={"workspace_id": foreign,
            "artifact_type": "summary", "title": "Foreign synthetic marker", "content_markdown": "Foreign synthetic marker"})
        if code != 200:
            raise RuntimeError("Foreign control setup failed")
        foreign_aid = payload["id"]
        direct, _ = await probe.request("UO", "GET", f"/study/artifacts/{foreign_aid}")
        probe.record("direct_foreign_artifact_denied", ["SEC-02"], direct == 404)
        code, _ = await probe.request("UO", "POST", "/study/results/bulk-delete", body={"workspace_id": wid,
            "items": [{"kind": "artifact", "id": aid}, {"kind": "artifact", "id": foreign_aid}]})
        async with AsyncSessionLocal() as db:
            survivors = list((await db.scalars(select(StudyArtifact.id).where(StudyArtifact.id.in_([UUID(aid), UUID(foreign_aid)])))).all())
        probe.record("bulk_mixed_owners_is_atomic", ["ACL-08", "STUDY-14"], code == 404 and len(survivors) == 2)
        store = ObjectStore()
        ux = probe.accounts["UX"]["id"]
        foreign_key = f"study-artifacts/{ux}/{foreign_aid}/exports/acceptance-only-{uuid4()}.md"
        marker = ("Labelled foreign object control " + str(uuid4())).encode()
        cleanup_keys.append(foreign_key)
        await asyncio.to_thread(store.upload, foreign_key, marker, "text/markdown")
        forged_meta = {"export_assets": {"md": {"key": foreign_key, "content_type": "text/markdown"}}, "acceptance_fixture": True}
        code, forged = await probe.request("UO", "POST", "/study/artifacts", body={"workspace_id": wid, "artifact_type": "summary",
            "title": "Labelled client metadata boundary", "content_markdown": "Own safe content", "meta": forged_meta})
        if code == 200:
            forged_id = forged["id"]
            response = await probe.client.get(f"/api/v1/study/artifacts/{forged_id}/download", headers={"Authorization": "Bearer " + probe.accounts["UO"]["token"]})
            probe.record("client_metadata_cannot_read_foreign_storage", ["SEC-02", "ACL-12", "MEDIA-15"], response.content != marker,
                http_status=response.status_code, returned_foreign_marker=response.content == marker)
            deleted, _ = await probe.request("UO", "DELETE", f"/study/artifacts/{forged_id}")
            exists = await asyncio.to_thread(store.exists, foreign_key)
            probe.record("client_metadata_cannot_delete_foreign_storage", ["SEC-02", "ACL-12", "STUDY-14"], exists,
                http_status=deleted, foreign_object_survived=exists)
        else:
            probe.record("client_storage_metadata_rejected", ["SEC-02", "ACL-12"], code in (400, 403, 422), http_status=code)
        # Existing rows must remain isolated even if unsafe metadata predates the fix.
        async with AsyncSessionLocal() as db:
            legacy = StudyArtifact(workspace_id=UUID(wid), created_by=UUID(probe.accounts["UO"]["id"]),
                artifact_type="summary", title="Labelled legacy storage boundary", source_mode="manual",
                content_markdown="Own safe legacy content", document_ids=[], source_chunks_json=[],
                meta_json={**forged_meta, "visual_assets": {"0": {"key": foreign_key}},
                           "visual_shots": {"0": [{"key": foreign_key}]}})
            db.add(legacy)
            await db.flush()
            legacy_id = str(legacy.id)
            await db.commit()
        response = await probe.client.get(f"/api/v1/study/artifacts/{legacy_id}/download",
            headers={"Authorization": "Bearer " + probe.accounts["UO"]["token"]})
        probe.record("legacy_metadata_cannot_read_foreign_export", ["SEC-02", "ACL-12", "MEDIA-15"],
            response.status_code == 200 and response.content == b"Own safe legacy content", http_status=response.status_code)
        for suffix in ("visuals/0", "visuals/0/shots/0"):
            code, _ = await probe.request("UO", "GET", f"/study/artifacts/{legacy_id}/{suffix}")
            probe.record("legacy_metadata_denied_" + suffix.replace("/", "_"), ["SEC-02", "MEDIA-15"], code == 404)
        deleted, _ = await probe.request("UO", "DELETE", f"/study/artifacts/{legacy_id}")
        probe.record("legacy_metadata_delete_preserves_foreign_object", ["SEC-02", "ACL-12", "STUDY-14"],
            deleted == 204 and await asyncio.to_thread(store.exists, foreign_key))
        async with AsyncSessionLocal() as db:
            owner = UUID(probe.accounts["UO"]["id"])
            quiz = StudyQuizSet(workspace_id=UUID(wid), created_by=owner, title="Labelled lifecycle quiz", source_mode="manual",
                questions_json=[{"id": str(i), "question": f"Alfa {i}?", "options": ["One", "Three", "Five", "Seven"],
                    "correct_index": 1, "explanation": "Synthetic fixture count is three."} for i in range(3)],
                source_chunks_json=[], meta_json={"acceptance_fixture": True})
            deck = StudyFlashcardDeck(workspace_id=UUID(wid), created_by=owner, title="Labelled lifecycle cards", source_mode="manual",
                cards_json=[{"id": f"card-{i}", "front": f"Alfa question {i}", "back": f"Synthetic answer {i}"} for i in range(3)],
                source_chunks_json=[], meta_json={"acceptance_fixture": True})
            db.add_all([quiz, deck])
            await db.flush()
            fixture.update(quiz_id=str(quiz.id), deck_id=str(deck.id), foreign_artifact_id=foreign_aid)
            await db.commit()
        # Separate disposable rows exercise delete de-duplication without destroying UI fixtures.
        temporary = []
        for index in range(2):
            code, payload = await probe.request("UO", "POST", "/study/artifacts", body={"workspace_id": wid, "artifact_type": "summary",
                "title": f"Labelled bulk delete {index}", "content_markdown": "Synthetic deletion fixture"})
            if code == 200:
                temporary.append(payload["id"])
        code, payload = await probe.request("UO", "POST", "/study/results/bulk-delete", body={"workspace_id": wid,
            "items": [{"kind": "artifact", "id": item} for item in temporary + temporary]})
        async with AsyncSessionLocal() as db:
            remaining = await db.scalars(select(StudyArtifact.id).where(StudyArtifact.id.in_([UUID(item) for item in temporary])))
            survivors = list(remaining.all())
        probe.record("bulk_duplicate_ids_delete_once", ["STUDY-14"], len(temporary) == 2 and code == 200
            and payload.get("deleted_count") == 2 and not survivors)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        if store:
            for key in cleanup_keys:
                await asyncio.to_thread(store.delete, key)
        await probe.client.aclose()
        result = {"checks": probe.results, "requests": probe.requests, "fixture": fixture, "error_type": error,
            "scope": "Live manual artifact lifecycle, typed renderer fixture inputs and scoped two-account object controls. No generation or media export, no real learner/research claims. Foreign keys belong only to this probe's disposable UX principal; marker objects are removed in finally.",
            "source_before": before, "source_after": _source_fingerprint()}
        result["passed"] = error is None and result["source_before"] == result["source_after"] and all(row["status"] == "PASS" for row in probe.results)
        serialized = json.dumps(result)
        if any(secret in serialized for secret in probe.secret_values):
            raise RuntimeError("Secret output guard")
        write_json(out / "api.json", result)
        await async_engine.dispose()
        print(json.dumps({"checks": len(probe.results), "failures": sum(row["status"] == "FAIL" for row in probe.results), "error_type": error}))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
