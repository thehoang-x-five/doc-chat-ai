"""
Memori API endpoints for memory management.
Provides endpoints for:
- Viewing recalled facts
- Manual fact management
- Knowledge graph queries
- Memory statistics
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.db.models import User, WorkspaceUser
from app.services.memori import MemoriManager, MemoriConfig
from app.services.memori.models import SemanticTriple

logger = logging.getLogger(__name__)


def _queue_memory_cache_invalidation(entity_id: str, workspace_id: UUID) -> None:
    """Queue cache invalidation without extending the API response path."""
    from app.queue.tasks.memori_tasks import invalidate_memori_cache_task

    try:
        invalidate_memori_cache_task.apply_async(
            kwargs={"entity_id": entity_id, "workspace_id": str(workspace_id)}
        )
    except Exception:
        logger.exception(
            "Could not queue memory cache invalidation for entity %s in workspace %s",
            entity_id,
            workspace_id,
        )


async def require_memori_access(
    request: Request,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Require workspace membership and prevent cross-user memory access."""
    membership = await db.execute(
        select(WorkspaceUser.user_id).where(
            WorkspaceUser.workspace_id == workspace_id,
            WorkspaceUser.user_id == current_user.id,
        )
    )
    if membership.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Workspace access denied",
        )

    requested_entity_id = (
        request.path_params.get("entity_id")
        or request.query_params.get("entity_id")
    )
    is_admin = str(current_user.role_global or "").upper() == "ADMIN"
    if requested_entity_id and requested_entity_id != str(current_user.id) and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Memory access denied",
        )

    requested_fact_id = request.path_params.get("fact_id")
    if requested_fact_id and not is_admin:
        from app.db.models import MemoriEntity, MemoriEntityFact

        fact_owner = await db.execute(
            select(MemoriEntity.external_id)
            .join(MemoriEntityFact, MemoriEntityFact.entity_id == MemoriEntity.id)
            .where(
                MemoriEntityFact.id == int(requested_fact_id),
                MemoriEntity.workspace_id == workspace_id,
            )
        )
        if fact_owner.scalar_one_or_none() != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Memory access denied",
            )


router = APIRouter(
    prefix="/memori",
    tags=["Memory"],
    dependencies=[Depends(require_memori_access)],
)


# =============================================================================
# SCHEMAS
# =============================================================================

class FactCreate(BaseModel):
    """Schema for creating a fact."""
    content: str = Field(..., description="Fact content")
    importance_score: float = Field(default=1.0, ge=0.0, le=10.0)
    memory_type: str = Field(default="memory", pattern="^(memory|study)$")
    source_type: str = Field(default="manual")


class FactContentUpdate(BaseModel):
    """Schema for editing a study notebook entry."""
    content: str = Field(..., min_length=1, max_length=120_000)
    expected_content_hash: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


class FactBulkDeleteRequest(BaseModel):
    """Delete several facts in one workspace-scoped operation."""
    fact_ids: List[int] = Field(min_length=1, max_length=100)


class FactResponse(BaseModel):
    """Schema for fact response."""
    id: int
    content: str
    similarity: float = 0.0
    lexical_score: float = 0.0
    rank_score: float = 0.0
    importance_score: float = 1.0
    is_pinned: bool = False
    created_at: Optional[datetime] = None
    memory_type: str = "memory"
    source_type: str = "manual"
    content_vi: Optional[str] = None
    content_en: Optional[str] = None
    source_language: Optional[str] = None


class PendingFactResponse(BaseModel):
    """Conversation-derived fact awaiting user approval."""
    id: int
    content: str
    importance_score: float
    conversation_id: Optional[UUID] = None
    created_at: Optional[datetime] = None
    content_vi: Optional[str] = None
    content_en: Optional[str] = None
    source_language: Optional[str] = None


class PendingFactApproval(BaseModel):
    """User-selected importance used when approving a candidate."""
    importance_score: float = Field(default=5.0, ge=0.0, le=10.0)


class TripleCreate(BaseModel):
    """Schema for creating a semantic triple."""
    subject_name: str
    subject_type: Optional[str] = None
    predicate: str
    object_name: str
    object_type: Optional[str] = None
    memory_type: str = Field(default="memory", pattern="^(memory|study)$")
    source_type: str = Field(default="direct")


class TripleResponse(BaseModel):
    """Schema for triple response."""
    subject_name: str
    subject_type: Optional[str]
    predicate: str
    object_name: str
    object_type: Optional[str]
    memory_type: str = "memory"
    source_type: str = "manual"


class RecallRequest(BaseModel):
    """Schema for recall request."""
    query: str = Field(..., description="Query to search for relevant facts")
    limit: int = Field(default=5, ge=1, le=50)


class RecallResponse(BaseModel):
    """Schema for recall response."""
    facts: List[FactResponse]
    query: str
    total_found: int


class ActivityBucketResponse(BaseModel):
    """Count for a local date or time bucket."""
    key: str
    count: int


class MemoryStatsResponse(BaseModel):
    """Schema for memory statistics."""
    entity_id: str
    total_facts: int
    total_triples: int
    avg_importance: float
    memory_facts: int = 0
    study_facts: int = 0
    memory_triples: int = 0
    study_triples: int = 0
    manual_memory_facts: int = 0
    conversation_memory_facts: int = 0
    facts_today: int = 0
    daily_activity: List[ActivityBucketResponse] = Field(default_factory=list)
    hourly_activity: List[ActivityBucketResponse] = Field(default_factory=list)


# =============================================================================
# ENDPOINTS
# =============================================================================

@router.get(
    "/pending-facts/{entity_id}",
    response_model=List[PendingFactResponse],
    summary="List conversation memory candidates",
)
async def list_pending_facts(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    from app.services.memori.pending_fact_service import PendingFactService

    candidates = await PendingFactService(db).list_candidates(
        entity_id=entity_id,
        workspace_id=workspace_id,
        limit=limit,
    )
    return [
        PendingFactResponse(
            id=item.id,
            content=item.content,
            content_vi=item.content_vi,
            content_en=item.content_en,
            source_language=item.source_language,
            importance_score=item.importance_score,
            conversation_id=item.conversation_id,
            created_at=item.created_at,
        )
        for item in candidates
    ]


@router.post(
    "/pending-facts/{entity_id}/{candidate_id}/approve",
    summary="Approve a conversation memory candidate",
)
async def approve_pending_fact(
    entity_id: str,
    candidate_id: int,
    payload: PendingFactApproval,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    from app.queue.tasks.memori_tasks import queue_memori_fact_enrichment
    from app.services.memori.pending_fact_service import (
        PendingFactNotFoundError,
        PendingFactService,
    )

    try:
        approved = await PendingFactService(db).approve(
            candidate_id=candidate_id,
            entity_id=entity_id,
            workspace_id=workspace_id,
            importance_score=payload.importance_score,
        )
        await db.commit()
    except PendingFactNotFoundError as exc:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception:
        await db.rollback()
        raise

    if approved.fact_ids:
        queue_memori_fact_enrichment(
            fact_ids=approved.fact_ids,
            entity_id=entity_id,
            workspace_id=str(workspace_id),
            conversation_id=(
                str(approved.conversation_id) if approved.conversation_id else None
            ),
        )
    _queue_memory_cache_invalidation(entity_id, workspace_id)
    return {"success": True, "fact_ids": approved.fact_ids}


@router.delete(
    "/pending-facts/{entity_id}/{candidate_id}",
    summary="Reject a conversation memory candidate",
)
async def reject_pending_fact(
    entity_id: str,
    candidate_id: int,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    from app.services.memori.pending_fact_service import (
        PendingFactNotFoundError,
        PendingFactService,
    )

    try:
        await PendingFactService(db).reject(
            candidate_id=candidate_id,
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        await db.commit()
    except PendingFactNotFoundError as exc:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"success": True, "candidate_id": candidate_id}

@router.post(
    "/recall",
    response_model=RecallResponse,
    summary="Recall relevant facts",
    description="Search for facts relevant to a query using semantic similarity"
)
async def recall_facts(
    request: RecallRequest,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    entity_id: Optional[str] = Query(None, description="Entity ID (user ID)"),
    conversation_id: Optional[UUID] = Query(None, description="Conversation ID"),
    memory_type: Optional[str] = Query(None, pattern="^(memory|study)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Recall relevant facts for a query."""
    # Membership shares documents, not the private memories of other members.
    # Never let an omitted entity select the manager's workspace/conversation fallback.
    entity_id = entity_id or str(current_user.id)
    if conversation_id:
        from app.db.models import Conversation

        conversation = await db.scalar(select(Conversation.id).where(
            Conversation.id == conversation_id,
            Conversation.workspace_id == workspace_id,
            Conversation.deleted_at.is_(None),
        ))
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        facts = await manager.recall_for_query(
            query=request.query,
            entity_id=entity_id,
            conversation_id=conversation_id,
            limit=request.limit,
            memory_type=memory_type,
        )
        
        return RecallResponse(
            facts=[
                FactResponse(
                    id=f.id,
                    content=f.content,
                    similarity=f.similarity,
                    lexical_score=f.lexical_score,
                    rank_score=f.rank_score,
                    importance_score=getattr(f, "importance_score", 1.0),
                    is_pinned=getattr(f, "is_pinned", False),
                    created_at=getattr(f, "created_at", None),
                    memory_type=getattr(f, "memory_type", "memory") or "memory",
                    source_type=getattr(f, "source_type", "manual") or "manual",
                    content_vi=getattr(f, "content_vi", None),
                    content_en=getattr(f, "content_en", None),
                    source_language=getattr(f, "source_language", None),
                )
                for f in facts
            ],
            query=request.query,
            total_found=len(facts),
        )
    except Exception as e:
        logger.error(f"Recall failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to recall facts: {str(e)}"
        )


@router.get(
    "/facts/{entity_id}",
    response_model=List[FactResponse],
    summary="List all facts for an entity",
    description="Get all facts for an entity (no semantic search, just list)"
)
async def list_facts(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    memory_type: Optional[str] = Query(None, pattern="^(memory|study)$"),
    db: AsyncSession = Depends(get_db),
):
    """List all facts for an entity."""
    from sqlalchemy import select, desc
    from app.db.models import MemoriEntity, MemoriEntityFact
    
    try:
        # Get entity internal ID
        result = await db.execute(
            select(MemoriEntity.id).where(
                MemoriEntity.external_id == entity_id,
                MemoriEntity.workspace_id == workspace_id,
            )
        )
        internal_id = result.scalar_one_or_none()
        
        if not internal_id:
            return []
        
        # Get facts directly from MemoriEntityFact (which contains content)
        query = select(MemoriEntityFact).where(MemoriEntityFact.entity_id == internal_id)
        if memory_type:
            query = query.where(MemoriEntityFact.memory_type == memory_type)
        query = (
            query
            .order_by(desc(MemoriEntityFact.importance_score), desc(MemoriEntityFact.created_at))
            .limit(limit)
            .offset(offset)
        )
        
        result = await db.execute(query)
        facts = result.scalars().all()
        
        return [
            FactResponse(
                id=f.id,
                content=f.content,
                similarity=0.0,  # Listing is not a relevance-ranked search.
                lexical_score=0.0,
                rank_score=0.0,
                importance_score=f.importance_score if f.importance_score is not None else 1.0,
                is_pinned=f.is_pinned,
                created_at=f.created_at,
                memory_type=getattr(f, "memory_type", "memory") or "memory",
                source_type=getattr(f, "source_type", "manual") or "manual",
                content_vi=f.content_vi,
                content_en=f.content_en,
                source_language=f.source_language,
            )
            for f in facts
        ]
    except Exception as e:
        logger.error(f"Failed to list facts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list facts: {str(e)}"
        )


@router.post(
    "/facts/bulk-delete",
    summary="Delete multiple facts",
    description="Delete up to 100 facts and remove graph edges without remaining evidence",
)
async def bulk_delete_facts(
    payload: FactBulkDeleteRequest,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a validated set of facts and their graph evidence in one transaction."""
    from app.db.models import MemoriEntity, MemoriEntityFact

    fact_ids = list(dict.fromkeys(payload.fact_ids))
    result = await db.execute(
        select(MemoriEntityFact, MemoriEntity.external_id)
        .join(MemoriEntity, MemoriEntityFact.entity_id == MemoriEntity.id)
        .where(
            MemoriEntityFact.id.in_(fact_ids),
            MemoriEntity.workspace_id == workspace_id,
        )
    )
    fact_rows = list(result.all())
    if len(fact_rows) != len(fact_ids):
        raise HTTPException(status_code=404, detail="One or more facts were not found")

    is_admin = str(current_user.role_global or "").upper() == "ADMIN"
    if not is_admin and any(
        external_entity_id != str(current_user.id)
        for _, external_entity_id in fact_rows
    ):
        raise HTTPException(status_code=403, detail="Memory access denied")

    deleted_triples = 0
    affected_entities: set[str] = set()
    try:
        for fact, external_entity_id in fact_rows:
            manager = MemoriManager(
                db,
                MemoriConfig(
                    entity_id=str(external_entity_id),
                    workspace_id=workspace_id,
                ),
            )
            deleted_triples += await manager.remove_graph_evidence_for_fact(fact.id)
            await db.delete(fact)
            affected_entities.add(str(external_entity_id))
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    for external_entity_id in affected_entities:
        _queue_memory_cache_invalidation(external_entity_id, workspace_id)
    return {
        "deleted_ids": fact_ids,
        "deleted_count": len(fact_ids),
        "deleted_triples": deleted_triples,
    }


@router.post(
    "/facts/{entity_id}",
    response_model=List[int],
    summary="Add facts to an entity",
    description="Persist facts immediately and queue semantic-search and graph enrichment"
)
async def add_facts(
    entity_id: str,
    facts: List[FactCreate],
    workspace_id: UUID = Query(..., description="Workspace ID"),
    conversation_id: Optional[UUID] = Query(None, description="Source conversation"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add facts to an entity."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        if not facts:
            return []
        fact_contents = [f.content.strip() for f in facts if f.content.strip()]
        if not fact_contents:
            raise HTTPException(status_code=422, detail="Fact content cannot be empty")
        memory_types = {f.memory_type for f in facts}
        source_types = {f.source_type for f in facts}
        if len(memory_types) != 1 or len(source_types) != 1:
            raise HTTPException(
                status_code=422,
                detail="A memory batch must use one memory_type and one source_type",
            )
        importance = facts[0].importance_score if facts else 1.0
        memory_type = facts[0].memory_type if facts else "memory"
        source_type = facts[0].source_type if facts else "manual"
        
        created_ids = await manager.add_facts(
            entity_id=entity_id,
            facts=fact_contents,
            conversation_id=conversation_id,
            importance_score=importance,
            importance_scores=[f.importance_score for f in facts],
            memory_type=memory_type,
            source_type=source_type,
            defer_enrichment=True,
        )

        await db.commit()
        if created_ids:
            from app.queue.tasks.memori_tasks import queue_memori_fact_enrichment

            queue_memori_fact_enrichment(
                fact_ids=created_ids,
                entity_id=entity_id,
                workspace_id=str(workspace_id),
                conversation_id=str(conversation_id) if conversation_id else None,
            )
        return created_ids
    except HTTPException:
        await db.rollback()
        raise
    except Exception as e:
        logger.error(f"Failed to add facts: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add facts: {str(e)}"
        )


@router.post(
    "/triples/{entity_id}",
    response_model=List[int],
    summary="Add semantic triples",
    description="Add semantic triples (knowledge graph relationships) for an entity"
)
async def add_triples(
    entity_id: str,
    triples: List[TripleCreate],
    workspace_id: UUID = Query(..., description="Workspace ID"),
    conversation_id: Optional[UUID] = Query(None, description="Source conversation"),
    db: AsyncSession = Depends(get_db),
):
    """Add semantic triples to knowledge graph."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        semantic_triples = [
            SemanticTriple(
                subject_name=t.subject_name,
                subject_type=t.subject_type,
                predicate=t.predicate,
                object_name=t.object_name,
                object_type=t.object_type,
                memory_type=t.memory_type,
                source_type=t.source_type,
            )
            for t in triples
        ]
        memory_type = semantic_triples[0].memory_type if semantic_triples else "memory"
        source_type = semantic_triples[0].source_type if semantic_triples else "direct"
        # This endpoint creates an explicit graph relationship without a fact.
        # Distinguish it from fact-derived manual memory so provenance filtering
        # does not expose stale legacy rows.
        if source_type == "manual":
            source_type = "direct"
        
        created_ids = await manager.add_semantic_triples(
            entity_id=entity_id,
            triples=semantic_triples,
            conversation_id=conversation_id,
            memory_type=memory_type,
            source_type=source_type,
        )
        
        await db.commit()
        _queue_memory_cache_invalidation(entity_id, workspace_id)
        return created_ids
    except Exception as e:
        logger.error(f"Failed to add triples: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add triples: {str(e)}"
        )


@router.get(
    "/knowledge-graph/{entity_id}",
    response_model=List[TripleResponse],
    summary="Get knowledge graph",
    description="Get semantic triples (knowledge graph) for an entity"
)
async def get_knowledge_graph(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    limit: int = Query(default=100, ge=1, le=1000),
    memory_type: Optional[str] = Query(None, pattern="^(memory|study)$"),
    include_unlinked: bool = Query(
        False,
        description="Include legacy graph rows that have no fact evidence",
    ),
    db: AsyncSession = Depends(get_db),
):
    """Get knowledge graph triples for an entity."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        triples = await manager.get_knowledge_graph(
            entity_id,
            limit=limit,
            memory_type=memory_type,
            include_unlinked=include_unlinked,
        )
        
        return [
            TripleResponse(
                subject_name=t.subject_name,
                subject_type=t.subject_type,
                predicate=t.predicate,
                object_name=t.object_name,
                object_type=t.object_type,
                memory_type=t.memory_type,
                source_type=t.source_type,
            )
            for t in triples
        ]
    except Exception as e:
        logger.error(f"Failed to get knowledge graph: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get knowledge graph: {str(e)}"
        )


@router.get(
    "/stats/{entity_id}",
    response_model=MemoryStatsResponse,
    summary="Get memory statistics",
    description="Get statistics about stored memories for an entity"
)
async def get_memory_stats(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    memory_type: Optional[str] = Query(None, pattern="^(memory|study)$"),
    timezone_offset_minutes: int = Query(default=0, ge=-840, le=840),
    db: AsyncSession = Depends(get_db),
):
    """Get consistent active-memory statistics for an entity."""
    from sqlalchemy import exists, func, or_, select
    from app.db.models import (
        MemoriEntity,
        MemoriEntityFact,
        MemoriFactGraphLink,
        MemoriKnowledgeGraph,
    )
    
    try:
        # Get entity
        result = await db.execute(
            select(MemoriEntity.id).where(
                MemoriEntity.external_id == entity_id,
                MemoriEntity.workspace_id == workspace_id,
            )
        )
        internal_id = result.scalar_one_or_none()
        
        if not internal_id:
            return MemoryStatsResponse(
                entity_id=entity_id,
                total_facts=0,
                total_triples=0,
                avg_importance=0.0,
            )

        # Browser offsets follow Date.getTimezoneOffset(): UTC - local time.
        local_now = datetime.now(timezone.utc) - timedelta(minutes=timezone_offset_minutes)
        local_today = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
        utc_today = local_today + timedelta(minutes=timezone_offset_minutes)
        utc_tomorrow = utc_today + timedelta(days=1)

        scope_fact_conditions = []
        if memory_type:
            scope_fact_conditions.append(MemoriEntityFact.memory_type == memory_type)

        def scoped_fact_count(*conditions):
            count_expression = func.count(MemoriEntityFact.id)
            all_conditions = [*scope_fact_conditions, *conditions]
            return count_expression.filter(*all_conditions) if all_conditions else count_expression

        avg_importance_expression = func.avg(MemoriEntityFact.importance_score)
        if scope_fact_conditions:
            avg_importance_expression = avg_importance_expression.filter(*scope_fact_conditions)

        daily_ranges = []
        for days_ago in range(6, -1, -1):
            local_start = local_today - timedelta(days=days_ago)
            utc_start = local_start + timedelta(minutes=timezone_offset_minutes)
            daily_ranges.append((
                local_start.date().isoformat(),
                utc_start,
                utc_start + timedelta(days=1),
            ))

        hourly_ranges = [
            ("00-06", utc_today, utc_today + timedelta(hours=6)),
            ("06-12", utc_today + timedelta(hours=6), utc_today + timedelta(hours=12)),
            ("12-18", utc_today + timedelta(hours=12), utc_today + timedelta(hours=18)),
            ("18-24", utc_today + timedelta(hours=18), utc_tomorrow),
        ]

        fact_columns = [
            scoped_fact_count().label("total_facts"),
            avg_importance_expression.label("avg_importance"),
            func.count(MemoriEntityFact.id)
            .filter(*scope_fact_conditions, MemoriEntityFact.memory_type == "memory")
            .label("memory_facts"),
            func.count(MemoriEntityFact.id)
            .filter(*scope_fact_conditions, MemoriEntityFact.memory_type == "study")
            .label("study_facts"),
            func.count(MemoriEntityFact.id)
            .filter(
                *scope_fact_conditions,
                MemoriEntityFact.memory_type == "memory",
                MemoriEntityFact.source_type != "conversation",
            )
            .label("manual_memory_facts"),
            func.count(MemoriEntityFact.id)
            .filter(
                *scope_fact_conditions,
                MemoriEntityFact.memory_type == "memory",
                MemoriEntityFact.source_type == "conversation",
            )
            .label("conversation_memory_facts"),
            scoped_fact_count(
                MemoriEntityFact.created_at >= utc_today,
                MemoriEntityFact.created_at < utc_tomorrow,
            ).label("facts_today"),
        ]
        fact_columns.extend(
            scoped_fact_count(
                MemoriEntityFact.created_at >= start,
                MemoriEntityFact.created_at < end,
            ).label(f"day_{index}")
            for index, (_, start, end) in enumerate(daily_ranges)
        )
        fact_columns.extend(
            scoped_fact_count(
                MemoriEntityFact.created_at >= start,
                MemoriEntityFact.created_at < end,
            ).label(f"hour_{index}")
            for index, (_, start, end) in enumerate(hourly_ranges)
        )

        facts_result = await db.execute(
            select(*fact_columns).where(MemoriEntityFact.entity_id == internal_id)
        )
        facts_row = facts_result.mappings().one()

        has_fact_evidence = exists(
            select(MemoriFactGraphLink.fact_id).where(
                MemoriFactGraphLink.graph_id == MemoriKnowledgeGraph.id
            )
        )
        scope_triple_conditions = [
            MemoriKnowledgeGraph.expired_at.is_(None),
            or_(has_fact_evidence, MemoriKnowledgeGraph.source_type == "direct"),
        ]
        if memory_type:
            scope_triple_conditions.append(MemoriKnowledgeGraph.memory_type == memory_type)

        triples_result = await db.execute(
            select(
                func.count(MemoriKnowledgeGraph.id)
                .filter(*scope_triple_conditions)
                .label("total_triples"),
                func.count(MemoriKnowledgeGraph.id)
                .filter(
                    *scope_triple_conditions,
                    MemoriKnowledgeGraph.memory_type == "memory",
                )
                .label("memory_triples"),
                func.count(MemoriKnowledgeGraph.id)
                .filter(
                    *scope_triple_conditions,
                    MemoriKnowledgeGraph.memory_type == "study",
                )
                .label("study_triples"),
            )
            .where(MemoriKnowledgeGraph.entity_id == internal_id)
        )
        triples_row = triples_result.mappings().one()

        return MemoryStatsResponse(
            entity_id=entity_id,
            total_facts=facts_row["total_facts"] or 0,
            total_triples=triples_row["total_triples"] or 0,
            avg_importance=float(facts_row["avg_importance"] or 0.0),
            memory_facts=facts_row["memory_facts"] or 0,
            study_facts=facts_row["study_facts"] or 0,
            memory_triples=triples_row["memory_triples"] or 0,
            study_triples=triples_row["study_triples"] or 0,
            manual_memory_facts=facts_row["manual_memory_facts"] or 0,
            conversation_memory_facts=facts_row["conversation_memory_facts"] or 0,
            facts_today=facts_row["facts_today"] or 0,
            daily_activity=[
                {"key": key, "count": facts_row[f"day_{index}"] or 0}
                for index, (key, _, _) in enumerate(daily_ranges)
            ],
            hourly_activity=[
                {"key": key, "count": facts_row[f"hour_{index}"] or 0}
                for index, (key, _, _) in enumerate(hourly_ranges)
            ],
        )
    except Exception as e:
        logger.error(f"Failed to get memory stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get memory stats: {str(e)}"
        )


@router.delete(
    "/facts/{fact_id}",
    summary="Delete fact",
    description="Delete a single fact from memory"
)
async def delete_fact(
    fact_id: int,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Delete a single fact, scoped by workspace."""
    try:
        from app.db.models import MemoriEntity, MemoriEntityFact

        result = await db.execute(
            select(MemoriEntityFact, MemoriEntity.external_id)
            .join(MemoriEntity, MemoriEntityFact.entity_id == MemoriEntity.id)
            .where(
                MemoriEntityFact.id == fact_id,
                MemoriEntity.workspace_id == workspace_id,
            )
        )
        fact_row = result.one_or_none()

        if not fact_row:
            raise HTTPException(status_code=404, detail=f"Fact {fact_id} not found")
        fact, external_entity_id = fact_row

        manager = MemoriManager(
            db,
            MemoriConfig(
                entity_id=str(external_entity_id),
                workspace_id=workspace_id,
            ),
        )
        deleted_triples = await manager.remove_graph_evidence_for_fact(fact_id)

        await db.delete(fact)
        await db.commit()
        _queue_memory_cache_invalidation(str(external_entity_id), workspace_id)

        return {
            "success": True,
            "fact_id": fact_id,
            "deleted_triples": deleted_triples,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete fact: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.patch(
    "/facts/{fact_id}/content",
    summary="Update a study notebook entry",
    description="Update study-note content and queue semantic-search enrichment",
)
async def update_fact_content(
    fact_id: int,
    payload: FactContentUpdate,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Edit a study note while preserving workspace and owner isolation."""
    try:
        from app.db.models import MemoriEntity, MemoriEntityFact

        result = await db.execute(
            select(MemoriEntityFact, MemoriEntity.external_id)
            .join(MemoriEntity, MemoriEntityFact.entity_id == MemoriEntity.id)
            .where(
                MemoriEntityFact.id == fact_id,
                MemoriEntity.workspace_id == workspace_id,
            )
            .with_for_update(of=MemoriEntityFact)
            .execution_options(populate_existing=True)
        )
        fact_row = result.one_or_none()
        if not fact_row:
            raise HTTPException(status_code=404, detail=f"Fact {fact_id} not found")
        fact, external_entity_id = fact_row
        if fact.memory_type != "study":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only study notebook entries can be edited",
            )

        content = payload.content.strip()
        if payload.expected_content_hash is not None:
            from app.services.study.notebook_assistant_service import digest
            if digest(fact.content) != payload.expected_content_hash:
                raise HTTPException(status_code=409, detail="Notebook page changed; keep your draft and reload before saving")
        if not content:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Study note content cannot be empty",
            )
        if content == fact.content:
            return {"success": True, "fact_id": fact_id, "content": content}

        fact.content = content
        fact.content_vi = content if fact.source_language == "vi" else None
        fact.content_en = content if fact.source_language == "en" else None
        fact.content_embedding = None
        manager = MemoriManager(
            db,
            MemoriConfig(
                entity_id=str(external_entity_id),
                workspace_id=workspace_id,
            ),
        )
        await manager.remove_graph_evidence_for_fact(fact_id)
        await db.commit()
        from app.queue.tasks.memori_tasks import queue_memori_fact_enrichment

        queue_memori_fact_enrichment(
            fact_ids=[fact_id],
            entity_id=str(external_entity_id),
            workspace_id=str(workspace_id),
            conversation_id=str(fact.conversation_id) if fact.conversation_id else None,
        )
        logger.info("Updated study notebook fact %s", fact_id)
        return {"success": True, "fact_id": fact_id, "content": content}
    except HTTPException:
        await db.rollback()
        raise
    except Exception as exc:
        logger.error("Failed to update study notebook fact %s: %s", fact_id, exc)
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(exc))


@router.delete(
    "/cleanup/{entity_id}",
    summary="Cleanup old facts",
    description="Remove old/low-importance facts to prevent unbounded growth"
)
async def cleanup_facts(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    max_facts: int = Query(default=1000, ge=100, le=10000),
    min_importance: float = Query(default=0.1, ge=0.0, le=1.0),
    db: AsyncSession = Depends(get_db),
):
    """Cleanup old/low-importance facts."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        deleted_count = await manager.cleanup_old_facts(
            entity_id=entity_id,
            max_facts=max_facts,
            min_importance=min_importance,
        )
        
        await db.commit()
        if deleted_count:
            _queue_memory_cache_invalidation(entity_id, workspace_id)
        return {"deleted_count": deleted_count}
    except Exception as e:
        logger.error(f"Failed to cleanup facts: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cleanup facts: {str(e)}"
        )


# =============================================================================
# PREFERENCE ENDPOINTS (Phase 2)
# =============================================================================

class PreferenceCreate(BaseModel):
    """Schema for creating preferences."""
    preferences: dict = Field(..., description="Dict of preferences {key: value}")


class PreferenceResponse(BaseModel):
    """Schema for preference response."""
    entity_id: str
    preferences: dict


@router.post(
    "/preferences/{entity_id}",
    response_model=dict,
    summary="Add preferences",
    description="Add or update preferences for an entity (UI, language, format, etc.)"
)
async def add_preferences(
    entity_id: str,
    request: PreferenceCreate,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Add preferences for an entity."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        added = []
        for key, value in request.preferences.items():
            # Determine category
            if key.startswith('ui_'):
                category = 'ui'
            elif key == 'language':
                category = 'language'
            elif key.startswith('response_'):
                category = 'response'
            else:
                category = 'general'
            
            pref_id = await manager.add_preference(
                entity_id=entity_id,
                category=category,
                key=key,
                value=str(value),
                importance=8.0,  # High importance for preferences
            )
            added.append(pref_id)
        
        await db.commit()
        
        return {
            "entity_id": entity_id,
            "added": len(added),
            "preference_ids": added,
        }
    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to add preferences: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/preferences/{entity_id}",
    response_model=PreferenceResponse,
    summary="Get preferences",
    description="Get all preferences for an entity"
)
async def get_preferences(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    category: Optional[str] = Query(None, description="Filter by category"),
    db: AsyncSession = Depends(get_db),
):
    """Get preferences for an entity."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        preferences = await manager.get_preferences(
            entity_id=entity_id,
            category=category,
        )
        
        return PreferenceResponse(
            entity_id=entity_id,
            preferences=preferences,
        )
    except Exception as e:
        logger.error(f"Failed to get preferences: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put(
    "/preferences/{entity_id}/{pref_id}",
    summary="Update preference",
    description="Update a specific preference"
)
async def update_preference(
    entity_id: str,
    pref_id: int,
    value: str,
    importance: float = 8.0,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Update a preference."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        updated = await manager.update_preference(
            pref_id=pref_id,
            value=value,
            importance=importance,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Preference not found")
        
        await db.commit()
        
        return {"success": True, "pref_id": pref_id}
    except HTTPException:
        await db.rollback()
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to update preference: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete(
    "/preferences/{entity_id}/{pref_id}",
    summary="Delete preference",
    description="Delete a specific preference"
)
async def delete_preference(
    entity_id: str,
    pref_id: int,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Delete a preference."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        deleted = await manager.delete_preference(pref_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Preference not found")
        await db.commit()
        
        return {"success": True, "deleted": pref_id}
    except HTTPException:
        await db.rollback()
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to delete preference: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# ATTRIBUTE ENDPOINTS (Phase 2)
# =============================================================================

class AttributeCreate(BaseModel):
    """Schema for creating attributes."""
    attributes: dict = Field(..., description="Dict of attributes {key: value}")


class AttributeResponse(BaseModel):
    """Schema for attribute response."""
    entity_id: str
    attributes: dict


@router.post(
    "/attributes/{entity_id}",
    response_model=dict,
    summary="Add attributes",
    description="Add or update attributes for an entity (role, skills, location, etc.)"
)
async def add_attributes(
    entity_id: str,
    request: AttributeCreate,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Add attributes for an entity."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        added = []
        for key, value in request.attributes.items():
            # Determine category
            if key in ['role', 'job_title', 'position']:
                category = 'role'
            elif key in ['skill', 'expertise', 'programming_language']:
                category = 'skill'
            elif key in ['location', 'city', 'country']:
                category = 'location'
            else:
                category = 'general'
            
            attr_id = await manager.add_attribute(
                entity_id=entity_id,
                category=category,
                key=key,
                value=str(value),
                importance=7.0,  # Medium-high importance for attributes
            )
            added.append(attr_id)
        
        await db.commit()
        
        return {
            "entity_id": entity_id,
            "added": len(added),
            "attribute_ids": added,
        }
    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to add attributes: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/attributes/{entity_id}",
    response_model=AttributeResponse,
    summary="Get attributes",
    description="Get all attributes for an entity"
)
async def get_attributes(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    category: Optional[str] = Query(None, description="Filter by category"),
    db: AsyncSession = Depends(get_db),
):
    """Get attributes for an entity."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        attributes = await manager.get_attributes(
            entity_id=entity_id,
            category=category,
        )
        
        return AttributeResponse(
            entity_id=entity_id,
            attributes=attributes,
        )
    except Exception as e:
        logger.error(f"Failed to get attributes: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put(
    "/attributes/{entity_id}/{attr_id}",
    summary="Update attribute",
    description="Update a specific attribute"
)
async def update_attribute(
    entity_id: str,
    attr_id: int,
    value: str,
    importance: float = 7.0,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Update an attribute."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        updated = await manager.update_attribute(
            attr_id=attr_id,
            value=value,
            importance=importance,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Attribute not found")
        
        await db.commit()
        
        return {"success": True, "attr_id": attr_id}
    except HTTPException:
        await db.rollback()
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to update attribute: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete(
    "/attributes/{entity_id}/{attr_id}",
    summary="Delete attribute",
    description="Delete a specific attribute"
)
async def delete_attribute(
    entity_id: str,
    attr_id: int,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Delete an attribute."""
    try:
        config = MemoriConfig(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        manager = MemoriManager(db, config)
        
        deleted = await manager.delete_attribute(attr_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Attribute not found")
        await db.commit()
        
        return {"success": True, "deleted": attr_id}
    except HTTPException:
        await db.rollback()
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to delete attribute: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# ANALYTICS ENDPOINTS (Phase 4)
# =============================================================================

class HealthScoreResponse(BaseModel):
    """Schema for health score response."""
    entity_id: str
    health_score: float
    status: str
    breakdown: Optional[dict] = None
    recommendations: Optional[list] = None
    message: Optional[str] = None


class UsageAnalyticsResponse(BaseModel):
    """Schema for usage analytics response."""
    entity_id: str
    period_days: Optional[int] = None
    facts: Optional[dict] = None
    preferences: Optional[dict] = None
    attributes: Optional[dict] = None
    summary: Optional[dict] = None
    message: Optional[str] = None


@router.get(
    "/analytics/health/{entity_id}",
    response_model=HealthScoreResponse,
    summary="Get memory health score",
    description="Calculate comprehensive health score for entity's memory"
)
async def get_health_score(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Get memory health score for an entity."""
    try:
        from app.services.memori.analytics_service import MemoriAnalytics
        
        analytics = MemoriAnalytics(db)
        health_data = await analytics.get_memory_health_score(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
        
        return HealthScoreResponse(**health_data)
    except Exception as e:
        logger.error(f"Failed to get health score: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/analytics/usage/{entity_id}",
    response_model=UsageAnalyticsResponse,
    summary="Get usage analytics",
    description="Get usage statistics for entity's memory over specified period"
)
async def get_usage_analytics(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    days: int = Query(default=30, ge=1, le=365, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db),
):
    """Get usage analytics for an entity."""
    try:
        from app.services.memori.analytics_service import MemoriAnalytics
        
        analytics = MemoriAnalytics(db)
        usage_data = await analytics.get_usage_analytics(
            entity_id=entity_id,
            days=days,
            workspace_id=workspace_id,
        )
        
        return UsageAnalyticsResponse(**usage_data)
    except Exception as e:
        logger.error(f"Failed to get usage analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/analytics/top-facts/{entity_id}",
    response_model=List[dict],
    summary="Get top facts",
    description="Get top facts for an entity sorted by importance, recency, or access"
)
async def get_top_facts(
    entity_id: str,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    limit: int = Query(default=10, ge=1, le=100, description="Number of facts to return"),
    sort_by: str = Query(default="importance", description="Sort by: importance, recent, accessed"),
    db: AsyncSession = Depends(get_db),
):
    """Get top facts for an entity."""
    try:
        from app.services.memori.analytics_service import MemoriAnalytics
        
        analytics = MemoriAnalytics(db)
        facts = await analytics.get_top_facts(
            entity_id=entity_id,
            limit=limit,
            sort_by=sort_by,
            workspace_id=workspace_id,
        )
        
        return facts
    except Exception as e:
        logger.error(f"Failed to get top facts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# MEMORY INTELLIGENCE LAYER - User Control API
# =============================================================================

@router.patch(
    "/facts/{fact_id}/importance",
    summary="Update fact importance score",
    description="Manually update the importance score of a specific fact (Memory Intelligence Layer)"
)
async def update_fact_importance(
    fact_id: int,
    importance_score: float = Query(..., ge=0.0, le=10.0, description="New importance score"),
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Update the importance score of a fact."""
    try:
        from app.db.models import MemoriEntity, MemoriEntityFact
        from sqlalchemy import select

        result = await db.execute(
            select(MemoriEntityFact, MemoriEntity.external_id)
            .join(MemoriEntity, MemoriEntityFact.entity_id == MemoriEntity.id)
            .where(
                MemoriEntityFact.id == fact_id,
                MemoriEntity.workspace_id == workspace_id,
            )
        )
        fact_row = result.one_or_none()
        
        if not fact_row:
            raise HTTPException(status_code=404, detail=f"Fact {fact_id} not found")
        updated_fact, external_entity_id = fact_row

        if updated_fact.is_pinned:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Unpin the fact before changing its importance",
            )

        updated_fact.importance_score = importance_score
        
        await db.commit()
        _queue_memory_cache_invalidation(str(external_entity_id), workspace_id)
        
        logger.info(f"Updated fact {fact_id} importance to {importance_score}")
        
        return {
            "success": True,
            "fact_id": fact_id,
            "importance_score": importance_score,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update fact importance: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/facts/{fact_id}/pin",
    summary="Pin or unpin a fact",
    description="Pin a fact (set importance to 10) or unpin (reset to 1) for Memory Intelligence"
)
async def pin_fact(
    fact_id: int,
    pinned: bool = Query(..., description="True to pin, False to unpin"),
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
):
    """Pin a fact and restore its previous importance when unpinned."""
    try:
        from app.db.models import MemoriEntity, MemoriEntityFact
        from sqlalchemy import select
        
        result = await db.execute(
            select(MemoriEntityFact, MemoriEntity.external_id)
            .join(MemoriEntity, MemoriEntityFact.entity_id == MemoriEntity.id)
            .where(
                MemoriEntityFact.id == fact_id,
                MemoriEntity.workspace_id == workspace_id,
            )
        )
        fact_row = result.one_or_none()
        
        if not fact_row:
            raise HTTPException(status_code=404, detail=f"Fact {fact_id} not found")
        updated_fact, external_entity_id = fact_row

        if pinned and not updated_fact.is_pinned:
            updated_fact.importance_before_pin = updated_fact.importance_score
            updated_fact.importance_score = 10.0
            updated_fact.is_pinned = True
        elif not pinned and updated_fact.is_pinned:
            updated_fact.importance_score = (
                updated_fact.importance_before_pin
                if updated_fact.importance_before_pin is not None
                else 1.0
            )
            updated_fact.importance_before_pin = None
            updated_fact.is_pinned = False

        new_importance = updated_fact.importance_score
        
        await db.commit()
        _queue_memory_cache_invalidation(str(external_entity_id), workspace_id)
        
        action = "pinned" if pinned else "unpinned"
        logger.info(f"Fact {fact_id} {action} (importance: {new_importance})")
        
        return {
            "success": True,
            "fact_id": fact_id,
            "pinned": updated_fact.is_pinned,
            "importance_score": new_importance,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to pin fact: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
