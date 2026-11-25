"""Study practice API: quizzes and flashcards."""
from __future__ import annotations

import base64
import asyncio
from datetime import datetime, timezone
import re
from urllib.parse import quote
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, resolve_workspace_id
from app.schemas.document_files import DocumentExportRequest
from app.db.models import Job, JobType, StudyArtifact, StudyFlashcardDeck, StudyQuizSet, User, WorkspaceUser
from app.schemas.study import (
    CreateStudyArtifactRequest,
    CreateStudyTransformationRunRequest,
    CreateFlashcardDeckRequest,
    CreateQuizRequest,
    FlashcardItem,
    FlashcardStatusRequest,
    GenerateStudyArtifactRequest,
    GenerateStudyArtifactVisualRequest,
    QuizAttemptRequest,
    SaveStudyOutputToNotebookRequest,
    SaveStudyOutputToNotebookResponse,
    StudyAIEditRequest,
    StudyAIEditResponse,
    StudyArtifactListResponse,
    StudyArtifactExportStatusResponse,
    StudyArtifactSummary,
    StudyArtifactSummaryListResponse,
    StudyResultBulkDeleteRequest,
    StudyResultBulkDeleteResponse,
    StudyArtifactProgressRequest,
    StudyArtifactResponse,
    StudyArtifactVisualResponse,
    StudyFlashcardDeckResponse,
    StudyFlashcardListResponse,
    StudyQuizListResponse,
    StudyQuizSetResponse,
    StudyTransformationRunListResponse,
    StudyTransformationRunResponse,
)
from app.services.infrastructure.ai_providers.base_provider import (
    ProviderException,
    QuotaExceededException,
    RateLimitException,
)
from app.services.study.study_practice_service import StudyPracticeService
from app.services.agentic.contracts import LearnerProfile
from app.services.learner.profile_service import LearnerProfileService
from app.services.study.study_artifact_export_service import LESSON_VIDEO_EXPORT_VERSION, StudyArtifactExportService
from app.services.study.study_ai_scope import study_user_ai_scope
from app.services.study.study_asset_policy import SERVER_ASSET_FIELDS, owns_artifact_asset
from app.services.study.study_transformation_service import (
    StudyRunCapacityError,
    StudyTransformationService,
    transformation_run_payload,
)

router = APIRouter(prefix="/study", tags=["Study Practice"])


def _artifact_export_extension(artifact: StudyArtifact) -> str:
    if (artifact.meta_json or {}).get('file_version') == 'document-file:v1':
        return artifact.meta_json['format']
    if artifact.artifact_type == "audio_script":
        return "mp3"
    if artifact.artifact_type == "five_min_lesson":
        return "mp4"
    return "md"


def _artifact_export_status(artifact: StudyArtifact) -> StudyArtifactExportStatusResponse:
    extension = _artifact_export_extension(artifact)
    if (artifact.meta_json or {}).get('file_version') == 'document-file:v1':
        return StudyArtifactExportStatusResponse(artifact_id=artifact.id, extension=extension,
            status='completed', progress=100, stage='completed', download_ready=True)
    meta = dict(artifact.meta_json or {})
    asset = dict(meta.get("export_assets") or {}).get(extension)
    job = dict(meta.get("export_jobs") or {}).get(extension) or {}
    ready = isinstance(asset, dict) and owns_artifact_asset(artifact, asset.get("key"))
    invalid_asset = isinstance(asset, dict) and not ready
    stale_video = extension == "mp4" and ready and asset.get("policy_version") != LESSON_VIDEO_EXPORT_VERSION
    if stale_video:
        ready = False
    raw_status = str(job.get("status") or "queued")
    job_status = raw_status if raw_status in {"queued", "processing", "completed", "failed"} else "failed"
    return StudyArtifactExportStatusResponse(
        artifact_id=artifact.id,
        extension=extension,
        status="failed" if stale_video or invalid_asset else "completed" if ready else job_status,
        progress=0 if stale_video or invalid_asset else 100 if ready else int(job.get("progress") or 0),
        stage="regenerate_export" if invalid_asset else "regenerate_video" if stale_video else "completed" if ready else str(job.get("stage") or "queued"),
        error="Regenerate the artifact export." if invalid_asset else "Regenerate lesson images and export with the current media checks." if stale_video else None if ready else job.get("error"),
        download_ready=ready,
    )


def _raise_provider_http_error(exc: ProviderException) -> None:
    """Convert provider failures into stable API errors instead of leaking a 500."""
    if isinstance(exc, QuotaExceededException):
        reset_match = re.search(r"reset after\s+([^\"}\n]+)", str(exc), flags=re.IGNORECASE)
        reset_hint = f" Hạn mức dự kiến đặt lại sau {reset_match.group(1).strip()}." if reset_match else ""
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Mô hình đã chọn đã hết quota."
                f"{reset_hint} Hãy chọn model khác hoặc dùng Tự động."
            ),
        ) from exc
    if isinstance(exc, RateLimitException):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Mô hình đang bị giới hạn tốc độ. Vui lòng thử lại sau hoặc chọn model khác.",
        ) from exc
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="Dịch vụ AI không thể xử lý yêu cầu. Hãy kiểm tra cấu hình model hoặc chọn model khác.",
    ) from exc


async def _ensure_workspace_access(db: AsyncSession, user_id: UUID, workspace_id: UUID) -> None:
    result = await db.execute(
        select(WorkspaceUser).where(
            WorkspaceUser.workspace_id == workspace_id,
            WorkspaceUser.user_id == user_id,
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Workspace access denied")


_user_ai_scope = study_user_ai_scope


def _quiz_response(quiz: StudyQuizSet) -> StudyQuizSetResponse:
    return StudyQuizSetResponse(
        id=quiz.id,
        workspace_id=quiz.workspace_id,
        created_by=quiz.created_by,
        title=quiz.title,
        source_mode=quiz.source_mode,
        document_ids=quiz.document_ids or [],
        questions=quiz.questions_json or [],
        source_chunks=quiz.source_chunks_json or [],
        best_score=quiz.best_score,
        last_score=quiz.last_score,
        last_total=quiz.last_total,
        meta=quiz.meta_json or {},
        created_at=quiz.created_at,
        updated_at=quiz.updated_at,
    )


def _response_flashcards(cards: object) -> list[FlashcardItem]:
    """Validate persisted cards without letting one legacy row break the deck API."""
    if not isinstance(cards, list):
        return []

    validated: list[FlashcardItem] = []
    for index, raw_card in enumerate(cards):
        if not isinstance(raw_card, dict):
            continue

        candidate = dict(raw_card)
        candidate["id"] = str(candidate.get("id") or f"legacy-card-{index + 1}")
        candidate["front"] = str(
            candidate.get("front") or candidate.get("question") or candidate.get("term") or ""
        ).strip()
        candidate["back"] = str(
            candidate.get("back") or candidate.get("answer") or candidate.get("definition") or ""
        ).strip()
        candidate["source"] = str(
            candidate.get("source") or candidate.get("source_hint") or candidate.get("sourceHint") or ""
        ).strip()
        if not candidate["front"] or not candidate["back"]:
            continue
        if candidate.get("status") not in {"known", "review"}:
            candidate["status"] = None

        try:
            validated.append(FlashcardItem.model_validate(candidate))
        except (TypeError, ValueError):
            # Historical/manual rows can be incomplete. Keep the deck usable and
            # omit only cards that cannot satisfy the public response contract.
            continue
    return validated


def _deck_response(deck: StudyFlashcardDeck) -> StudyFlashcardDeckResponse:
    return StudyFlashcardDeckResponse(
        id=deck.id,
        workspace_id=deck.workspace_id,
        created_by=deck.created_by,
        title=deck.title,
        source_mode=deck.source_mode,
        document_ids=deck.document_ids or [],
        cards=_response_flashcards(deck.cards_json),
        source_chunks=deck.source_chunks_json or [],
        meta=deck.meta_json or {},
        created_at=deck.created_at,
        updated_at=deck.updated_at,
    )


def _artifact_response(artifact: StudyArtifact) -> StudyArtifactResponse:
    meta = dict(artifact.meta_json or {})
    render_payload = meta.get("render_payload") or {}
    reparsed_types = {
        "mock_exam",
        "faq",
        "case_study",
        "mind_map",
        "canvas_board",
        "compare_sources",
        "annotated_reading",
        "study_plan",
        "audio_script",
        "exam_outline",
        "five_min_lesson",
    }
    if artifact.artifact_type == "mock_exam" or (
        artifact.artifact_type in reparsed_types and int(render_payload.get("version") or 0) < 8
    ):
        meta["render_payload"] = StudyPracticeService._build_render_payload(
            artifact.artifact_type,
            artifact.title,
            artifact.content_markdown,
        )
    return StudyArtifactResponse(
        id=artifact.id,
        workspace_id=artifact.workspace_id,
        created_by=artifact.created_by,
        artifact_type=artifact.artifact_type,
        title=artifact.title,
        content_markdown=artifact.content_markdown,
        source_mode=artifact.source_mode,
        document_ids=artifact.document_ids or [],
        source_chunks=artifact.source_chunks_json or [],
        meta=meta,
        created_at=artifact.created_at,
        updated_at=artifact.updated_at,
    )


@router.post(
    "/runs",
    response_model=StudyTransformationRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_transformation_run(
    payload: CreateStudyTransformationRunRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create an idempotent, durable transformation and enqueue it for processing."""
    workspace_id = await resolve_workspace_id(payload.workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, workspace_id)
    service = StudyTransformationService(db)
    config = {
        "artifact_type": payload.artifact_type,
        "title": payload.title,
        "instruction": payload.instruction,
        "source_text": payload.source_text,
        "document_ids": [str(value) for value in payload.document_ids or []],
        "model": payload.model,
        "count": payload.count,
        "output_language": payload.output_language,
        "multiple_choice_count": payload.multiple_choice_count,
        "essay_count": payload.essay_count,
        "summary_level": payload.summary_level,
    }
    try:
        run, created = await service.create_run(
            workspace_id=workspace_id,
            user_id=current_user.id,
            config=config,
            idempotency_key=payload.idempotency_key,
        )
        if created:
            run = await service.enqueue(run)
    except StudyRunCapacityError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except Exception as exc:
        if "run" in locals():
            await service.mark_failed(run.id, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Transformation queue is unavailable. Please try again.",
        ) from exc
    return StudyTransformationRunResponse(**transformation_run_payload(run))


@router.get("/runs", response_model=StudyTransformationRunListResponse)
async def list_transformation_runs(
    workspace_id: str = Query("default"),
    active_only: bool = Query(False),
    limit: int = Query(30, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    runs = await StudyTransformationService(db).list_runs(
        actual_workspace_id,
        current_user.id,
        active_only=active_only,
        limit=limit,
    )
    items = [StudyTransformationRunResponse(**transformation_run_payload(run)) for run in runs]
    return StudyTransformationRunListResponse(items=items, total=len(items))


@router.get("/runs/{run_id}", response_model=StudyTransformationRunResponse)
async def get_transformation_run(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    run = await StudyTransformationService(db).get_run(run_id, current_user.id)
    if not run:
        raise HTTPException(status_code=404, detail="Transformation run not found")
    await _ensure_workspace_access(db, current_user.id, run.workspace_id)
    return StudyTransformationRunResponse(**transformation_run_payload(run))


@router.post("/runs/{run_id}/cancel", response_model=StudyTransformationRunResponse)
async def cancel_transformation_run(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StudyTransformationService(db)
    run = await service.get_run(run_id, current_user.id)
    if not run:
        raise HTTPException(status_code=404, detail="Transformation run not found")
    await _ensure_workspace_access(db, current_user.id, run.workspace_id)
    run = await service.cancel(run)
    return StudyTransformationRunResponse(**transformation_run_payload(run))


@router.post("/runs/{run_id}/retry", response_model=StudyTransformationRunResponse)
async def retry_transformation_run(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StudyTransformationService(db)
    run = await service.get_run(run_id, current_user.id)
    if not run:
        raise HTTPException(status_code=404, detail="Transformation run not found")
    await _ensure_workspace_access(db, current_user.id, run.workspace_id)
    try:
        run = await service.retry(run)
    except StudyRunCapacityError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        await service.mark_failed(run.id, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Transformation queue is unavailable. Please try again.",
        ) from exc
    return StudyTransformationRunResponse(**transformation_run_payload(run))


@router.delete("/runs/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transformation_run(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StudyTransformationService(db)
    run = await service.get_run(run_id, current_user.id)
    if not run:
        raise HTTPException(status_code=404, detail="Transformation run not found")
    await _ensure_workspace_access(db, current_user.id, run.workspace_id)
    try:
        await service.delete_run(run)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/quizzes", response_model=StudyQuizListResponse)
async def list_quizzes(
    workspace_id: str = Query("default"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    service = StudyPracticeService(db)
    quizzes = await service.list_quizzes(actual_workspace_id, current_user.id)
    return StudyQuizListResponse(items=[_quiz_response(item) for item in quizzes], total=len(quizzes))


@router.post("/quizzes", response_model=StudyQuizSetResponse)
async def create_quiz(
    payload: CreateQuizRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(payload.workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    service = StudyPracticeService(db)
    try:
        async with _user_ai_scope(db, current_user):
            quiz = await service.create_quiz(
                workspace_id=actual_workspace_id,
                user_id=current_user.id,
                title=payload.title,
                source_text=payload.source_text,
                topic=payload.topic,
                instruction=payload.instruction,
                count=payload.count,
                document_ids=payload.document_ids,
                model=payload.model,
                output_language=payload.output_language,
            )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except ProviderException as exc:
        _raise_provider_http_error(exc)
    return _quiz_response(quiz)


@router.post("/ai-edit", response_model=StudyAIEditResponse)
async def ai_edit_study_text(
    payload: StudyAIEditRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(payload.workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    try:
        async with _user_ai_scope(db, current_user):
            edited_text, provider, model_used = await StudyPracticeService(db).ai_edit_text(
                instruction=payload.instruction,
                selected_text=payload.selected_text,
                full_text=payload.full_text,
                mode=payload.mode,
                model=payload.model,
                user_id=str(current_user.id),
            )
    except ProviderException as exc:
        _raise_provider_http_error(exc)
    if not edited_text:
        raise HTTPException(status_code=502, detail="AI did not return edited content")
    return StudyAIEditResponse(
        edited_text=edited_text,
        provider=provider,
        model_used=model_used,
        mode=payload.mode,
    )


@router.get("/learner-profile", response_model=LearnerProfile)
async def get_learner_profile(
    workspace_id: str = Query("default"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the same personal evidence profile used by the learning agent."""
    actual_workspace_id = await resolve_workspace_id(workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    return await LearnerProfileService(db).load(
        user_id=current_user.id, workspace_id=actual_workspace_id,
    )


@router.get("/artifacts", response_model=StudyArtifactListResponse)
async def list_artifacts(
    workspace_id: str = Query("default"),
    artifact_type: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    stmt = (
        select(StudyArtifact)
        .where(StudyArtifact.workspace_id == actual_workspace_id)
        .where(StudyArtifact.created_by == current_user.id)
        .where(StudyArtifact.artifact_type.not_in(["agent_file", "generated_document"]))
        .order_by(StudyArtifact.created_at.desc())
    )
    if artifact_type:
        stmt = stmt.where(StudyArtifact.artifact_type == artifact_type)
    result = await db.execute(stmt)
    artifacts = result.scalars().all()
    return StudyArtifactListResponse(items=[_artifact_response(item) for item in artifacts], total=len(artifacts))


@router.get("/artifact-summaries", response_model=StudyArtifactSummaryListResponse)
async def list_artifact_summaries(
    workspace_id: str = Query("default"),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return lightweight artifact metadata for overview and activity screens."""
    actual_workspace_id = await resolve_workspace_id(workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    filters = (
        StudyArtifact.workspace_id == actual_workspace_id,
        StudyArtifact.created_by == current_user.id,
        StudyArtifact.artifact_type.not_in(["agent_file", "generated_document"]),
    )
    total = await db.scalar(select(func.count()).select_from(StudyArtifact).where(*filters))
    result = await db.execute(
        select(
            StudyArtifact.id,
            StudyArtifact.workspace_id,
            StudyArtifact.artifact_type,
            StudyArtifact.title,
            StudyArtifact.created_at,
            StudyArtifact.updated_at,
            StudyArtifact.meta_json["learning_progress"].label("learning_progress"),
            StudyArtifact.meta_json["progress_updated_at"].label("progress_updated_at"),
            StudyArtifact.meta_json["study_status"].label("study_status"),
        )
        .where(*filters)
        .order_by(func.coalesce(StudyArtifact.updated_at, StudyArtifact.created_at).desc(), StudyArtifact.id)
        .offset(offset)
        .limit(limit)
    )
    return StudyArtifactSummaryListResponse(
        items=[StudyArtifactSummary(**{
            **row._mapping,
            "learning_progress": row.learning_progress if isinstance(row.learning_progress, dict) else {},
            "study_status": row.study_status if isinstance(row.study_status, dict) else {},
            "progress_updated_at": row.progress_updated_at if isinstance(row.progress_updated_at, str) else None,
        }) for row in result.all()],
        total=int(total or 0),
    )


@router.post("/artifacts/generate", response_model=StudyArtifactResponse)
async def generate_artifact(
    payload: GenerateStudyArtifactRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(payload.workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    if payload.artifact_type == "five_min_lesson":
        raise HTTPException(
            status_code=409,
            detail="Video lessons require the durable /study/runs workflow to generate all images.",
        )
    try:
        async with _user_ai_scope(db, current_user):
            artifact = await StudyPracticeService(db).generate_artifact(
                workspace_id=actual_workspace_id,
                user_id=current_user.id,
                artifact_type=payload.artifact_type,
                title=payload.title,
                instruction=payload.instruction,
                source_text=payload.source_text,
                document_ids=payload.document_ids,
                model=payload.model,
                output_language=payload.output_language,
            )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except ProviderException as exc:
        _raise_provider_http_error(exc)
    return _artifact_response(artifact)


@router.post("/artifacts", response_model=StudyArtifactResponse)
async def create_artifact(
    payload: CreateStudyArtifactRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(payload.workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    if SERVER_ASSET_FIELDS.intersection(payload.meta or {}):
        raise HTTPException(status_code=422, detail="Asset references and render jobs are server-managed")
    artifact = StudyArtifact(
        workspace_id=actual_workspace_id,
        created_by=current_user.id,
        artifact_type=payload.artifact_type,
        title=payload.title,
        content_markdown=payload.content_markdown,
        source_mode=payload.source_mode,
        document_ids=payload.document_ids or [],
        source_chunks_json=[chunk.model_dump(mode="json") for chunk in payload.source_chunks],
        meta_json=payload.meta or {},
    )
    db.add(artifact)
    await db.commit()
    await db.refresh(artifact)
    return _artifact_response(artifact)


@router.get("/artifacts/{artifact_id}", response_model=StudyArtifactResponse)
async def get_artifact(
    artifact_id: UUID,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return one persisted artifact for Chat and Transformations viewers."""
    result = await db.execute(
        select(StudyArtifact).where(
            StudyArtifact.id == artifact_id,
            StudyArtifact.created_by == current_user.id,
        )
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)
    if artifact.artifact_type in {'agent_file', 'generated_document'}:
        from app.services.study.document_file_repository import validate_file_source, validate_actor_file_source
        if (artifact.meta_json or {}).get('file_version'):
            await validate_file_source(db, artifact, session_id=getattr(request.state, 'auth_session_id', None))
        else:
            await validate_actor_file_source(db, artifact)
        response.headers['Cache-Control'] = 'no-store'
    return _artifact_response(artifact)


@router.post("/results/bulk-delete", response_model=StudyResultBulkDeleteResponse)
async def bulk_delete_study_results(
    payload: StudyResultBulkDeleteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete heterogeneous persisted study results in one authorized transaction."""
    workspace_id = await resolve_workspace_id(payload.workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, workspace_id)
    unique_items = list(dict.fromkeys((item.kind, item.id) for item in payload.items))
    ids_by_kind = {
        kind: [item_id for item_kind, item_id in unique_items if item_kind == kind]
        for kind in ("run", "artifact", "quiz", "flashcards")
    }

    async def load_owned(model, ids: list[UUID]):
        if not ids:
            return []
        result = await db.execute(
            select(model).where(
                model.id.in_(ids),
                model.workspace_id == workspace_id,
                model.created_by == current_user.id,
            )
        )
        rows = list(result.scalars().all())
        if len(rows) != len(ids):
            raise HTTPException(status_code=404, detail="One or more study results were not found")
        return rows

    runs = await load_owned(Job, ids_by_kind["run"])
    artifacts = await load_owned(StudyArtifact, ids_by_kind["artifact"])
    quizzes = await load_owned(StudyQuizSet, ids_by_kind["quiz"])
    decks = await load_owned(StudyFlashcardDeck, ids_by_kind["flashcards"])
    if any(run.type != JobType.TRANSFORMATION for run in runs):
        raise HTTPException(status_code=404, detail="One or more study results were not found")
    non_terminal_runs = [run for run in runs if run.status not in StudyTransformationService.TERMINAL_STATUSES]
    if non_terminal_runs:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cancel active transformations before deleting them",
        )

    try:
        for artifact in artifacts:
            await _delete_artifact_with_visuals(db, artifact, commit=False)
        for row in [*runs, *quizzes, *decks]:
            await db.delete(row)
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return StudyResultBulkDeleteResponse(
        deleted_ids=[f"{kind}:{item_id}" for kind, item_id in unique_items],
        deleted_count=len(unique_items),
    )


@router.delete("/artifacts/{artifact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_artifact(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(StudyArtifact).where(
            StudyArtifact.id == artifact_id,
            StudyArtifact.created_by == current_user.id,
        )
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)
    await _delete_artifact_with_visuals(db, artifact)


async def _delete_artifact_with_visuals(
    db: AsyncSession,
    artifact: StudyArtifact,
    *,
    commit: bool = True,
) -> None:
    visual_assets = dict((artifact.meta_json or {}).get("visual_assets") or {})
    visual_shots = dict((artifact.meta_json or {}).get("visual_shots") or {})
    export_assets = dict((artifact.meta_json or {}).get("export_assets") or {})
    if visual_assets or visual_shots or export_assets:
        from app.storage.object_store import ObjectStore

        store = ObjectStore()
        shot_assets = [asset for scene in visual_shots.values() for asset in (scene or [])]
        for asset in [*visual_assets.values(), *shot_assets, *export_assets.values()]:
            key = asset.get("key") if isinstance(asset, dict) else None
            if owns_artifact_asset(artifact, key):
                try:
                    store.delete(key)
                except Exception:
                    pass
    await db.delete(artifact)
    if commit:
        await db.commit()


@router.get('/files')
async def generated_files(request: Request, response: Response, workspace_id: UUID,
                          format: str | None = Query(None, pattern='^(md|txt|csv|json|docx|xlsx|pdf|pptx)$'),
                          page_key: str | None = Query(None, max_length=100),
                          conversation_id: UUID | None = None,
                          agent_id: UUID | None = None,
                          limit: int = Query(30, ge=1, le=50), offset: int = Query(0, ge=0, le=100000),
                          db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.services.study.document_file_repository import list_generated_files
    await _ensure_workspace_access(db, current_user.id, workspace_id)
    response.headers['Cache-Control'] = 'no-store'
    return await list_generated_files(db, owner=current_user.id, workspace=workspace_id,
        session_id=getattr(request.state, 'auth_session_id', None), limit=limit, offset=offset, format=format, page_key=page_key,
        conversation_id=conversation_id, agent_id=agent_id)


@router.post('/files', status_code=201)
async def create_document_file(body: DocumentExportRequest,
                               request: Request, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.services.study.document_file_repository import export_source, stage_document
    try:
        content, binding = await export_source(db, current_user.id, body, session_id=getattr(request.state, 'auth_session_id', None))
        value = await stage_document(db, owner=current_user.id, workspace=body.workspace_id, content=content,
            filename=f'tai-lieu.{body.format}', binding=binding)
        if await request.is_disconnected():
            raise HTTPException(409, 'FILE_REQUEST_CANCELLED')
        await db.commit()
        return value
    except TimeoutError as exc:
        raise HTTPException(504, 'FILE_RENDER_TIMEOUT') from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/artifacts/{artifact_id}/download")
async def download_artifact(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    """Download an artifact in its native learning format (MP3, MP4, or Markdown)."""
    result = await db.execute(
        select(StudyArtifact).where(
            StudyArtifact.id == artifact_id,
            StudyArtifact.created_by == current_user.id,
        )
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)

    if artifact.artifact_type == 'agent_file' and (artifact.meta_json or {}).get('file_version') != 'document-file:v1':
        from app.services.study.document_file_repository import validate_actor_file_source
        await validate_actor_file_source(db, artifact)

    if (artifact.meta_json or {}).get('file_version') == 'document-file:v1':
        from app.services.study.document_file_repository import validate_file_source
        from app.services.study.document_files import filename_for, render_document
        await validate_file_source(db, artifact, session_id=getattr(getattr(request, 'state', None), 'auth_session_id', None))
        meta = artifact.meta_json
        try:
            filename = filename_for(meta['filename'], meta['format'])
            export = await asyncio.wait_for(asyncio.to_thread(render_document, artifact.content_markdown,
                meta['format'], artifact.title), 10)
        except TimeoutError as exc:
            raise HTTPException(504, 'FILE_RENDER_TIMEOUT') from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return Response(export.data, media_type=export.media_type, headers={
            'Content-Disposition': f"attachment; filename=\"document.{export.extension}\"; filename*=UTF-8''{quote(filename)}",
            'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
        })

    service = StudyArtifactExportService()
    expected_extension = _artifact_export_extension(artifact)
    meta = dict(artifact.meta_json or {})
    export_assets = dict(meta.get("export_assets") or {})
    cached_asset = export_assets.get(expected_extension)
    if not isinstance(cached_asset, dict) or not owns_artifact_asset(artifact, cached_asset.get("key")):
        cached_asset = None
    if expected_extension == "mp4" and isinstance(cached_asset, dict) and cached_asset.get("policy_version") != LESSON_VIDEO_EXPORT_VERSION:
        cached_asset = None
    if isinstance(cached_asset, dict) and cached_asset.get("key"):
        try:
            data = await asyncio.to_thread(service.store.download, cached_asset["key"])
            media_type = str(cached_asset.get("content_type") or "application/octet-stream")
        except Exception:
            cached_asset = None

    if not cached_asset and expected_extension in {"mp3", "mp4"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Artifact export is not ready. Start the background export and try again.",
        )

    if not cached_asset:
        try:
            export = await service.render(artifact)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Không thể xuất học liệu: {exc}") from exc
        data = export.data
        media_type = export.media_type
        key = service.cache_key(artifact, export.extension)
        await asyncio.to_thread(service.store.upload, key, data, media_type)
        export_assets[export.extension] = {
            "key": key,
            "content_type": media_type,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        meta["export_assets"] = export_assets
        artifact.meta_json = meta
        await db.commit()
        expected_extension = export.extension

    safe_title = re.sub(r"[^A-Za-z0-9_-]+", "-", artifact.title or "study-artifact").strip("-")
    fallback_name = f"{safe_title or 'study-artifact'}.{expected_extension}"
    unicode_name = f"{artifact.title or 'Học liệu'}.{expected_extension}"
    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{fallback_name}"; filename*=UTF-8\'\'{quote(unicode_name)}'
            ),
            "Cache-Control": "private, max-age=3600",
        },
    )


@router.post(
    "/artifacts/{artifact_id}/export",
    response_model=StudyArtifactExportStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def prepare_artifact_export(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Idempotently queue a durable MP3/MP4 render for an artifact."""
    result = await db.execute(
        select(StudyArtifact).where(
            StudyArtifact.id == artifact_id,
            StudyArtifact.created_by == current_user.id,
        ).with_for_update().execution_options(populate_existing=True)
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)

    extension = _artifact_export_extension(artifact)
    if (artifact.meta_json or {}).get('file_version') == 'document-file:v1':
        return _artifact_export_status(artifact)
    if extension == "md":
        return StudyArtifactExportStatusResponse(
            artifact_id=artifact.id,
            extension="md",
            status="completed",
            progress=100,
            stage="completed",
            download_ready=True,
        )

    from app.queue.tasks.study import (
        EXPORT_QUEUE_LEASE_SECONDS,
        EXPORT_RENDER_LEASE_SECONDS,
        _export_lock_key,
        render_study_artifact_export,
    )

    now = datetime.now(timezone.utc)
    meta = dict(artifact.meta_json or {})
    jobs = dict(meta.get("export_jobs") or {})
    previous = dict(jobs.get(extension) or {})
    assets = dict(meta.get("export_assets") or {})
    cached_asset = assets.get(extension)
    if not isinstance(cached_asset, dict) or not owns_artifact_asset(artifact, cached_asset.get("key")):
        assets.pop(extension, None)
        meta["export_assets"] = assets
        cached_asset = None
    if extension == "mp4" and isinstance(cached_asset, dict) and cached_asset.get("policy_version") != LESSON_VIDEO_EXPORT_VERSION:
        assets.pop(extension, None)
        meta["export_assets"] = assets
        cached_asset = None
    if isinstance(cached_asset, dict) and cached_asset.get("key"):
        service = StudyArtifactExportService()
        if await asyncio.to_thread(service.store.exists, cached_asset["key"]):
            return _artifact_export_status(artifact)
        assets.pop(extension, None)
        meta["export_assets"] = assets

    if previous.get("status") in {"queued", "processing"}:
        lease_seconds = (
            EXPORT_QUEUE_LEASE_SECONDS if previous["status"] == "queued"
            else EXPORT_RENDER_LEASE_SECONDS
        )
        try:
            updated_at = datetime.fromisoformat(previous["updated_at"])
            age = (now - updated_at).total_seconds()
        except (KeyError, TypeError, ValueError):
            age = lease_seconds
        if 0 <= age < lease_seconds:
            artifact.meta_json = meta
            await db.commit()
            return _artifact_export_status(artifact)

    # The worker holds the same lock throughout rendering, even beyond its lease.
    acquired = await db.scalar(
        text("SELECT pg_try_advisory_xact_lock(:lock_key)"),
        {"lock_key": _export_lock_key(artifact.id)},
    )
    if not acquired:
        artifact.meta_json = meta
        await db.commit()
        return _artifact_export_status(artifact)

    task_id = str(uuid4())
    jobs[extension] = {
        "status": "queued",
        "progress": 0,
        "stage": "queued",
        "error": None,
        "attempt": int(previous.get("attempt") or 0) + 1,
        "updated_at": now.isoformat(),
        "task_id": task_id,
    }
    meta["export_jobs"] = jobs
    artifact.meta_json = meta
    await db.commit()

    try:
        render_study_artifact_export.apply_async(
            args=[str(artifact.id), str(current_user.id)],
            queue="study",
            task_id=task_id,
        )
    except Exception as exc:
        # Publish can race a worker or another recovery request. Never clobber it.
        await db.refresh(artifact, with_for_update=True)
        meta = dict(artifact.meta_json or {})
        jobs = dict(meta.get("export_jobs") or {})
        current_job = dict(jobs.get(extension) or {})
        if (
            current_job.get("task_id") == task_id
            and current_job.get("status") == "queued"
            and current_job.get("stage") == "queued"
        ):
            jobs[extension] = {
                **current_job,
                "status": "failed",
                "stage": "failed",
                "error": "Could not enqueue the media export.",
            }
            meta["export_jobs"] = jobs
            artifact.meta_json = meta
        await db.commit()
        raise HTTPException(status_code=503, detail="Could not enqueue the media export") from exc
    # No post-publish metadata write: a fast worker may already have completed.
    await db.refresh(artifact)
    return _artifact_export_status(artifact)


@router.get(
    "/artifacts/{artifact_id}/export/status",
    response_model=StudyArtifactExportStatusResponse,
)
async def get_artifact_export_status(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(StudyArtifact).where(
            StudyArtifact.id == artifact_id,
            StudyArtifact.created_by == current_user.id,
        )
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)
    return _artifact_export_status(artifact)


async def _generate_and_persist_artifact_visual(
    *,
    artifact: StudyArtifact,
    scene_index: int,
    model: str | None,
    db: AsyncSession,
) -> StudyArtifactVisualResponse:
    """Generate one lesson scene while preserving the artifact's visual manifest."""
    if artifact.artifact_type != "five_min_lesson":
        raise HTTPException(status_code=422, detail="Visual generation is only available for five-minute lessons")

    meta = dict(artifact.meta_json or {})
    render_payload = meta.get("render_payload") or {}
    if int(render_payload.get("version") or 0) < 8:
        render_payload = StudyPracticeService._build_render_payload(
            artifact.artifact_type,
            artifact.title,
            artifact.content_markdown,
        )
        meta["render_payload"] = render_payload
    lesson = render_payload.get("lesson_video") or {}
    scenes = lesson.get("scenes") or lesson.get("slides") or []
    if scene_index < 0 or scene_index >= len(scenes):
        raise HTTPException(status_code=422, detail="Invalid lesson scene")

    scene = scenes[scene_index]
    from app.services.study.study_visual_service import StudyVisualService
    image_prompt = StudyVisualService.scene_image_prompt(artifact.title, scene)

    from app.services.generation.image_generation_service import get_image_generation_service
    from app.storage.object_store import ObjectStore

    generated = await get_image_generation_service().generate(
        prompt=image_prompt,
        num_images=1,
        aspect_ratio="16:9",
        negative_prompt="text, typography, caption, watermark, logo, distorted face, extra fingers, low quality",
        model=model,
    )
    if not generated.success or not generated.images:
        provider_error = (generated.error or "").lower()
        if any(marker in provider_error for marker in ("429", "quota", "resource_exhausted", "rate limit")):
            raise HTTPException(
                status_code=429,
                detail="Dịch vụ tạo ảnh tạm hết hạn mức. Hãy thử lại sau khi hạn mức được làm mới.",
            )
        raise HTTPException(status_code=502, detail=generated.error or "Image model did not return an illustration")

    encoded = generated.images[0]
    if encoded.startswith("data:"):
        encoded = encoded.split(",", 1)[-1]
    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Image model returned invalid image data") from exc
    if image_bytes.startswith(b"\xff\xd8\xff"):
        extension, content_type = "jpg", "image/jpeg"
    elif image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP":
        extension, content_type = "webp", "image/webp"
    elif image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        extension, content_type = "png", "image/png"
    else:
        raise HTTPException(status_code=502, detail="Image model returned an unsupported image format")

    key = f"study-artifacts/{artifact.created_by}/{artifact.id}/scene-{scene_index}.{extension}"
    ObjectStore().upload(key, image_bytes, content_type)
    visual_assets = dict(meta.get("visual_assets") or {})
    previous_asset = visual_assets.get(str(scene_index))
    if isinstance(previous_asset, dict) and owns_artifact_asset(artifact, previous_asset.get("key")) and previous_asset.get("key") != key:
        try:
            ObjectStore().delete(previous_asset["key"])
        except Exception:
            pass
    visual_assets[str(scene_index)] = {
        "key": key,
        "content_type": content_type,
        "provider": generated.provider,
        "model": generated.model,
        "scene_hash": StudyVisualService.scene_hash(artifact.title, scene, "ai"),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    meta["visual_assets"] = visual_assets
    meta["visual_count"] = len(visual_assets)
    meta["visual_status"] = "ready" if len(visual_assets) == len(scenes) else "partial"
    previous_export = dict(meta.get("export_assets") or {}).pop("mp4", None)
    meta["export_assets"] = {key: value for key, value in (meta.get("export_assets") or {}).items() if key != "mp4"}
    meta["export_jobs"] = {key: value for key, value in (meta.get("export_jobs") or {}).items() if key != "mp4"}
    meta["visual_errors"] = [
        item for item in meta.get("visual_errors") or []
        if item.get("scene_index") != scene_index
    ]
    artifact.meta_json = meta
    await db.commit()
    if isinstance(previous_export, dict) and owns_artifact_asset(artifact, previous_export.get("key")):
        try:
            ObjectStore().delete(previous_export["key"])
        except Exception:
            pass
    return StudyArtifactVisualResponse(
        scene_index=scene_index,
        provider=generated.provider,
        model=generated.model,
        image_path=f"/api/v1/study/artifacts/{artifact.id}/visuals/{scene_index}",
    )


@router.post(
    "/artifacts/{artifact_id}/visuals/{scene_index}",
    response_model=StudyArtifactVisualResponse,
)
async def generate_artifact_visual(
    artifact_id: UUID,
    scene_index: int,
    payload: GenerateStudyArtifactVisualRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate and persist one 16:9 anime illustration for a lesson scene."""
    result = await db.execute(
        select(StudyArtifact).where(
            StudyArtifact.id == artifact_id,
            StudyArtifact.created_by == current_user.id,
        )
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)
    if ((artifact.meta_json or {}).get("render_payload") or {}).get("lesson_video", {}).get("shot_counts"):
        raise HTTPException(status_code=409, detail="Use the lesson shot endpoint for this video")
    async with _user_ai_scope(db, current_user):
        return await _generate_and_persist_artifact_visual(
            artifact=artifact,
            scene_index=scene_index,
            model=payload.model,
            db=db,
        )


@router.get("/artifacts/{artifact_id}/visuals/{scene_index}")
async def get_artifact_visual(
    artifact_id: UUID,
    scene_index: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(StudyArtifact).where(
            StudyArtifact.id == artifact_id,
            StudyArtifact.created_by == current_user.id,
        )
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)
    asset = dict((artifact.meta_json or {}).get("visual_assets") or {}).get(str(scene_index))
    if not isinstance(asset, dict) or not owns_artifact_asset(artifact, asset.get("key")):
        raise HTTPException(status_code=404, detail="Lesson scene illustration not found")

    from app.storage.object_store import ObjectStore

    try:
        image_bytes = ObjectStore().download(asset["key"])
    except Exception as exc:
        raise HTTPException(status_code=404, detail="Lesson scene illustration is unavailable") from exc
    return Response(
        content=image_bytes,
        media_type=asset.get("content_type") or "image/png",
        headers={"Cache-Control": "private, no-store"},
    )


@router.post(
    "/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}",
    response_model=StudyArtifactVisualResponse,
)
async def generate_artifact_shot(
    artifact_id: UUID,
    scene_index: int,
    shot_index: int,
    payload: GenerateStudyArtifactVisualRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(StudyArtifact).where(
        StudyArtifact.id == artifact_id, StudyArtifact.created_by == current_user.id,
    ))
    artifact = result.scalar_one_or_none()
    if artifact is None:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)
    counts = (((artifact.meta_json or {}).get("render_payload") or {}).get("lesson_video") or {}).get("shot_counts") or []
    if not 0 <= scene_index < len(counts) or not 0 <= shot_index < int(counts[scene_index]):
        raise HTTPException(status_code=422, detail="Invalid lesson shot")
    from app.services.study.study_visual_service import StudyImageQuotaError, StudyVisualService

    async with _user_ai_scope(db, current_user):
        try:
            response = await StudyVisualService(db).generate_lesson_shot(
                artifact, scene_index, shot_index, int(counts[scene_index]), payload.model, force=True,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except StudyImageQuotaError as exc:
            raise HTTPException(status_code=429, detail="Image quota or billing is unavailable; retry this shot later") from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail="Image generation unavailable; retry this shot later") from exc
    return StudyArtifactVisualResponse(**response)


@router.get("/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}")
async def get_artifact_shot(
    artifact_id: UUID,
    scene_index: int,
    shot_index: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(StudyArtifact).where(
        StudyArtifact.id == artifact_id, StudyArtifact.created_by == current_user.id,
    ))
    artifact = result.scalar_one_or_none()
    if artifact is None:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)
    shots = dict((artifact.meta_json or {}).get("visual_shots") or {}).get(str(scene_index)) or []
    asset = shots[shot_index] if 0 <= shot_index < len(shots) else None
    if not isinstance(asset, dict) or not owns_artifact_asset(artifact, asset.get("key")):
        raise HTTPException(status_code=404, detail="Lesson shot not found")
    from app.storage.object_store import ObjectStore

    try:
        image_bytes = await asyncio.to_thread(ObjectStore().download, asset["key"])
    except Exception as exc:
        raise HTTPException(status_code=404, detail="Lesson shot is unavailable") from exc
    return Response(content=image_bytes, media_type=asset.get("content_type") or "image/png",
                    headers={"Cache-Control": "private, no-store"})


@router.patch("/artifacts/{artifact_id}/progress", response_model=StudyArtifactResponse)
async def update_artifact_progress(
    artifact_id: UUID,
    payload: StudyArtifactProgressRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(StudyArtifact).where(
            StudyArtifact.id == artifact_id,
            StudyArtifact.created_by == current_user.id,
        ).with_for_update().execution_options(populate_existing=True)
    )
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Study artifact not found")
    await _ensure_workspace_access(db, current_user.id, artifact.workspace_id)
    meta = dict(artifact.meta_json or {})
    now = datetime.now(timezone.utc).isoformat()
    if "progress" in payload.model_fields_set:
        meta["learning_progress"] = payload.progress
        meta["progress_updated_at"] = now
    if payload.study_status is not None:
        # Self-reported completion is not a graded LearningObservation.
        meta["study_status"] = {"status": payload.study_status, "updated_at": now}
    artifact.meta_json = meta
    await db.commit()
    await db.refresh(artifact)
    return _artifact_response(artifact)


@router.post("/outputs/notebook", response_model=SaveStudyOutputToNotebookResponse)
async def save_output_to_notebook(
    payload: SaveStudyOutputToNotebookRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(payload.workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    model_by_kind = {
        "artifact": StudyArtifact,
        "quiz": StudyQuizSet,
        "flashcards": StudyFlashcardDeck,
    }
    output_model = model_by_kind[payload.output_kind]
    # Lock the saved marker and note creation together, including stale identity maps.
    result = await db.execute(
        select(output_model).where(
            output_model.id == payload.output_id,
            output_model.workspace_id == actual_workspace_id,
            output_model.created_by == current_user.id,
        ).with_for_update().execution_options(populate_existing=True)
    )
    output = result.scalar_one_or_none()
    if not output:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study output not found")

    meta = dict(output.meta_json or {})
    if meta.get("notebook_saved"):
        return SaveStudyOutputToNotebookResponse(saved=True, already_saved=True)

    from app.services.memori.manager_service import MemoriManager
    from app.services.memori.models import MemoriConfig

    manager = MemoriManager(
        db,
        MemoriConfig(entity_id=str(current_user.id), workspace_id=actual_workspace_id),
    )
    created_fact_ids = await manager.add_facts(
        entity_id=str(current_user.id),
        facts=[f"# {payload.title}\n\n{payload.content}"],
        importance_score=6,
        memory_type="study",
        source_type="study_artifact",
        defer_enrichment=True,
    )
    meta["notebook_saved"] = True
    output.meta_json = meta
    await db.commit()
    if created_fact_ids:
        from app.queue.tasks.memori_tasks import queue_memori_fact_enrichment

        queue_memori_fact_enrichment(
            fact_ids=created_fact_ids,
            entity_id=str(current_user.id),
            workspace_id=str(actual_workspace_id),
        )
    return SaveStudyOutputToNotebookResponse(saved=True, already_saved=False)


@router.get("/quizzes/{quiz_id}", response_model=StudyQuizSetResponse)
async def get_quiz(
    quiz_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quiz = await StudyPracticeService(db).get_quiz(quiz_id, current_user.id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    await _ensure_workspace_access(db, current_user.id, quiz.workspace_id)
    return _quiz_response(quiz)


@router.patch("/quizzes/{quiz_id}/attempt", response_model=StudyQuizSetResponse)
async def record_quiz_attempt(
    quiz_id: UUID,
    payload: QuizAttemptRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StudyPracticeService(db)
    quiz = await service.get_quiz(quiz_id, current_user.id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    await _ensure_workspace_access(db, current_user.id, quiz.workspace_id)
    try:
        quiz = await service.record_quiz_attempt(
            quiz,
            payload.answers,
            payload.idempotency_key,
            payload.duration_seconds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _quiz_response(quiz)


@router.delete("/quizzes/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_quiz(
    quiz_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StudyPracticeService(db)
    quiz = await service.get_quiz(quiz_id, current_user.id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    await _ensure_workspace_access(db, current_user.id, quiz.workspace_id)
    await service.delete_quiz(quiz)


@router.get("/flashcards", response_model=StudyFlashcardListResponse)
async def list_flashcards(
    workspace_id: str = Query("default"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    service = StudyPracticeService(db)
    decks = await service.list_flashcards(actual_workspace_id, current_user.id)
    return StudyFlashcardListResponse(items=[_deck_response(item) for item in decks], total=len(decks))


@router.post("/flashcards", response_model=StudyFlashcardDeckResponse)
async def create_flashcards(
    payload: CreateFlashcardDeckRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actual_workspace_id = await resolve_workspace_id(payload.workspace_id, current_user, db)
    await _ensure_workspace_access(db, current_user.id, actual_workspace_id)
    service = StudyPracticeService(db)
    try:
        async with _user_ai_scope(db, current_user):
            deck = await service.create_flashcards(
                workspace_id=actual_workspace_id,
                user_id=current_user.id,
                title=payload.title,
                source_text=payload.source_text,
                topic=payload.topic,
                instruction=payload.instruction,
                count=payload.count,
                document_ids=payload.document_ids,
                model=payload.model,
                output_language=payload.output_language,
            )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except ProviderException as exc:
        _raise_provider_http_error(exc)
    return _deck_response(deck)


@router.get("/flashcards/{deck_id}", response_model=StudyFlashcardDeckResponse)
async def get_flashcards(
    deck_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deck = await StudyPracticeService(db).get_flashcards(deck_id, current_user.id)
    if not deck:
        raise HTTPException(status_code=404, detail="Flashcard deck not found")
    await _ensure_workspace_access(db, current_user.id, deck.workspace_id)
    return _deck_response(deck)


@router.patch("/flashcards/{deck_id}/cards/{card_id}", response_model=StudyFlashcardDeckResponse)
async def update_flashcard_status(
    deck_id: UUID,
    card_id: str,
    payload: FlashcardStatusRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StudyPracticeService(db)
    deck = await service.get_flashcards(deck_id, current_user.id)
    if not deck:
        raise HTTPException(status_code=404, detail="Flashcard deck not found")
    await _ensure_workspace_access(db, current_user.id, deck.workspace_id)
    try:
        deck = await service.update_flashcard_status(
            deck,
            card_id,
            payload.status,
            payload.idempotency_key,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _deck_response(deck)


@router.patch("/flashcards/{deck_id}/reset", response_model=StudyFlashcardDeckResponse)
async def reset_flashcards(
    deck_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StudyPracticeService(db)
    deck = await service.get_flashcards(deck_id, current_user.id)
    if not deck:
        raise HTTPException(status_code=404, detail="Flashcard deck not found")
    await _ensure_workspace_access(db, current_user.id, deck.workspace_id)
    deck = await service.reset_flashcards(deck)
    return _deck_response(deck)


@router.delete("/flashcards/{deck_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_flashcards(
    deck_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StudyPracticeService(db)
    deck = await service.get_flashcards(deck_id, current_user.id)
    if not deck:
        raise HTTPException(status_code=404, detail="Flashcard deck not found")
    await _ensure_workspace_access(db, current_user.id, deck.workspace_id)
    await service.delete_flashcards(deck)
