"""Personal recall and assessment boundaries; separate from live provider evidence."""
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from pydantic import ValidationError
from sqlalchemy import delete, select

from app.api.deps import get_current_user
from app.api.v1 import memori
from app.db.models import LearningConcept, LearnerMastery, LearningObservation, StudyFlashcardDeck, StudyQuizSet
from app.db.session import AsyncSessionLocal, get_db
from app.schemas.study import QuizAttemptRequest
from app.services.study.study_practice_service import StudyPracticeService


@pytest.mark.asyncio
@pytest.mark.parametrize("explicit_entity", [False, True])
async def test_recall_defaults_to_authenticated_entity_not_workspace(monkeypatch, explicit_entity):
    uid, wid = uuid4(), uuid4()
    seen = []

    class Manager:
        def __init__(self, db, config):
            seen.append(config.entity_id)

        async def recall_for_query(self, **kwargs):
            seen.append(kwargs["entity_id"])
            return []

    monkeypatch.setattr(memori, "MemoriManager", Manager)
    app = FastAPI()
    app.include_router(memori.router)
    app.dependency_overrides[memori.require_memori_access] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uid)
    app.dependency_overrides[get_db] = lambda: None
    path = f"/memori/recall?workspace_id={wid}"
    if explicit_entity:
        path += f"&entity_id={uid}"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client:
        response = await client.post(path, json={"query": "private fixture"})
    assert response.status_code == 200
    assert seen == [str(uid), str(uid)]


@pytest.mark.asyncio
async def test_recall_foreign_conversation_rejected_before_search(monkeypatch):
    uid, wid, cid = uuid4(), uuid4(), uuid4()
    db = SimpleNamespace(scalar=AsyncMock(return_value=None))
    manager = AsyncMock()
    monkeypatch.setattr(memori, "MemoriManager", manager)
    app = FastAPI()
    app.include_router(memori.router)
    app.dependency_overrides[memori.require_memori_access] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uid)
    app.dependency_overrides[get_db] = lambda: db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client:
        response = await client.post(f"/memori/recall?workspace_id={wid}&conversation_id={cid}", json={"query": "fixture"})
    assert response.status_code == 404
    manager.assert_not_called()
    params = db.scalar.await_args.args[0].compile().params.values()
    assert wid in params and cid in params


@pytest.mark.parametrize("score,total", [(4, 3), (1, 0), (-1, 3)])
def test_invalid_quiz_score_rejected_by_schema(score, total):
    with pytest.raises(ValidationError):
        QuizAttemptRequest(score=score, total=total, idempotency_key="fixture-key")


@pytest.mark.asyncio
@pytest.mark.parametrize("answers", [[], [0], [0, 0, 0, 0], [4, 0, 0], [-1, 0, 0], [True, 0, 0], ["0", 0, 0]])
async def test_invalid_quiz_attempt_does_not_mutate_assessment(db_session, workspace_id, user_id, answers):
    quiz = StudyQuizSet(workspace_id=workspace_id, created_by=user_id, title="Owned validation fixture",
        questions_json=[{"id": str(i), "options": ["A", "B", "C", "D"], "correct_index": 0} for i in range(3)], meta_json={})
    db_session.add(quiz)
    await db_session.commit()
    quiz_id = quiz.id
    try:
        with pytest.raises(ValueError, match="stored question set|option range"):
            await StudyPracticeService(db_session).record_quiz_attempt(quiz, answers, "invalid-fixture-key")
        await db_session.refresh(quiz)
        assert quiz.last_score is None and quiz.last_total is None and quiz.meta_json == {}
        assert await db_session.scalar(select(LearningObservation.id).where(LearningObservation.source_id == quiz_id)) is None
    finally:
        await db_session.rollback()
        await db_session.execute(delete(StudyQuizSet).where(StudyQuizSet.id == quiz_id))
        await db_session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["quiz", "flashcards"])
async def test_waiting_practice_write_refreshes_preloaded_state(db_session, workspace_id, user_id, kind):
    title = "Stale practice fixture " + str(uuid4())
    model = StudyQuizSet if kind == "quiz" else StudyFlashcardDeck
    payload = {"questions_json": [{"id": str(i), "options": ["A", "B", "C", "D"], "correct_index": 0} for i in range(3)]} if kind == "quiz" else {
        "cards_json": [{"id": "card", "front": title, "back": "Owned fixture"}]}
    item = model(workspace_id=workspace_id, created_by=user_id, title=title, meta_json={}, **payload)
    db_session.add(item)
    await db_session.commit()
    item_id = item.id
    try:
        async with AsyncSessionLocal() as first, AsyncSessionLocal() as waiting:
            a = await first.get(model, item_id)
            b = await waiting.get(model, item_id)
            if kind == "quiz":
                await StudyPracticeService(first).record_quiz_attempt(a, [0, 0, 1], "first-practice-key")
                await StudyPracticeService(waiting).record_quiz_attempt(b, [0, 1, 1], "waiting-practice-key")
                assert b.best_score == 2
                assert len(b.meta_json["attempts"]) == 2
            else:
                await StudyPracticeService(first).update_flashcard_status(a, "card", "known", "first-practice-key")
                await StudyPracticeService(waiting).update_flashcard_status(b, "card", "known", "waiting-practice-key")
                assert b.cards_json[0]["review_count"] == 2
                assert b.cards_json[0]["interval_days"] == 2
    finally:
        await db_session.rollback()
        concept_ids = select(LearningConcept.id).where(LearningConcept.workspace_id == workspace_id, LearningConcept.title == title)
        await db_session.execute(delete(LearningObservation).where(LearningObservation.source_id == item_id))
        await db_session.execute(delete(LearnerMastery).where(LearnerMastery.concept_id.in_(concept_ids)))
        await db_session.execute(delete(LearningConcept).where(LearningConcept.workspace_id == workspace_id, LearningConcept.title == title))
        await db_session.execute(delete(model).where(model.id == item_id))
        await db_session.commit()
