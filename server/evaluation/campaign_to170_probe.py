"""Owned API/DB acceptance follow-up. No cloud generation or existing-user writes."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
from pathlib import Path
import struct
from uuid import UUID, uuid4

from sqlalchemy import func, select

from app.db.models import (Chunk, Conversation, Document, DocumentVersion, Job,
    LearningObservation, MemoriEntity, MemoriEntityFact, MemoriPendingFact,
    Notification, StudyArtifact, StudyFlashcardDeck, StudyQuizSet, Workspace, WorkspaceUser)
from app.db.session import AsyncSessionLocal, async_engine
from app.services.memori.extraction import embed_texts_sync
from app.services.memori.pending_fact_service import PendingFactService
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json


async def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    p = AcceptanceProbe(out)
    before = _source_fingerprint()
    fixture = {}
    error = None
    try:
        for actor in ("UO", "UE", "UV", "UX"):
            await p.account(actor)
        # A principal with no memberships must not inherit a global default.
        code, _ = await p.request("UX", "GET", "/documents?workspace_id=default")
        p.record("default_without_membership_returns_404", ["ACL-15"], code == 404)
        wid = await p.workspace("UO", "to170-shared-" + out.name)
        foreign = await p.workspace("UX", "to170-foreign-" + out.name)
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, _ = await p.request("UO", "POST", f"/workspaces/{wid}/members",
                body={"email": p.accounts[actor]["email"], "role": role})
            p.record("member_" + actor, ["SETUP-03"], code == 201)
        owner, editor = UUID(p.accounts["UO"]["id"]), UUID(p.accounts["UE"]["id"])
        for name in ("", "   ", "x" * 256):
            for method, route in (("POST", "/workspaces"), ("PUT", f"/workspaces/{wid}")):
                code, _ = await p.request("UO", method, route, body={"name": name})
                p.record(f"workspace_invalid_name_{method}_{len(name)}", ["ACL-02"], code == 422)
        renamed = "  Acceptance kho thử Việt / English  "
        code, _ = await p.request("UO", "PUT", f"/workspaces/{wid}", body={"name": renamed})
        read_code, detail = await p.request("UE", "GET", f"/workspaces/{wid}")
        p.record("rename_reload_owner_members_count", ["ACL-02"], code == read_code == 200
            and detail["name"] == renamed.strip() and detail["owner_id"] == str(owner)
            and detail["member_count"] == 3 and len(detail["members"]) == 3)
        duplicate = await p.workspace("UO", renamed.strip())
        code, listed = await p.request("UO", "GET", "/workspaces")
        p.record("duplicate_display_names_keep_distinct_ids", ["ACL-02", "SETUP-03"], code == 200
            and listed["total"] == 2 and {w["id"] for w in listed["workspaces"]} == {wid, duplicate})
        async with AsyncSessionLocal() as db:
            for actor in ("UO", "UE"):
                entity = MemoriEntity(external_id=p.accounts[actor]["id"], workspace_id=UUID(wid))
                db.add(entity)
                await db.flush()
                fact = MemoriEntityFact(entity_id=entity.id, content="Owned memory marker " + actor,
                    memory_type="memory", source_type="manual", importance_score=4.5)
                db.add(fact)
                await db.flush()
                fixture[actor + "_entity"], fixture[actor + "_fact"] = entity.id, fact.id
            doc = Document(id=uuid4(), workspace_id=UUID(wid), title="Owned scoped fixture", doc_type="txt", source="manual", status="READY")
            db.add(doc)
            await db.flush()
            version = DocumentVersion(document_id=doc.id, version=1, original_file_key="no-object/metadata-only", size_bytes=42, mime_type="text/plain")
            db.add(version)
            await db.flush()
            chunk = Chunk(document_version_id=version.id, chunk_index=0, content="Owned scoped fixture text", page_start=1, page_end=1)
            conv = Conversation(workspace_id=UUID(wid), created_by=owner, title="Scoped fixture conversation")
            quiz = StudyQuizSet(workspace_id=UUID(wid), created_by=editor, title="Synthetic ownership quiz",
                source_mode="manual", questions_json=[{"id": "q1", "question": "Fixture only", "options": ["A", "B"], "correct_index": 0}],
                source_chunks_json=[], meta_json={"acceptance_fixture": True})
            deck = StudyFlashcardDeck(workspace_id=UUID(wid), created_by=editor, title="Synthetic ownership deck", source_mode="manual",
                cards_json=[{"id": "c1", "front": "Fixture", "back": "Only"}], source_chunks_json=[], meta_json={"acceptance_fixture": True})
            artifact = StudyArtifact(workspace_id=UUID(wid), created_by=owner, artifact_type="summary", title="Owned fixture artifact", content_markdown="Fixture only", source_mode="manual")
            other_artifact = StudyArtifact(workspace_id=UUID(wid), created_by=editor, artifact_type="summary", title="Editor fixture artifact", content_markdown="Private fixture", source_mode="manual")
            notice = Notification(recipient_user_id=owner, title="Private fixture", message="Owned fixture", type="system", severity="info")
            db.add_all([chunk, conv, quiz, deck, artifact, other_artifact, notice])
            await db.flush()
            fixture.update(document=str(doc.id), chunk=str(chunk.id), conversation=str(conv.id), quiz=str(quiz.id),
                deck=str(deck.id), artifact=str(artifact.id), other_artifact=str(other_artifact.id), notification=str(notice.id))
            await db.commit()
        fixture.update(workspace=wid, foreign_workspace=foreign, duplicate_workspace=duplicate,
                       actors={a: v["id"] for a, v in p.accounts.items()}, seeded_not_ingested=True)
        async def snapshot():
            async with AsyncSessionLocal() as db:
                return {"workspace_name": (await db.get(Workspace, UUID(wid))).name,
                    "facts": [list(r) for r in (await db.execute(select(MemoriEntityFact.id, MemoriEntityFact.content,
                        MemoriEntityFact.importance_score, MemoriEntityFact.is_pinned).where(MemoriEntityFact.entity_id.in_(
                            [fixture["UO_entity"], fixture["UE_entity"]])).order_by(MemoriEntityFact.id))).all()],
                    "documents": await db.scalar(select(func.count()).select_from(Document).where(Document.workspace_id == UUID(wid))),
                    "jobs": await db.scalar(select(func.count()).select_from(Job).where(Job.workspace_id == UUID(wid))),
                    "artifacts": await db.scalar(select(func.count()).select_from(StudyArtifact).where(StudyArtifact.workspace_id == UUID(wid))),
                    "conversations": await db.scalar(select(func.count()).select_from(Conversation).where(Conversation.workspace_id == UUID(wid)))}
        prior = await snapshot()
        denied = [
            ("GET", f"/workspaces/{wid}", None), ("GET", f"/documents/{fixture['document']}", None),
            ("GET", f"/chat/conversations/{fixture['conversation']}", None),
            ("GET", f"/study/artifacts/{fixture['artifact']}", None),
            ("GET", f"/study/quizzes/{fixture['quiz']}", None),
            ("GET", f"/study/flashcards/{fixture['deck']}", None),
            ("PUT", f"/notifications/{fixture['notification']}/read", None),
        ]
        # Chunk route is taken from OpenAPI, not guessed; parent ownership is
        # checked separately in the unit/integration suite when unavailable here.
        for method, route, body in denied:
            code, payload = await p.request("UX", method, route, body=body)
            p.record("outsider_" + route.split("/")[1], ["ACL-07"], code in (403, 404)
                and "Owned scoped fixture text" not in str(payload), http_status=code)
        for actor in ("UE", "UV", "UX", None):
            code, _ = await p.request(actor, "PUT", f"/workspaces/{wid}", body={"name": "must-not-change"})
            p.record("denied_workspace_rename_" + str(actor), ["ACL-18"], code in (401, 403, 404))
        mixed = [
            (f"/memori/facts/bulk-delete?workspace_id={wid}", {"fact_ids": [fixture["UO_fact"], fixture["UE_fact"]]}),
            ("/study/results/bulk-delete", {"workspace_id": wid, "items": [
                {"kind": "artifact", "id": fixture["artifact"]}, {"kind": "artifact", "id": fixture["other_artifact"]}]}),
        ]
        for index, (route, body) in enumerate(mixed):
            code, _ = await p.request("UO", "POST", route, body=body)
            p.record("mixed_scope_bulk_atomic_" + str(index), ["ACL-08"], code in (403, 404) and await snapshot() == prior)
        p.record("all_denied_calls_preserve_owned_rows", ["ACL-18"], prior == await snapshot(), before=prior, after=await snapshot())
        for actor in ("UO", "UX", None):
            code, body = await p.request(actor, "GET", "/documents?workspace_id=default")
            expected_id = wid if actor == "UO" else foreign
            p.record("default_workspace_scope_" + str(actor), ["ACL-15"], code == 401 if actor is None else
                code == 200 and all(row["workspace_id"] == expected_id for row in body["documents"]))
        # Actual API writes of manual facts; only memory enrichment may run.
        for kind, content in (("memory", "Tôi ưu tiên ôn tập buổi sáng. English learning preference."),
                              ("study", "Ghi chú học tập Việt / English. " + "Long manual note. " * 300)):
            code, ids = await p.request("UO", "POST", f"/memori/facts/{owner}?workspace_id={wid}",
                body=[{"content": content, "memory_type": kind, "source_type": "manual", "importance_score": 6.5}])
            code2, facts = await p.request("UO", "GET", f"/memori/facts/{owner}?workspace_id={wid}&memory_type={kind}")
            p.record("create_reload_" + kind, ["MEM-02"], code == code2 == 200 and len(ids) == 1
                and any(f["id"] == ids[0] and f["content"] == content.strip() and f["importance_score"] == 6.5
                        and f["memory_type"] == kind and f["source_type"] == "manual" for f in facts))
            fixture["created_" + kind] = ids[0]
        for data in ([{"content": "   "}], [{"content": "Invalid type", "memory_type": "wrong"}],
                     [{"content": "Invalid score", "importance_score": 11}]):
            code, _ = await p.request("UO", "POST", f"/memori/facts/{owner}?workspace_id={wid}", body=data)
            p.record("invalid_fact_" + str(len(p.results)), ["MEM-02"], code == 422)
        fact_id = fixture["created_study"]
        for pinned in (True, True, False, False):
            code, _ = await p.request("UO", "POST", f"/memori/facts/{fact_id}/pin?workspace_id={wid}&pinned={str(pinned).lower()}")
            async with AsyncSessionLocal() as db:
                row = await db.get(MemoriEntityFact, fact_id)
                okay = row.is_pinned == pinned and row.importance_score == (10 if pinned else 6.5) and row.memory_type == "study"
            p.record("pin_roundtrip_" + str(len(p.results)), ["MEM-04"], code == 200 and okay)
        code, _ = await p.request("UO", "PATCH", f"/memori/facts/{fact_id}/importance?workspace_id={wid}&importance_score=7.5")
        p.record("importance_changed", ["MEM-04"], code == 200)
        # Pending controls are explicitly seeded candidates, not LLM extraction.
        async with AsyncSessionLocal() as db:
            candidates = await PendingFactService(db).create_candidates(entity_id=str(owner), workspace_id=UUID(wid),
                conversation_id=UUID(fixture["conversation"]), facts=["Pending acceptance marker to reject", "Pending acceptance marker to approve"])
            await db.commit()
        fixture["pending"] = candidates
        code, pending = await p.request("UO", "GET", f"/memori/pending-facts/{owner}?workspace_id={wid}")
        async with AsyncSessionLocal() as db:
            active = await db.scalar(select(func.count()).select_from(MemoriEntityFact).where(MemoriEntityFact.entity_id == fixture["UO_entity"], MemoriEntityFact.content.like("Pending acceptance marker%")))
        p.record("pending_not_in_active_fact_store", ["MEM-08"], code == 200 and {x["id"] for x in pending} == set(candidates) and active == 0)
        code, _ = await p.request("UE", "POST", f"/memori/pending-facts/{editor}/{candidates[1]}/approve?workspace_id={wid}", body={"importance_score": 5})
        p.record("wrong_owner_pending_id_rejected", ["MEM-09"], code == 404)
        code, _ = await p.request("UO", "DELETE", f"/memori/pending-facts/{owner}/{candidates[0]}?workspace_id={wid}")
        p.record("reject_candidate", ["MEM-09"], code == 200)
        code, approved = await p.request("UO", "POST", f"/memori/pending-facts/{owner}/{candidates[1]}/approve?workspace_id={wid}", body={"importance_score": 8})
        again, _ = await p.request("UO", "POST", f"/memori/pending-facts/{owner}/{candidates[1]}/approve?workspace_id={wid}", body={"importance_score": 8})
        async with AsyncSessionLocal() as db:
            remaining = await db.scalar(select(func.count()).select_from(MemoriPendingFact).where(MemoriPendingFact.entity_id == fixture["UO_entity"]))
            active = list((await db.scalars(select(MemoriEntityFact).where(MemoriEntityFact.entity_id == fixture["UO_entity"], MemoriEntityFact.content.like("Pending acceptance marker%")))).all())
        p.record("approve_once_reject_has_no_fact", ["MEM-09"], code == 200 and again == 404 and remaining == 0
            and len(active) == 1 and active[0].content.endswith("approve") and active[0].importance_score == 8
            and approved["fact_ids"] == [active[0].id])
        # Real grading endpoints: synthetic user's answers, server-owned key.
        for kind, item_id, suffix, body in (
            ("quizzes", fixture["quiz"], "/attempt", {"answers": [1], "idempotency_key": "to170-quiz", "duration_seconds": 4}),
            ("flashcards", fixture["deck"], "/cards/c1", {"status": "known", "idempotency_key": "to170-card"}),
        ):
            code, _ = await p.request("UE", "PATCH", f"/study/{kind}/{item_id}{suffix}", body=body)
            async with AsyncSessionLocal() as db:
                rows = list((await db.scalars(select(LearningObservation).where(LearningObservation.source_id == UUID(item_id)))).all())
            p.record("observation_scoped_" + kind, ["DECISION-01"], code == 200 and len(rows) == 1
                and rows[0].user_id == editor and str(rows[0].workspace_id) == wid and rows[0].concept_id is not None
                and rows[0].source_type == ("quiz" if kind == "quizzes" else "flashcard")
                and rows[0].score == (0 if kind == "quizzes" else 1))
        fixture["browser_sessions_retained"] = ["UO", "UE", "UV", "UX"]
    except Exception as exc:
        error = type(exc).__name__
        print("to170 stopped", error, flush=True)
    finally:
        passed = error is None and before == _source_fingerprint() and all(r["status"] == "PASS" for r in p.results)
        write_json(out / "setup.json", {"passed": passed, "error_type": error, "source_before": before,
            "source_after": _source_fingerprint(), "fixture": fixture,
            "scope": "Owned real API/DB; metadata and practice fixtures explicitly seeded. Manual fact API may queue local enrichment. No cloud Study generation, email or ingestion claim."})
        await p.save(error, retain_browser_sessions=tuple(p.accounts) if passed else ())
        await async_engine.dispose()
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
