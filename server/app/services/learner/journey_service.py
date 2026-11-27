"""Versioned personal journeys backed by existing goals and canonical grading."""
from datetime import datetime, timedelta, timezone
import json
from uuid import UUID, uuid4
from fastapi import HTTPException
from sqlalchemy import select
from app.db.models import LearningGoal, LearningObservation, StudyArtifact, StudyQuizSet, StudyFlashcardDeck
from app.services.study.scoped_sources import access, digest, snapshot

VERSION = "learning-journey:v1"
LEARNING_ARTIFACTS = {"summary", "study_guide", "key_concepts", "faq", "mock_exam", "case_study", "mind_map",
    "canvas_board", "compare_sources", "annotated_reading", "study_plan", "audio_script", "exam_outline", "five_min_lesson"}


def initial():
    return {"version": VERSION, "revision": 0, "profile": {}, "draft": None, "path": None,
        "history": [], "sessions": [], "progress": {}, "receipts": {}, "status": "active"}


def objectives(path):
    return [item for module in (path or {}).get("modules", []) for item in module["objectives"]]


async def owned(db, owner, workspace, key, *, lock=False):
    await access(db, owner, workspace, lock=lock)
    query = select(LearningGoal).where(LearningGoal.id == key, LearningGoal.user_id == owner, LearningGoal.workspace_id == workspace)
    row = await db.scalar((query.with_for_update() if lock else query).execution_options(populate_existing=True))
    if row is None:
        raise HTTPException(404, "Learning goal not found")
    return row


def data(row):
    return json.loads(json.dumps((row.constraints_json or {}).get("journey") or initial()))


def duplicate(state, body):
    old = state["receipts"].get(str(body.idempotency_key))
    if old:
        if old != digest(body.model_dump(mode="json")):
            raise HTTPException(409, "Journey request key conflict")
        return True
    if state["revision"] != body.expected_revision or len(state["receipts"]) >= 256:
        raise HTTPException(409, "Journey changed or action limit reached")
    return False


async def save(db, row, state, body):
    state["receipts"][str(body.idempotency_key)] = digest(body.model_dump(mode="json"))
    state["revision"] += 1
    row.constraints_json = {**(row.constraints_json or {}), "journey": state}
    row.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return state


async def outline(db, owner, key, body):
    row = await owned(db, owner, body.workspace_id, key, lock=True)
    state = data(row)
    if duplicate(state, body):
        return state
    if state["status"] != "active" or len(state["history"]) >= 32:
        raise HTTPException(409, "Journey is archived or version limit reached")
    ids = sorted({item for module in body.modules for objective in module.objectives for item in objective.document_ids}, key=str)
    receipts = await snapshot(db, owner, body.workspace_id, ids, lock=True)
    state["draft"] = {"id": str(uuid4()), "version": (state["path"] or {}).get("version", 0) + 1,
        "modules": [module.model_dump(mode="json") for module in body.modules], "sources": receipts,
        "profile": body.profile.model_dump()}
    # Stable identity may move but cannot silently acquire another meaning.
    previous = {item["id"]: item for path in [*state["history"], state["path"]] for item in objectives(path)}
    for item in objectives(state["draft"]):
        item["semantic_hash"] = digest({key: value for key, value in item.items() if key != "id"})
        if item["id"] in previous and item["semantic_hash"] != previous[item["id"]]["semantic_hash"]:
            raise HTTPException(409, "Changed objectives need new IDs; prior learning evidence is retained")
    return await save(db, row, state, body)


async def validate_path(db, row, path):
    if path is None:
        raise HTTPException(409, "Commit a learning outline first")
    await snapshot(db, row.user_id, row.workspace_id, [item["id"] for item in path["sources"]], expected=path["sources"], lock=True)


async def resource(db, row, session):
    model = {"quiz": StudyQuizSet, "flashcards": StudyFlashcardDeck, "artifact": StudyArtifact}[session["resource_kind"]]
    value = await db.scalar(select(model).where(model.id == UUID(session["resource_id"]), model.workspace_id == row.workspace_id,
        model.created_by == row.user_id).with_for_update().execution_options(populate_existing=True))
    if value is None:
        raise HTTPException(404, "Linked learning activity not found")
    sources = {item["id"] for item in session["sources"]}
    if not set(map(str, value.document_ids or [])).issubset(sources):
        raise HTTPException(409, "Activity is outside objective sources")
    legacy_version = None
    if isinstance(value, StudyQuizSet):
        version = digest(value.questions_json)
    elif isinstance(value, StudyFlashcardDeck):
        legacy_version = digest([{k: v for k, v in item.items() if k not in {
            "status", "last_reviewed_at", "next_review_at"}} for item in value.cards_json])
        version = digest([{k: v for k, v in item.items() if k not in {
            "status", "last_reviewed_at", "next_review_at", "review_count", "interval_days"}} for item in value.cards_json])
    else:
        if value.artifact_type not in LEARNING_ARTIFACTS:
            raise HTTPException(409, "Choose a learning activity, not a generated file")
        version = digest([value.artifact_type, value.content_markdown, value.source_chunks_json])
    if session.get("resource_hash") and session["resource_hash"] not in {version, legacy_version}:
        raise HTTPException(409, "Activity/rubric changed; start a new session")
    session["resource_hash"] = version
    return value


async def act(db, owner, key, body):
    row = await owned(db, owner, body.workspace_id, key, lock=True)
    state = data(row)
    if duplicate(state, body):
        return state
    active = next((item for item in reversed(state["sessions"]) if item["status"] in {"active", "paused", "waiting_question"}), None)
    if body.action == "archive":
        state["status"] = "archived"
        if active:
            active["status"] = "paused"
    elif state["status"] != "active":
        raise HTTPException(409, "Journey is archived")
    elif body.action == "commit":
        if active:
            raise HTTPException(409, "Finish the current session before replacing its path")
        await validate_path(db, row, state["draft"])
        if state["path"]:
            state["history"].append(state["path"])
        state["path"], state["profile"], state["draft"] = state["draft"], state["draft"]["profile"], None
    else:
        await validate_path(db, row, state["path"])
        if body.action == "start":
            if active or len(state["sessions"]) >= 100 or not body.resource_id or not body.resource_kind:
                raise HTTPException(409, "Finish the active session or choose an activity")
            objective = next((item for item in objectives(state["path"]) if item["id"] == str(body.objective_id)), None)
            if objective is None:
                raise HTTPException(404, "Learning objective not found")
            missing = [item for item in objective["prerequisites"] if not state["progress"].get(item, {}).get("satisfied")]
            if missing and not body.override:
                raise HTTPException(409, "Prerequisites need independent evidence or explicit override")
            session = {"id": str(uuid4()), "objective_id": objective["id"], "objective_hash": objective["semantic_hash"],
                "path_version": state["path"]["version"], "resource_id": str(body.resource_id), "resource_kind": body.resource_kind,
                "sources": [item for item in state["path"]["sources"] if item["id"] in objective["document_ids"]],
                "status": "active", "assistance": False, "override": body.override,
                "pending_question": "", "handoff": "", "started_at": datetime.now(timezone.utc).isoformat()}
            await resource(db, row, session)
            state["sessions"].append(session)
        elif active:
            await resource(db, row, active)
            if body.action == "hint":
                active["assistance"] = True
            elif body.action == "question":
                if not body.text.strip():
                    raise HTTPException(422, "Question cannot be empty")
                active["pending_question"], active["status"] = body.text, "waiting_question"
            elif body.action == "pause":
                active["status"], active["handoff"] = "paused", body.text
            elif body.action == "resume":
                active["status"] = "active"
                if body.text:
                    active["handoff"], active["pending_question"] = body.text, ""
            elif body.action == "finish":
                active["status"], active["handoff"] = "engagement_only", body.text
            else:
                raise HTTPException(409, "Journey action unavailable")
        else:
            raise HTTPException(409, "No current learning session")
    return await save(db, row, state, body)


async def attempt(db, owner, key, body):
    row = await owned(db, owner, body.workspace_id, key, lock=True)
    state = data(row)
    if duplicate(state, body):
        return state
    session = next((item for item in reversed(state["sessions"]) if item["status"] == "active"), None)
    if state["status"] != "active" or not session or session["resource_kind"] != "quiz":
        raise HTTPException(409, "Open an active quiz session first")
    await validate_path(db, row, state["path"])
    quiz = await resource(db, row, session)
    from app.services.study.study_practice_service import StudyPracticeService
    nonce = "journey:" + session["id"] + ":" + str(body.idempotency_key)
    await StudyPracticeService(db).record_quiz_attempt(quiz, body.answers, nonce,
        assistance=session["assistance"], commit=False)
    # Canonical server grading is the sole authority, never a client score.
    observation = await db.scalar(select(LearningObservation).where(LearningObservation.user_id == owner,
        LearningObservation.workspace_id == body.workspace_id, LearningObservation.idempotency_key == f"quiz:{quiz.id}:{nonce}"))
    session["status"] = "assisted" if session["assistance"] else "assessed"
    session["completed_at"] = datetime.now(timezone.utc).isoformat()
    if observation and not session["assistance"]:
        session["observation_id"] = str(observation.id)
        state["progress"][session["objective_id"]] = {"assessed": True, "score": observation.score,
            "satisfied": observation.score >= 0.7, "policy": "independent-quiz-threshold:v1", "threshold": 0.7,
            "observation_id": str(observation.id), "objective_hash": session["objective_hash"],
            "due_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}
    return await save(db, row, state, body)


async def read(db, owner, workspace, key):
    row = await owned(db, owner, workspace, key)
    state = data(row)
    from app.services.learner.profile_service import LearnerProfileService
    from app.services.learner.decision_engine import LearningDecisionEngine
    profile = await LearnerProfileService(db).load(user_id=owner, workspace_id=workspace)
    decision = LearningDecisionEngine().rank(profile, goal=row.title)
    active = next((item for item in reversed(state["sessions"]) if item["status"] in {"active", "paused", "waiting_question"}), None)
    due = next((key for key, value in state["progress"].items() if value["due_at"] <= datetime.now(timezone.utc).isoformat()), None)
    candidate = next((item["id"] for item in objectives(state["path"]) if not state["progress"].get(item["id"], {}).get("satisfied")
        and all(state["progress"].get(dep, {}).get("satisfied") for dep in item["prerequisites"])), None)
    practice = None
    if active and active["resource_kind"] == "quiz":
        await validate_path(db, row, state["path"])
        quiz = await resource(db, row, active)
        practice = {"title": quiz.title, "questions": [{"question": item.get("question", ""), "options": item.get("options", []),
            **({"explanation": item.get("explanation", "")} if active["assistance"] else {})}
            for item in quiz.questions_json]}
    return {**state, "goal_id": str(row.id), "practice": practice, "next": {"kind": "pending_question" if active and active["pending_question"] else
        "resume" if active else "review" if due else "practice" if candidate else "outline" if not state["path"] else "assessment_recorded",
        "objective_id": active["objective_id"] if active else due or candidate,
        "policy": decision.model_dump(mode="json"), "automatic_advance": False}}
