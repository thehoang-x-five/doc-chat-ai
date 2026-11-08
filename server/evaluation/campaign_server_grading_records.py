"""Read-only reconciliation of actual generated browser attempts and learner state."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.db.models import LearningObservation, LearnerMastery, StudyQuizSet
from app.db.session import AsyncSessionLocal, async_engine
from app.services.learner.profile_service import LearnerProfileService
from evaluation.runner import _source_fingerprint


async def run(args):
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    browser = json.loads(Path(args.browser_receipt).read_text())
    assert browser["passed"] and browser["source_before"] == browser["source_after"]
    fixture = browser["fixture"]
    uid, wid, qid = (UUID(fixture[key]) for key in ("user_id", "workspace_id", "quiz_id"))
    before, checks = _source_fingerprint(), []

    def check(name, okay):
        checks.append({"name": name, "passed": bool(okay)})

    async with AsyncSessionLocal() as db:
        quiz = await db.get(StudyQuizSet, qid)
        attempts = quiz.meta_json["attempts"]
        new = attempts[browser["baseline"]["attempts"]:browser["baseline"]["attempts"] + 2]
        check("two_browser_attempts_saved_with_server_grading", len(new) == 2 and [a["score"] for a in new] == [0, 3]
              and all(a["grading_version"] == "server-quiz-grading:v1" and len(a["answers"]) == 3 for a in new))
        rows = list((await db.scalars(select(LearningObservation).where(LearningObservation.source_id == qid)
                                      .order_by(LearningObservation.observed_at))).all())
        keys = {"quiz:" + str(qid) + ":" + a["idempotency_key"] for a in new}
        new_rows = [r for r in rows if r.idempotency_key in keys]
        check("each_browser_attempt_has_exactly_one_observation", len(new_rows) == len(keys) == 2
              and [r.score for r in new_rows] == [0, 1])
        check("scoped_observation_answers_match_persisted_attempts", all(
            r.user_id == uid and r.workspace_id == wid
            and r.metadata_json["answers"] == next(a["answers"] for a in new if r.idempotency_key.endswith(a["idempotency_key"]))
            and r.metadata_json["grading_version"] == "server-quiz-grading:v1" for r in new_rows))
        check("failed_submit_does_not_create_extra_attempt_or_observation", len(attempts) == browser["baseline"]["attempts"] + 2
              and len(rows) == len(attempts) and len({r.idempotency_key for r in rows}) == len(rows))
        mastery = await db.scalar(select(LearnerMastery).where(LearnerMastery.user_id == uid,
            LearnerMastery.workspace_id == wid, LearnerMastery.concept_id == rows[0].concept_id))
        expected_mean = sum(r.score for r in rows) / len(rows)
        check("raw_mastery_matches_all_submitted_scores", mastery.attempts_count == len(rows) and abs(mastery.mastery - expected_mean) < .0002)
        profile = await LearnerProfileService(db).load(user_id=uid, workspace_id=wid)
        source_ids = {r.id for r in rows}
        concepts = [c for c in profile.concepts if source_ids & set(c.source_ids)]
        expected_smoothed = round((sum(r.score for r in rows) + 1) / (len(rows) + 2), 4)
        check("profile_smooths_once_and_preserves_observation_provenance", len(concepts) == 1
              and concepts[0].attempts == len(rows) and set(concepts[0].source_ids) == source_ids
              and concepts[0].mastery == expected_smoothed)
        snapshot = (mastery.mastery, mastery.attempts_count)
        reread = await LearnerProfileService(db).load(user_id=uid, workspace_id=wid)
        await db.refresh(mastery)
        check("profile_reread_does_not_modify_mastery_or_append_signals", snapshot == (mastery.mastery, mastery.attempts_count)
              and len(reread.signals) == len(profile.signals))
        result = {"passed": all(c["passed"] for c in checks), "checks": checks,
                  "new_attempts": new, "quiz_observations": len(rows), "raw_mean": mastery.mastery,
                  "smoothed_mastery": expected_smoothed, "profile_confidence": profile.profile_confidence,
                  "source_before": before, "source_after": _source_fingerprint(),
                  "scope": "Read-only reconciliation after actual generated quiz/browser submissions. Intentional wrong/correct answers are synthetic; server grading is not proctoring, expert review or causal learning gain."}
    await async_engine.dispose()
    (out / "review.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"passed": result["passed"], "checks": len(checks)}))
    return result["passed"] and before == result["source_after"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-receipt", required=True)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
