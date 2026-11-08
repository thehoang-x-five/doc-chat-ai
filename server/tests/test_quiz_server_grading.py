"""Server-owned quiz grading and payload/idempotency boundaries."""
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import delete, select

from app.api.deps import get_current_user
from app.api.v1 import study
from app.db.models import LearningConcept, LearnerMastery, LearningObservation, StudyQuizSet
from app.db.session import get_db


@pytest_asyncio.fixture
async def grading_quiz(db_session, workspace_id, user_id):
    title = "Server-graded synthetic quiz " + str(uuid4())
    quiz = StudyQuizSet(workspace_id=workspace_id, created_by=user_id, title=title,
        questions_json=[{"id": str(i), "question": "Fixture " + str(i),
            "options": ["A", "B", "C", "D"], "correct_index": 0} for i in range(3)], meta_json={})
    db_session.add(quiz)
    await db_session.commit()
    quiz_id = quiz.id
    app = FastAPI()
    app.include_router(study.router)

    async def database():
        yield db_session

    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client:
            yield quiz, client, app
    finally:
        await db_session.rollback()
        concept_ids = select(LearningConcept.id).where(LearningConcept.workspace_id == workspace_id, LearningConcept.title == title)
        await db_session.execute(delete(LearningObservation).where(LearningObservation.source_id == quiz_id))
        await db_session.execute(delete(LearnerMastery).where(LearnerMastery.concept_id.in_(concept_ids)))
        await db_session.execute(delete(LearningConcept).where(LearningConcept.workspace_id == workspace_id, LearningConcept.title == title))
        await db_session.execute(delete(StudyQuizSet).where(StudyQuizSet.id == quiz_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_public_quiz_grades_stored_key_not_forged_summary(grading_quiz, db_session, user_id, workspace_id):
    quiz, client, _ = grading_quiz
    body = {"answers": [0, 0, None], "score": 999, "total": 999, "idempotency_key": "server-grade-fixture"}
    response = await client.patch(f"/study/quizzes/{quiz.id}/attempt", json=body)
    assert response.status_code == 200, response.text
    output = response.json()
    assert output["last_score"] == 2 and output["last_total"] == 3 and output["best_score"] == 2
    attempt = output["meta"]["attempts"][-1]
    assert attempt["answers"] == [0, 0, None] and attempt["grading_version"] == "server-quiz-grading:v1"
    row = await db_session.scalar(select(LearningObservation).where(LearningObservation.source_id == quiz.id))
    assert row.user_id == user_id and row.workspace_id == workspace_id
    assert row.score == pytest.approx(2 / 3) and row.metadata_json["answers"] == [0, 0, None]
    assert row.metadata_json["grading_version"] == "server-quiz-grading:v1"
    repeated = await client.patch(f"/study/quizzes/{quiz.id}/attempt", json=body)
    assert repeated.status_code == 200 and len(repeated.json()["meta"]["attempts"]) == 1
    body["answers"] = [0, 0, 0]
    conflict = await client.patch(f"/study/quizzes/{quiz.id}/attempt", json=body)
    assert conflict.status_code == 422
    await db_session.refresh(quiz)
    assert quiz.last_score == 2 and len(quiz.meta_json["attempts"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"score": 3, "total": 3}, {"answers": []}, {"answers": [0]},
    {"answers": [True, 0, 0]}, {"answers": ["0", 0, 0]}, {"answers": [0.0, 0, 0]},
    {"answers": [-1, 0, 0]}, {"answers": [4, 0, 0]},
])
async def test_public_invalid_quiz_answers_do_not_create_observations(grading_quiz, db_session, payload):
    quiz, client, _ = grading_quiz
    response = await client.patch(f"/study/quizzes/{quiz.id}/attempt", json={
        **payload, "idempotency_key": "invalid-grade-fixture"})
    assert response.status_code == 422
    await db_session.refresh(quiz)
    assert quiz.last_score is None and quiz.meta_json == {}
    assert await db_session.scalar(select(LearningObservation.id).where(LearningObservation.source_id == quiz.id)) is None


@pytest.mark.asyncio
async def test_public_quiz_owner_boundary_precedes_grading(grading_quiz, db_session):
    quiz, client, app = grading_quiz
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uuid4())
    response = await client.patch(f"/study/quizzes/{quiz.id}/attempt", json={
        "answers": [0, 0, 0], "idempotency_key": "foreign-grade-fixture"})
    assert response.status_code == 404
    assert await db_session.scalar(select(LearningObservation.id).where(LearningObservation.source_id == quiz.id)) is None


@pytest.mark.asyncio
async def test_public_invalid_stored_key_fails_closed(grading_quiz, db_session):
    quiz, client, _ = grading_quiz
    quiz.questions_json = [{**question, "correct_index": True} for question in quiz.questions_json]
    await db_session.commit()
    response = await client.patch(f"/study/quizzes/{quiz.id}/attempt", json={
        "answers": [0, 0, 0], "idempotency_key": "bad-stored-key-fixture"})
    assert response.status_code == 422
    await db_session.refresh(quiz)
    assert quiz.last_score is None and quiz.meta_json == {}
