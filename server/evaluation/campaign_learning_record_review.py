"""Review real browser-generated synthetic learning records, without DB edits."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.db.models import LearningObservation, LearnerMastery, StudyQuizSet
from app.db.session import AsyncSessionLocal, async_engine
from app.services.learner.decision_engine import LearningDecisionEngine
from app.services.learner.profile_service import LearnerProfileService
from evaluation.runner import _source_fingerprint


async def run(args):
    root = Path(args.output_dir)
    root.mkdir(parents=True, exist_ok=False)
    browser = json.loads(Path(args.browser_receipt).read_text())
    assert browser["passed"] and browser["source_before"] == browser["source_after"]
    fixture, final = browser["fixture"], browser["final"]
    uid, wid, qid, did = (UUID(fixture[key]) for key in ("user_id", "workspace_id", "quiz_id", "deck_id"))
    before = _source_fingerprint()
    checks = []

    def check(name, okay):
        checks.append({"name": name, "passed": bool(okay)})
        print(name, bool(okay), flush=True)

    async with AsyncSessionLocal() as db:
        rows = list((await db.scalars(select(LearningObservation).where(
            LearningObservation.user_id == uid, LearningObservation.workspace_id == wid,
            LearningObservation.source_id.in_([qid, did])).order_by(LearningObservation.observed_at))).all())
        quiz_rows = [row for row in rows if row.source_type == "quiz" and row.source_id == qid]
        card_rows = [row for row in rows if row.source_type == "flashcard" and row.source_id == did]
        check("two_browser_quiz_attempts_create_two_scoped_observations", len(quiz_rows) == 2 and [r.score for r in quiz_rows] == [0, 1])
        check("one_browser_card_review_creates_one_scoped_observation", len(card_rows) == 1 and card_rows[0].score == 1)
        check("failed_submission_creates_no_extra_observation", len(rows) == 3 and len({r.idempotency_key for r in rows}) == 3)
        quiz = await db.get(StudyQuizSet, qid)
        check("stored_attempts_match_actual_browser_scores", [a["score"] for a in quiz.meta_json["attempts"]] == [0, 3]
              and quiz.last_score == final["last_score"] == 3)
        profile = await LearnerProfileService(db).load(user_id=uid, workspace_id=wid)
        observation_ids = {r.id for r in quiz_rows}
        quiz_concepts = [c for c in profile.concepts if observation_ids & set(c.source_ids)]
        check("profile_keeps_quiz_source_and_beta_smoothed_score", len(quiz_concepts) == 1
              and set(quiz_concepts[0].source_ids) == observation_ids
              and quiz_concepts[0].attempts == 2 and abs(quiz_concepts[0].mastery - .5) <= .0001)
        masteries = list((await db.scalars(select(LearnerMastery).where(
            LearnerMastery.user_id == uid, LearnerMastery.workspace_id == wid))).all())
        raw_before = [(str(m.id), m.mastery, m.attempts_count) for m in masteries]
        reread = await LearnerProfileService(db).load(user_id=uid, workspace_id=wid)
        check("reading_profile_does_not_append_observations", len(reread.signals) == len(profile.signals) == 3)
        for row in masteries:
            await db.refresh(row)
        check("reading_profile_does_not_mutate_raw_mastery", raw_before == [(str(m.id), m.mastery, m.attempts_count) for m in masteries])
        goal = "Based on my quiz progress, what should I learn next in 5 minutes?"
        decision = LearningDecisionEngine().rank(profile, goal=goal)
        check("real_record_ranker_respects_five_minute_constraint", 0 < decision.primary_action.estimated_minutes <= 5)
        check("decision_concept_is_from_scoped_profile_or_cold_start", decision.primary_action.concept_key is None
              or decision.primary_action.concept_key in {c.concept_key for c in profile.concepts})
        result = {"checks": checks, "passed": all(c["passed"] for c in checks),
                  "profile": profile.model_dump(mode="json"), "decision": decision.model_dump(mode="json"),
                  "observations": [{"id": str(r.id), "source_id": str(r.source_id), "source_type": r.source_type,
                                    "score": r.score, "concept_id": str(r.concept_id)} for r in rows],
                  "source_before": before, "source_after": _source_fingerprint(),
                  "scope": "Read-only DB/profile/ranker review after actual generation and browser submissions. The learner is synthetic; stored quiz scores are UI-submitted summaries, not an independently proctored assessment. No learning gain, expert utility or live LLM-decision claim."}
    await async_engine.dispose()
    (root / "review.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result["passed"] and before == result["source_after"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-receipt", required=True)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
