"""Authenticated API for agentic traces and human approval decisions."""

from datetime import datetime, timezone

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.db.models import (
    AgentDecision,
    AgentEvidence,
    AgentRun,
    Conversation,
    AgentStep,
    HumanApproval,
    StudyRecommendation,
    User,
    WorkspaceUser,
    WorkflowOutbox,
)
from app.schemas.agentic import (
    AgentDecisionResponse,
    AgentEventListResponse,
    AgentEventResponse,
    AgentRunResponse,
    AgentRunControlResponse,
    AgentStepResponse,
    HumanApprovalResponse,
    ResolveApprovalRequest,
    StudyRecommendationResponse,
)
from app.services.agentic.persistence import AgentRunRepository
from app.services.agentic.actor_wait import ActorApprovalRequest, ActorReplyRequest
from app.schemas.run_contract import PublicRunContract, stored_run_contract
from app.services.study.study_transformation_service import StudyTransformationService
from app.services.agentic.approval_policy import public_approval, verify_study_approval


router = APIRouter(prefix="/agent-runs", tags=["agent-runs"])


@router.get("", response_model=list[AgentRunControlResponse])
async def list_conversation_runs(
    conversation_id: UUID,
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = await db.scalar(select(Conversation).join(WorkspaceUser,
        WorkspaceUser.workspace_id == Conversation.workspace_id).where(
        Conversation.id == conversation_id, Conversation.created_by == current_user.id,
        Conversation.deleted_at.is_(None), WorkspaceUser.user_id == current_user.id))
    if conversation is None:
        raise HTTPException(404, "Conversation not found")
    from app.services.agentic.lifecycle import INDEPENDENT_VERSIONS
    runs = list(await db.scalars(select(AgentRun).where(
        AgentRun.conversation_id == conversation_id, AgentRun.user_id == current_user.id,
        AgentRun.workspace_id == conversation.workspace_id,
        AgentRun.workflow_version.in_(INDEPENDENT_VERSIONS),
    ).order_by(AgentRun.created_at.desc(), AgentRun.id).limit(limit)))
    controls = []
    for run in runs:
        control = AgentRunControlResponse.model_validate(run)
        context = (run.state_json or {}).get("execution_context")
        source = context.get("request_source") if isinstance(context, dict) else None
        if source in ("new_message", "edit_reprocess"):
            control.request_source = source
        controls.append(control)
    return controls


@router.post("/{run_id}/stop", response_model=AgentEventResponse)
async def stop_agent_run(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    run = await _authorized_run(db, run_id, current_user)
    if run.conversation_id is None or not await db.scalar(select(Conversation.id).where(
        Conversation.id == run.conversation_id, Conversation.created_by == current_user.id,
        Conversation.deleted_at.is_(None), Conversation.workspace_id == run.workspace_id,
    )):
        raise HTTPException(404, "Conversation not found")
    from app.services.agentic.lifecycle import stop_independent_run
    from app.services.agentic.persistence import StateConflict
    try:
        event = await stop_independent_run(db, run_id, user_id=current_user.id)
        return event.model_dump()
    except StateConflict as exc:
        await db.rollback()
        raise HTTPException(409, str(exc)) from exc
    except LookupError as exc:
        # Workspace/room erasure may remove the run after authorization.
        await db.rollback()
        raise HTTPException(404, "Agent run not found") from exc


_APPROVAL_ARTIFACT_TYPES = {
    "diagnostic_quiz": "quiz",
    "practice_quiz": "quiz",
    "review_flashcards": "flashcards",
    "create_study_plan": "study_plan",
    "review_concept": "study_guide",
}


async def _stage_approved_study_job(
    db: AsyncSession,
    *,
    run: AgentRun,
    approval: HumanApproval,
    recommendation: StudyRecommendation | None,
) -> UUID | None:
    """Stage an idempotent Study job in the approval transaction."""
    if recommendation is None:
        return None
    artifact_type = _APPROVAL_ARTIFACT_TYPES.get(recommendation.action_type)
    if artifact_type is None:
        return None

    evidence_result = await db.execute(
        select(AgentEvidence.document_id)
        .where(
            AgentEvidence.run_id == run.id,
            AgentEvidence.document_id.is_not(None),
        )
        .distinct()
    )
    document_ids = [str(value) for value in evidence_result.scalars().all() if value]
    provenance = dict(run.provenance_json or {})
    instruction = recommendation.rationale_summary.strip()
    if recommendation.estimated_minutes:
        instruction = (
            f"{instruction}\n\nThoi luong de xuat: "
            f"{recommendation.estimated_minutes} phut."
        )
    service = StudyTransformationService(db)
    job, _created = await service.create_run(
        workspace_id=run.workspace_id,
        user_id=run.user_id,
        config={
            "artifact_type": artifact_type,
            "title": recommendation.title,
            "instruction": instruction,
            "source_text": None if document_ids else (
                f"{recommendation.title}\n\n{recommendation.rationale_summary}"
            ),
            "document_ids": document_ids,
            "model": provenance.get("model_requested"),
            "output_language": "vi",
            "origin": "agent_approval",
            "conversation_id": str(run.conversation_id) if run.conversation_id else None,
            "parent_trace_id": run.trace_id,
            "agent_run_id": str(run.id),
            "approval_id": str(approval.id),
        },
        idempotency_key=f"agent-approval:{approval.id}",
        commit=False,
    )
    return job.id


async def _authorized_run(
    db: AsyncSession,
    run_id: UUID,
    user: User,
    *,
    lock_membership: bool = False,
) -> AgentRun:
    query = (
        select(AgentRun)
        .join(
            WorkspaceUser,
            (WorkspaceUser.workspace_id == AgentRun.workspace_id)
            & (WorkspaceUser.user_id == user.id),
        )
        .where(AgentRun.id == run_id, AgentRun.user_id == user.id)
    )
    if lock_membership:
        query = query.with_for_update(of=WorkspaceUser)
    result = await db.execute(query)
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent run not found")
    return run


@router.get("/{run_id}/contract", response_model=PublicRunContract)
async def get_run_contract(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PublicRunContract:
    run = await _authorized_run(db, run_id, current_user)
    if run.conversation_id and not await db.scalar(select(Conversation.id).where(
        Conversation.id == run.conversation_id, Conversation.workspace_id == run.workspace_id,
        Conversation.created_by == current_user.id, Conversation.deleted_at.is_(None))):
        raise HTTPException(404, "Conversation not found")
    from fastapi.responses import JSONResponse
    return JSONResponse(stored_run_contract(run).model_dump(mode="json"), headers={"Cache-Control": "no-store"})


@router.get("/{run_id}/tasks")
async def get_team_tasks(
    run_id: UUID,
    offset: int = Query(default=0, ge=0, le=64),
    limit: int = Query(default=20, ge=1, le=64),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    run = await _authorized_run(db, run_id, current_user)
    if run.conversation_id is None or not await db.scalar(select(Conversation.id).where(
        Conversation.id == run.conversation_id, Conversation.workspace_id == run.workspace_id,
        Conversation.created_by == current_user.id, Conversation.deleted_at.is_(None))):
        raise HTTPException(404, "Conversation not found")
    from app.services.agentic.team_task_store import ROOT_VERSIONS, task_snapshot
    if (run.workflow_version not in ROOT_VERSIONS or (run.state_json or {}).get("parent_run_id")
            or not (run.state_json or {}).get("execution_context", {}).get("group_snapshot")):
        raise HTTPException(409, "Not a team root run")
    from fastapi.responses import JSONResponse
    return JSONResponse(await task_snapshot(db, run, offset=offset, limit=limit),
        headers={"Cache-Control": "no-store"})


@router.get("/{run_id}/wait/{wait_id}")
async def get_actor_wait(run_id: UUID, wait_id: UUID, db: AsyncSession = Depends(get_db),
                         current_user: User = Depends(get_current_user)):
    from fastapi.responses import JSONResponse
    from app.services.agentic.actor_wait import owned_root, inspect_wait
    run = await owned_root(db, run_id, current_user.id)
    return JSONResponse(await inspect_wait(db, run, wait_id), headers={"Cache-Control": "no-store"})


@router.post("/{run_id}/wait/{wait_id}/reply", status_code=202)
async def reply_to_actor(run_id: UUID, wait_id: UUID, data: ActorReplyRequest,
                         db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from fastapi.responses import JSONResponse
    from app.services.agentic.actor_wait import submit_reply
    payload = await submit_reply(db, run_id, wait_id, current_user.id, data)
    return JSONResponse(payload, status_code=202, headers={"Cache-Control": "no-store"})


@router.post("/{run_id}/wait/{wait_id}/decision", status_code=202)
async def decide_actor_action(run_id: UUID, wait_id: UUID, data: ActorApprovalRequest,
                              db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from fastapi.responses import JSONResponse
    from app.services.agentic.actor_wait import submit_decision
    payload = await submit_decision(db, run_id, wait_id, current_user.id, data)
    return JSONResponse(payload, status_code=202, headers={"Cache-Control": "no-store"})


@router.get("/{run_id}", response_model=AgentRunResponse)
async def get_agent_run(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AgentRun:
    return await _authorized_run(db, run_id, current_user)


@router.get("/{run_id}/steps", response_model=list[AgentStepResponse])
async def get_agent_run_steps(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AgentStep]:
    await _authorized_run(db, run_id, current_user)
    result = await db.execute(
        select(AgentStep)
        .where(AgentStep.run_id == run_id)
        .order_by(AgentStep.sequence, AgentStep.attempt, AgentStep.created_at)
    )
    return list(result.scalars().all())


@router.get("/{run_id}/events", response_model=AgentEventListResponse)
async def get_agent_run_events(
    run_id: UUID,
    after_sequence: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AgentEventListResponse:
    await _authorized_run(db, run_id, current_user)
    result = await db.execute(
        select(WorkflowOutbox)
        .where(WorkflowOutbox.run_id == run_id, WorkflowOutbox.sequence > after_sequence)
        .order_by(WorkflowOutbox.sequence)
        .limit(limit)
    )
    rows = list(result.scalars().all())
    items = [AgentEventResponse.model_validate(row) for row in rows]
    return AgentEventListResponse(
        items=items,
        next_sequence=items[-1].sequence if items else after_sequence,
    )


@router.get("/{run_id}/decisions", response_model=list[AgentDecisionResponse])
async def get_agent_run_decisions(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AgentDecision]:
    await _authorized_run(db, run_id, current_user)
    result = await db.execute(
        select(AgentDecision)
        .where(AgentDecision.run_id == run_id)
        .order_by(AgentDecision.created_at)
    )
    return list(result.scalars().all())


@router.get("/{run_id}/recommendations", response_model=list[StudyRecommendationResponse])
async def get_agent_run_recommendations(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[StudyRecommendation]:
    await _authorized_run(db, run_id, current_user)
    result = await db.execute(
        select(StudyRecommendation)
        .where(StudyRecommendation.run_id == run_id)
        .order_by(StudyRecommendation.created_at)
    )
    return list(result.scalars().all())


@router.get("/{run_id}/approvals", response_model=list[HumanApprovalResponse])
async def get_agent_run_approvals(
    run_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[HumanApproval]:
    run = await _authorized_run(db, run_id, current_user)
    result = await db.execute(
        select(HumanApproval)
        .where(HumanApproval.run_id == run_id)
        .order_by(HumanApproval.requested_at)
    )
    return [public_approval(row, run) for row in result.scalars().all()]


@router.post(
    "/{run_id}/approvals/{approval_id}",
    response_model=HumanApprovalResponse,
)
async def resolve_agent_approval(
    run_id: UUID,
    approval_id: UUID,
    payload: ResolveApprovalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HumanApproval:
    await _authorized_run(db, run_id, current_user)
    try:
        run = await AgentRunRepository(db)._locked_run(run_id)
    except LookupError:
        raise HTTPException(404, "Agent run not found") from None
    # Same root -> membership -> room order as Stop/publication.
    if run.user_id != current_user.id or not await db.scalar(select(WorkspaceUser.user_id).where(
        WorkspaceUser.user_id == current_user.id, WorkspaceUser.workspace_id == run.workspace_id).with_for_update()):
        raise HTTPException(404, "Agent run not found")
    if run.conversation_id and not await db.scalar(select(Conversation.id).where(
        Conversation.id == run.conversation_id, Conversation.workspace_id == run.workspace_id,
        Conversation.created_by == current_user.id, Conversation.deleted_at.is_(None)).with_for_update()):
        raise HTTPException(404, "Conversation not found")
    if run.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Approval can only be resolved after the run completes",
        )
    result = await db.execute(
        select(HumanApproval)
        .where(HumanApproval.id == approval_id, HumanApproval.run_id == run_id)
        .with_for_update()
    )
    approval = result.scalar_one_or_none()
    if approval is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval not found")
    target_status = "approved" if payload.action == "approve" else "rejected"
    if approval.status != "pending":
        if approval.status == target_status:
            return public_approval(approval, run)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approval is already resolved")

    decision = await db.scalar(select(AgentDecision).where(AgentDecision.id == approval.decision_id).with_for_update())
    recommendation_result = await db.execute(
        select(StudyRecommendation).where(
            StudyRecommendation.run_id == run_id,
            StudyRecommendation.decision_id == approval.decision_id,
        )
        .with_for_update()
    )
    recommendation = recommendation_result.scalar_one_or_none()
    if target_status == "approved":
        try:
            await verify_study_approval(db, run, approval, recommendation)
        except HTTPException:
            await db.rollback()
            raise
    approval.status = target_status
    approval.resolved_by = current_user.id
    approval.comment = payload.comment
    approval.resolved_at = datetime.now(timezone.utc)
    if decision is not None:
        decision.status = target_status
    if recommendation is not None:
        recommendation.status = target_status
    execution_job_id: UUID | None = None
    if target_status == "approved":
        try:
            execution_job_id = await _stage_approved_study_job(
                db,
                run=run,
                approval=approval,
                recommendation=recommendation,
            )
        except ValueError as exc:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        approval.execution_job_id = execution_job_id
    await AgentRunRepository(db).record_approval_resolution(
        run_id,
        approval_id=approval.id,
        decision_id=approval.decision_id,
        status=target_status,
        resolved_by=current_user.id,
        execution_job_id=execution_job_id,
    )
    await db.refresh(approval)
    if execution_job_id is not None:
        await StudyTransformationService(db).dispatch_pending(
            run_ids=[execution_job_id]
        )
        await db.refresh(approval)
    return public_approval(approval, run)
