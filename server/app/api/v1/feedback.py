"""
Feedback API endpoints - User feedback collection for RAG responses.

Endpoints:
- POST /api/v1/feedback/like - Like a response
- POST /api/v1/feedback/dislike - Dislike a response
- POST /api/v1/feedback/report - Report an issue
- GET /api/v1/feedback/summary - Get feedback summary
"""
import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, require_admin
from app.db.models import Conversation, Message, User, WorkspaceUser

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/feedback", tags=["feedback"])


# =============================================================================
# Request/Response Models
# =============================================================================

class FeedbackTarget(BaseModel):
    message_id: UUID | None = None
    source_run_id: UUID | None = None
    conversation_id: UUID
    source_exchange_id: UUID | None = None

    @model_validator(mode="after")
    def validate_source(self):
        if (self.message_id is None) == (self.source_run_id is None) or (self.source_run_id and not self.source_exchange_id):
            raise ValueError("Choose one saved Message or public run exchange")
        return self


class LikeFeedbackRequest(FeedbackTarget):
    """Request to like a response."""
    metadata: Optional[dict] = None


class DislikeFeedbackRequest(FeedbackTarget):
    """Request to dislike a response."""
    reason: Optional[str] = None
    issue_type: Optional[str] = Field(
        None,
        description="Type of issue: hallucination, irrelevant, incomplete, incorrect, inappropriate, too_verbose, too_brief, other"
    )
    metadata: Optional[dict] = None


class ReportFeedbackRequest(FeedbackTarget):
    """Request to report a problematic response."""
    issue_type: str = Field(
        ...,
        description="Type of issue being reported"
    )
    description: str = Field(
        ...,
        description="Detailed description of the issue"
    )
    expected_response: Optional[str] = Field(
        None,
        description="What was the expected response"
    )
    metadata: Optional[dict] = None


class FeedbackResponse(BaseModel):
    """Response after submitting feedback."""
    success: bool
    feedback_id: str
    message: str


class FeedbackSummaryResponse(BaseModel):
    """Feedback summary statistics."""
    total_feedback: int
    likes: int
    dislikes: int
    reports: int
    approval_rate: float
    common_issues: list[tuple[str, int]]


# =============================================================================
# Global FeedbackCollector instance
# =============================================================================

_feedback_collector = None


def _get_feedback_collector():
    """Get or create FeedbackCollector singleton."""
    global _feedback_collector
    if _feedback_collector is None:
        try:
            from app.services.quality.feedback_collector import FeedbackCollector
            _feedback_collector = FeedbackCollector()
            logger.info("FeedbackCollector initialized")
        except ImportError as e:
            logger.warning(f"FeedbackCollector not available: {e}")
    return _feedback_collector


async def _ensure_feedback_target(
    db: AsyncSession,
    user_id: UUID,
    message_id: UUID | None,
    conversation_id: UUID,
    source_exchange_id: UUID | None = None,
    source_run_id: UUID | None = None,
) -> dict:
    if source_run_id is not None:
        room = await db.scalar(select(Conversation.id).join(WorkspaceUser,
            (WorkspaceUser.workspace_id == Conversation.workspace_id) & (WorkspaceUser.user_id == user_id)).where(
                Conversation.id == conversation_id, Conversation.created_by == user_id, Conversation.deleted_at.is_(None)))
        if room is None:
            raise HTTPException(404, "Message not found")
        from app.services.agentic.group_whiteboard import source_answer
        _, author_id, author_name, fingerprint = await source_answer(db, conversation_id, None,
            run_id=source_run_id, exchange_id=source_exchange_id)
        return {"source_message_id": None, "source_run_id": str(source_run_id),
            "source_exchange_id": str(source_exchange_id), "author_id": str(author_id) if author_id else None,
            "author_name": author_name, "source_hash": fingerprint}
    target = await db.scalar(
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .join(
            WorkspaceUser,
            (WorkspaceUser.workspace_id == Conversation.workspace_id)
            & (WorkspaceUser.user_id == user_id),
        )
        .where(
            Message.id == message_id,
            Message.conversation_id == conversation_id,
            Message.role == "assistant",
            Conversation.created_by == user_id,
            Conversation.deleted_at.is_(None),
        )
    )
    if target is None:
        raise HTTPException(status_code=404, detail="Message not found")
    from app.services.agentic.group_whiteboard import public_answer
    _, author_id, author_name, fingerprint = public_answer(target, source_exchange_id)
    return {"source_message_id": str(message_id), "source_run_id": None,
        "source_exchange_id": str(source_exchange_id) if source_exchange_id else None,
        "author_id": str(author_id) if author_id else None,
        "author_name": author_name, "source_hash": fingerprint}


# =============================================================================
# Endpoints
# =============================================================================

@router.post("/like", response_model=FeedbackResponse)
async def like_response(
    request: LikeFeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Like a response.
    
    Records positive feedback for a RAG response to track quality.
    """
    target = await _ensure_feedback_target(
        db, current_user.id, request.message_id, request.conversation_id, request.source_exchange_id, request.source_run_id
    )
    collector = _get_feedback_collector()
    if not collector:
        raise HTTPException(
            status_code=503,
            detail="Feedback service not available"
        )
    
    try:
        feedback_id = await collector.like(
            trace_id=str(request.source_exchange_id or request.message_id),
            query=str(request.conversation_id),
            response="",
            pattern_used="unknown",
            metadata={**(request.metadata or {}), **target},
        )
        
        logger.info(f"✅ Like recorded for message {request.message_id}")
        
        return FeedbackResponse(
            success=True,
            feedback_id=feedback_id,
            message="Thank you for your feedback!"
        )
        
    except Exception as e:
        logger.error(f"Failed to record like: {e}")
        raise HTTPException(status_code=500, detail="Could not record feedback")


@router.post("/dislike", response_model=FeedbackResponse)
async def dislike_response(
    request: DislikeFeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Dislike a response with optional reason.
    
    Records negative feedback with issue categorization.
    """
    target = await _ensure_feedback_target(
        db, current_user.id, request.message_id, request.conversation_id, request.source_exchange_id, request.source_run_id
    )
    collector = _get_feedback_collector()
    if not collector:
        raise HTTPException(
            status_code=503,
            detail="Feedback service not available"
        )
    
    try:
        metadata = {**(request.metadata or {}), **target}
        if request.reason:
            metadata["reason"] = request.reason
        if request.issue_type:
            metadata["issue_type"] = request.issue_type
        
        feedback_id = await collector.dislike(
            trace_id=str(request.source_exchange_id or request.message_id),
            query=str(request.conversation_id),
            response="",
            pattern_used="unknown",
            comment=request.reason,
            metadata=metadata,
        )
        
        logger.info(f"👎 Dislike recorded for message {request.message_id}: {request.issue_type}")
        
        return FeedbackResponse(
            success=True,
            feedback_id=feedback_id,
            message="Thank you for helping us improve!"
        )
        
    except Exception as e:
        logger.error(f"Failed to record dislike: {e}")
        raise HTTPException(status_code=500, detail="Could not record feedback")


@router.post("/report", response_model=FeedbackResponse)
async def report_response(
    request: ReportFeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Report a problematic response.
    
    Records detailed report for review and improvement.
    """
    target = await _ensure_feedback_target(
        db, current_user.id, request.message_id, request.conversation_id, request.source_exchange_id, request.source_run_id
    )
    collector = _get_feedback_collector()
    if not collector:
        raise HTTPException(
            status_code=503,
            detail="Feedback service not available"
        )
    
    try:
        from app.services.quality.feedback_collector import IssueType
        
        # Map issue type
        try:
            issue = IssueType(request.issue_type)
        except ValueError:
            issue = IssueType.OTHER
        
        metadata = {**(request.metadata or {}), **target}
        metadata["description"] = request.description
        if request.expected_response:
            metadata["expected_response"] = request.expected_response
        
        feedback_id = await collector.report(
            trace_id=str(request.source_exchange_id or request.message_id),
            query=str(request.conversation_id),
            response="",
            pattern_used="unknown",
            issue_type=issue,
            comment=request.description,
            metadata=metadata,
        )
        
        logger.warning(f"🚨 Report recorded for message {request.message_id}: {request.issue_type} - {request.description[:100]}")
        
        return FeedbackResponse(
            success=True,
            feedback_id=feedback_id,
            message="Thank you for reporting. We'll review this issue."
        )
        
    except Exception as e:
        logger.error(f"Failed to record report: {e}")
        raise HTTPException(status_code=500, detail="Could not record feedback")


@router.get("/summary", response_model=FeedbackSummaryResponse)
async def get_feedback_summary(
    pattern_name: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """
    Get feedback summary statistics.
    
    Returns aggregated feedback data for monitoring.
    """
    collector = _get_feedback_collector()
    if not collector:
        return FeedbackSummaryResponse(
            total_feedback=0,
            likes=0,
            dislikes=0,
            reports=0,
            approval_rate=0.0,
            common_issues=[],
        )
    
    try:
        summary = await collector.get_summary(pattern_name=pattern_name)
        
        return FeedbackSummaryResponse(
            total_feedback=summary.total_feedback,
            likes=summary.likes,
            dislikes=summary.dislikes,
            reports=summary.reports,
            approval_rate=summary.approval_rate,
            common_issues=[(issue.value, count) for issue, count in summary.common_issues],
        )
        
    except Exception as e:
        logger.error(f"Failed to get feedback summary: {e}")
        return FeedbackSummaryResponse(
            total_feedback=0,
            likes=0,
            dislikes=0,
            reports=0,
            approval_rate=0.0,
            common_issues=[],
        )
