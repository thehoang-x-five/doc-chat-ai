"""Authenticated API for agentic traces and human approval decisions."""

from datetime import datetime, timezone

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.db.models import (
    AgentDecision,
    AgentRun,
    AgentStep,
    HumanApproval,
    StudyRecommendation,
    User,
    WorkflowOutbox,
)
from app.schemas.agentic import (
    AgentDecisionResponse,
    AgentEventListResponse,
    AgentEventResponse,
    AgentRunResponse,
    AgentStepResponse,
    HumanApprovalResponse,
    ResolveApprovalRequest,
    StudyRecommendationResponse,
)
from app.services.agentic.persistence import AgentRunRepository


router = APIRouter(prefix="/agent-runs", tags=["agent-runs"])


async def _authorized_run(db: AsyncSession, run_id: UUID, user: User) -> AgentRun:
    result = await db.execute(
        select(AgentRun).where(AgentRun.id == run_id, AgentRun.user_id == user.id)
    )
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent run not found")
    return run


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
    await _authorized_run(db, run_id, current_user)
    result = await db.execute(
        select(HumanApproval)
        .where(HumanApproval.run_id == run_id)
        .order_by(HumanApproval.requested_at)
    )
    return list(result.scalars().all())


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
    run = await _authorized_run(db, run_id, current_user)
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
            return approval
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approval is already resolved")

    approval.status = target_status
    approval.resolved_by = current_user.id
    approval.comment = payload.comment
    approval.resolved_at = datetime.now(timezone.utc)
    decision = await db.get(AgentDecision, approval.decision_id)
    if decision is not None:
        decision.status = target_status
    recommendation_result = await db.execute(
        select(StudyRecommendation).where(
            StudyRecommendation.run_id == run_id,
            StudyRecommendation.decision_id == approval.decision_id,
        )
    )
    recommendation = recommendation_result.scalar_one_or_none()
    if recommendation is not None:
        recommendation.status = target_status
    await AgentRunRepository(db).record_approval_resolution(
        run_id,
        approval_id=approval.id,
        decision_id=approval.decision_id,
        status=target_status,
        resolved_by=current_user.id,
    )
    await db.refresh(approval)
    return approval
