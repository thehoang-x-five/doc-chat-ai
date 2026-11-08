"""Actual HTTP grading of a new explicitly synthetic owned quiz; no AI grading."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from sqlalchemy import select

from app.db.models import LearningObservation, StudyQuizSet, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.runner import _source_fingerprint
from evaluation.upload_chat_e2e import _auth


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    uid = UUID("01ddb1f6-3c93-49d9-9fc2-c21b152561fb")
    wid = UUID("11087246-57ef-43e7-a4ab-08ce54506d46")
    before, checks, error = _source_fingerprint(), [], None
    qid = None

    def check(name, okay):
        checks.append({"name": name, "passed": bool(okay)})
        print(name, bool(okay), flush=True)

    async def snapshot():
        async with AsyncSessionLocal() as db:
            quiz = await db.get(StudyQuizSet, qid)
            rows = list((await db.scalars(select(LearningObservation).where(LearningObservation.source_id == qid))).all())
            return {"last_score": quiz.last_score, "attempts": len((quiz.meta_json or {}).get("attempts", [])),
                    "observations": len(rows), "scores": [r.score for r in rows],
                    "all_scoped": all(r.user_id == uid and r.workspace_id == wid for r in rows),
                    "all_server_graded": all(r.metadata_json.get("grading_version") == "server-quiz-grading:v1" for r in rows)}

    try:
        async with AsyncSessionLocal() as db:
            assert await db.get(WorkspaceUser, (wid, uid)) is not None
            quiz = StudyQuizSet(workspace_id=wid, created_by=uid, title="Labelled server grading boundary fixture " + str(uuid4()),
                questions_json=[{"id": str(i), "question": "Synthetic key check " + str(i),
                    "options": ["A", "B", "C", "D"], "correct_index": 0} for i in range(3)],
                source_mode="manual", meta_json={"acceptance_fixture": True, "not_generated": True})
            db.add(quiz)
            await db.commit()
            qid = quiz.id
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=30, trust_env=False,
                                     headers={"Authorization": "Bearer " + await _auth(uid)}) as client:
            route = f"/api/v1/study/quizzes/{qid}/attempt"
            invalid = [{"score": 3, "total": 3}, {"answers": []}, {"answers": [0]},
                       {"answers": [True, 0, 0]}, {"answers": ["0", 0, 0]}, {"answers": [0.0, 0, 0]},
                       {"answers": [-1, 0, 0]}, {"answers": [4, 0, 0]}]
            for index, payload in enumerate(invalid):
                response = await client.patch(route, json={**payload, "idempotency_key": "invalid-" + str(uuid4())})
                check("invalid_payload_" + str(index) + "_rejected", response.status_code == 422)
            state = await snapshot()
            check("all_invalid_calls_leave_quiz_and_observations_unchanged", state["attempts"] == state["observations"] == 0 and state["last_score"] is None)
            payload = {"answers": [0, 1, None], "score": 999, "total": 999, "idempotency_key": "grade-" + str(uuid4())}
            replies = await asyncio.gather(*(client.patch(route, json=payload) for _ in range(3)))
            check("concurrent_same_attempt_all_return_server_score", all(r.status_code == 200 and r.json()["last_score"] == 1
                  and r.json()["last_total"] == 3 for r in replies))
            check("server_persists_selected_answers_not_claimed_summary", all(r.json()["meta"]["attempts"][-1]["answers"] == [0, 1, None]
                  and r.json()["meta"]["attempts"][-1]["grading_version"] == "server-quiz-grading:v1" for r in replies))
            state = await snapshot()
            check("one_scoped_observation_for_three_deliveries", state["attempts"] == state["observations"] == 1
                  and state["all_scoped"] and state["all_server_graded"] and abs(state["scores"][0] - 1 / 3) < .0001)
            conflict = await client.patch(route, json={**payload, "answers": [0, 0, 0]})
            check("key_reuse_with_changed_answers_rejected_without_write", conflict.status_code == 422 and await snapshot() == state)
            payload.update(answers=[0, 0, 0], idempotency_key="grade-" + str(uuid4()))
            response = await client.patch(route, json=payload)
            check("new_attempt_graded_from_stored_key", response.status_code == 200 and response.json()["last_score"] == 3)
            reloaded = await client.get(f"/api/v1/study/quizzes/{qid}")
            check("reloaded_answer_history_and_best_score_match", reloaded.status_code == 200
                  and reloaded.json()["best_score"] == 3 and len(reloaded.json()["meta"]["attempts"]) == 2
                  and reloaded.json()["meta"]["attempts"][-1]["answers"] == [0, 0, 0])
    except Exception as exc:
        error = type(exc).__name__
    finally:
        result = {"passed": error is None and len(checks) == 15 and all(c["passed"] for c in checks),
                  "error_type": error, "checks": checks, "user_id": str(uid), "workspace_id": str(wid), "quiz_id": str(qid),
                  "source_before": before, "source_after": _source_fingerprint(),
                  "scope": "Actual HTTP/DB concurrency and forged score controls on one new labelled synthetic quiz. Answers are not hidden from a self-study user; server grading is not proctoring or independent expert content validation."}
        (out / "probe.json").write_text(json.dumps(result, indent=2) + "\n")
        await async_engine.dispose()
    return result["passed"] and before == result["source_after"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
