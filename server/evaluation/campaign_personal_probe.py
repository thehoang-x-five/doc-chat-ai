"""Owned live API checks for personal memory, assessment and notification scope.

Fixtures are seeded explicitly, not generated learning artifacts or real learners.
No provider generation, mail, existing personal rows or product job mutation.
"""
from __future__ import annotations

import argparse
import asyncio
import struct
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select

from app.db.models import (
    LearningObservation, MemoriEntity, MemoriEntityFact,
    Notification, StudyFlashcardDeck, StudyQuizSet,
)
from app.db.session import AsyncSessionLocal, async_engine
from app.services.memori.extraction import embed_texts_sync
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    probe = AcceptanceProbe(out)
    before = _source_fingerprint()
    error = None
    ids = {}
    try:
        for actor in ("UO", "UE", "UV", "UX"):
            await probe.account(actor)
        wid = await probe.workspace("UO", "final-personal-" + out.name)
        other_wid = await probe.workspace("UO", "final-personal-other-" + out.name)
        owner = probe.accounts["UO"]["id"]
        editor = probe.accounts["UE"]["id"]
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/members",
                body={"email": probe.accounts[actor]["email"], "role": role})
            assert code == 201
        marker = "Acceptance private notebook marker"
        vector = (await asyncio.to_thread(embed_texts_sync, marker))[0]
        async with AsyncSessionLocal() as db:
            for actor in ("UO", "UE"):
                entity = MemoriEntity(external_id=probe.accounts[actor]["id"], workspace_id=UUID(wid))
                db.add(entity)
                await db.flush()
                fact = MemoriEntityFact(entity_id=entity.id,
                    content=marker if actor == "UO" else "Editor synthetic study note",
                    memory_type="memory" if actor == "UO" else "study", source_type="manual",
                    importance_score=7.0, content_embedding=struct.pack(f"{len(vector)}f", *vector))
                db.add(fact)
                await db.flush()
                ids[actor + "_fact"] = fact.id
            quiz = StudyQuizSet(workspace_id=UUID(wid), created_by=UUID(editor),
                title="Synthetic learner Algebra", source_mode="manual",
                questions_json=[{"id": str(i), "question": "Fixture question " + str(i),
                    "options": ["A", "B", "C", "D"], "correct_index": 0} for i in range(3)],
                source_chunks_json=[], meta_json={"acceptance_fixture": True})
            deck = StudyFlashcardDeck(workspace_id=UUID(wid), created_by=UUID(editor),
                title="Synthetic learner flashcards", source_mode="manual",
                cards_json=[{"id": "fixture-card", "front": "Synthetic Algebra", "back": "Fixture only"}],
                source_chunks_json=[], meta_json={"acceptance_fixture": True})
            db.add_all([quiz, deck])
            notifications = [Notification(recipient_user_id=UUID(actor_id), title="Owned fixture " + str(i),
                message="Synthetic API scope fixture", type="system", severity="info")
                for i, actor_id in enumerate((owner, owner, editor))]
            db.add_all(notifications)
            await db.flush()
            ids.update(quiz=str(quiz.id), deck=str(deck.id), notifications=[str(n.id) for n in notifications])
            await db.commit()
        write_json(out / "fixture_manifest.json", {"workspace_id": wid, "other_workspace_id": other_wid,
            "ids": ids, "seeded_not_generated": True, "synthetic_learner": True,
            "provider_generation_performed": False, "user_ids": {a: v["id"] for a, v in probe.accounts.items()}})

        code, data = await probe.request("UE", "POST", f"/memori/recall?workspace_id={wid}",
            body={"query": marker, "limit": 10})
        probe.record("recall_omitted_entity_never_reads_other_member", ["ACL-14", "MEM-16", "SEC-13"],
            code == 200 and ids["UO_fact"] not in [f["id"] for f in data.get("facts", [])], http_status=code)
        for actor in ("UE", "UV", "UX"):
            for family in ("facts", "preferences", "attributes", "stats", "knowledge-graph", "pending-facts", "analytics/health", "analytics/usage"):
                code, _ = await probe.request(actor, "GET", f"/memori/{family}/{owner}?workspace_id={wid}")
                probe.record(f"personal_{family}_denied_{actor}", ["ACL-14", "MEM-19", "SEC-13"], code == 403, http_status=code)
        for family, field, key in (("preferences", "preferences", "language"), ("attributes", "attributes", "skill")):
            code, data = await probe.request("UO", "POST", f"/memori/{family}/{owner}?workspace_id={wid}",
                body={field: {key: "fixture-value"}})
            item_id = data["preference_ids" if family == "preferences" else "attribute_ids"][0]
            probe.record(f"own_{family}_create", ["MEM-19"], code == 200 and data["added"] == 1)
            code, data = await probe.request("UO", "GET", f"/memori/{family}/{owner}?workspace_id={wid}")
            probe.record(f"own_{family}_read", ["MEM-19"], code == 200 and "fixture-value" in str(data[field]))
            route = f"/memori/{family}/{editor}/{item_id}?workspace_id={wid}"
            for method in ("PUT", "DELETE"):
                code, _ = await probe.request("UE", method, route + ("&value=must-not-write" if method == "PUT" else ""))
                probe.record(f"{family}_foreign_id_with_own_entity_{method}", ["MEM-19", "ACL-12"], code == 404, http_status=code)
            route = f"/memori/{family}/{owner}/{item_id}?workspace_id={other_wid}"
            code, _ = await probe.request("UO", "PUT", route + "&value=wrong-workspace")
            probe.record(f"{family}_wrong_workspace", ["MEM-19", "ACL-12"], code == 404, http_status=code)
            route = f"/memori/{family}/{owner}/{item_id}?workspace_id={wid}"
            code, _ = await probe.request("UO", "PUT", route + "&value=updated-fixture&importance=6")
            probe.record(f"own_{family}_update", ["MEM-19"], code == 200)
            code, _ = await probe.request("UO", "DELETE", route)
            after, data = await probe.request("UO", "GET", f"/memori/{family}/{owner}?workspace_id={wid}")
            probe.record(f"own_{family}_delete_persists", ["MEM-19"], code == after == 200 and not data[field])
        for method in ("DELETE", "PATCH"):
            suffix = "/content" if method == "PATCH" else ""
            code, _ = await probe.request("UE", method, f"/memori/facts/{ids['UO_fact']}{suffix}?workspace_id={wid}",
                body={"content": "Must not replace private fact"} if method == "PATCH" else None)
            probe.record(f"foreign_fact_{method}_denied", ["ACL-14", "MEM-19"], code == 403)
        code, _ = await probe.request("UE", "POST", f"/memori/facts/bulk-delete?workspace_id={wid}",
            body={"fact_ids": [ids["UE_fact"], ids["UO_fact"]]})
        async with AsyncSessionLocal() as db:
            remain = list((await db.scalars(select(MemoriEntityFact.id).where(
                MemoriEntityFact.id.in_([ids["UE_fact"], ids["UO_fact"]])))).all())
        probe.record("mixed_owner_bulk_delete_atomic", ["ACL-08", "MEM-05"], code == 403 and len(remain) == 2)
        for actor in ("UO", "UE"):
            entity_id = probe.accounts[actor]["id"]
            for kind, count in (("memory", int(actor == "UO")), ("study", int(actor == "UE"))):
                code, data = await probe.request(actor, "GET", f"/memori/facts/{entity_id}?workspace_id={wid}&memory_type={kind}")
                probe.record(f"filter_{actor}_{kind}", ["MEM-01"], code == 200 and len(data) == count)
            code, data = await probe.request(actor, "GET", f"/memori/stats/{entity_id}?workspace_id={wid}&timezone_offset_minutes=-420")
            probe.record(f"stats_{actor}_match_fixture", ["MEM-15"], code == 200 and data["total_facts"] == 1
                and data["facts_today"] == 1 and sum(b["count"] for b in data["hourly_activity"]) == 1
                and abs(data["avg_importance"] - 7) < .001)
        code, _ = await probe.request("UE", "DELETE", f"/memori/cleanup/{owner}?workspace_id={wid}")
        probe.record("foreign_cleanup_denied", ["MEM-19"], code == 403)
        code, data = await probe.request("UE", "DELETE", f"/memori/cleanup/{editor}?workspace_id={wid}")
        probe.record("own_cleanup_preserves_high_importance", ["MEM-19"], code == 200 and data["deleted_count"] == 0)

        for actor in ("UO", "UV", "UX"):
            for kind, item_id in (("quizzes", ids["quiz"]), ("flashcards", ids["deck"])):
                code, _ = await probe.request(actor, "GET", f"/study/{kind}/{item_id}")
                probe.record(f"personal_{kind}_denied_{actor}", ["ACL-14", "DECISION-01"], code == 404)
        for score, total in ((4, 3), (1, 999)):
            code, _ = await probe.request("UE", "PATCH", f"/study/quizzes/{ids['quiz']}/attempt",
                body={"score": score, "total": total, "idempotency_key": "invalid-" + str(uuid4())})
            probe.record(f"quiz_invalid_score_or_total_{score}_{total}", ["DECISION-01"], code == 422, http_status=code)
        # Same real endpoint, same idempotency key, concurrent independent HTTP requests.
        payload = {"answers": [0, 1, 1], "idempotency_key": "attempt-" + str(uuid4()), "duration_seconds": 30}
        outcomes = await asyncio.gather(*(probe.request("UE", "PATCH", f"/study/quizzes/{ids['quiz']}/attempt", body=payload) for _ in range(3)))
        flash = {"status": "known", "idempotency_key": "review-" + str(uuid4())}
        reviews = await asyncio.gather(*(probe.request("UE", "PATCH", f"/study/flashcards/{ids['deck']}/cards/fixture-card", body=flash) for _ in range(3)))
        async with AsyncSessionLocal() as db:
            observations = list((await db.scalars(select(LearningObservation).where(
                LearningObservation.source_id.in_([UUID(ids["quiz"]), UUID(ids["deck"])])))).all())
            quiz_rows = [o for o in observations if o.source_type == "quiz"]
            flash_rows = [o for o in observations if o.source_type == "flashcard"]
            deck = await db.get(StudyFlashcardDeck, UUID(ids["deck"]))
        probe.record("quiz_concurrent_submission_once", ["DECISION-02"], all(c == 200 for c, _ in outcomes)
            and len(quiz_rows) == 1, observation_count=len(quiz_rows))
        probe.record("flashcard_concurrent_review_once", ["DECISION-02"], all(c == 200 for c, _ in reviews)
            and len(flash_rows) == 1 and deck.cards_json[0]["review_count"] == 1, observation_count=len(flash_rows))
        probe.record("assessment_observation_principal_and_scope", ["DECISION-01"], bool(observations)
            and all(str(o.user_id) == editor and str(o.workspace_id) == wid for o in observations))

        code, data = await probe.request("UO", "GET", "/notifications/inbox?limit=1&offset=0")
        next_code, next_data = await probe.request("UO", "GET", "/notifications/inbox?limit=1&offset=1")
        probe.record("notification_paging_total_unread", ["OPSUI-08"], code == next_code == 200 and data["total"] == next_data["total"] == 2
            and data["unread_count"] == 2 and data["items"][0]["id"] != next_data["items"][0]["id"])
        foreign = ids["notifications"][2]
        code, _ = await probe.request("UO", "PUT", f"/notifications/{foreign}/read")
        async with AsyncSessionLocal() as db:
            untouched = not (await db.get(Notification, UUID(foreign))).is_read
        probe.record("foreign_notification_read_denied_without_write", ["OPSUI-08", "ACL-07"], code == 404 and untouched)
        own_note = ids["notifications"][0]
        code, first = await probe.request("UO", "PUT", f"/notifications/{own_note}/read")
        again, second = await probe.request("UO", "PUT", f"/notifications/{own_note}/read")
        probe.record("notification_read_one_idempotent", ["OPSUI-08"], code == again == 200 and first["is_read"]
            and first["read_at"] == second["read_at"])
        code, _ = await probe.request("UO", "PUT", "/notifications/read-all")
        after, data = await probe.request("UO", "GET", "/notifications/inbox?unread_only=true")
        async with AsyncSessionLocal() as db:
            untouched = not (await db.get(Notification, UUID(foreign))).is_read
        probe.record("notification_read_all_is_personal", ["OPSUI-08"], code == after == 200
            and data["unread_count"] == 0 and data["total"] == 0 and untouched)
        code, _ = await probe.request("UO", "POST", "/notifications", body={"title": "No broadcast", "message": "Fixture", "broadcast": True})
        probe.record("nonadmin_cannot_broadcast", ["OPSUI-08"], code == 403)
        code, _ = await probe.request("UO", "POST", "/notifications/review-reminder?timezone_name=Not_A_Zone")
        probe.record("review_reminder_invalid_timezone", ["OPSUI-09"], code == 400)
    except Exception as exc:
        error = type(exc).__name__
        print("personal probe stopped", error, flush=True)
    finally:
        await probe.save(error_type=error)
        write_json(out / "source_check.json", {"source_before": before, "source_after": _source_fingerprint()})
        await async_engine.dispose()
    return error is None and all(row["status"] == "PASS" for row in probe.results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
