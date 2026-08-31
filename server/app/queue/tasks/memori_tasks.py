"""
Memori extraction background tasks.

This module contains Celery tasks for extracting facts, preferences, and attributes
from conversations in the background (non-blocking).
"""
import asyncio
from datetime import datetime, timezone
from uuid import UUID
from celery import shared_task
from celery.utils.log import get_task_logger
from sqlalchemy import select

logger = get_task_logger(__name__)


def _async_database_url() -> str:
    """Return the async SQLAlchemy URL used by isolated worker tasks."""
    from app.core.config import settings

    db_url = settings.database_url
    if "asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    return db_url


async def _run_with_isolated_session(callback):
    """Run one callback with an engine owned by the current worker event loop."""
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

    engine = create_async_engine(_async_database_url(), echo=False, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with session_factory() as session:
            return await callback(session)
    finally:
        await engine.dispose()


@shared_task(
    bind=True,
    name="app.queue.tasks.memori_tasks.create_rolling_summary",
    queue="default",
    max_retries=2,
    default_retry_delay=30,
)
def create_rolling_summary_task(self, conversation_id: str):
    """Create a rolling summary outside the request event loop."""
    try:
        async def run(session):
            from app.services.conversation.rolling_summary_service import RollingSummaryService

            return await RollingSummaryService(session).create_new_version(
                conversation_id=UUID(conversation_id),
            )

        return asyncio.run(_run_with_isolated_session(run))
    except Exception as exc:
        logger.exception("Rolling summary failed for conversation %s", conversation_id)
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.queue.tasks.memori_tasks.auto_title_conversation",
    queue="default",
    max_retries=2,
    default_retry_delay=20,
)
def auto_title_conversation_task(self, conversation_id: str):
    """Generate an idempotent conversation title outside the request loop."""
    try:
        async def run(session):
            from app.services.conversation.conversation_service import ConversationService

            return await ConversationService(session).auto_title_conversation(
                UUID(conversation_id),
            )

        return asyncio.run(_run_with_isolated_session(run))
    except Exception as exc:
        logger.exception("Auto-title failed for conversation %s", conversation_id)
        raise self.retry(exc=exc)


def queue_memori_fact_enrichment(
    *,
    fact_ids: list[int],
    entity_id: str,
    workspace_id: str,
    conversation_id: str | None = None,
    countdown: int = 1,
) -> bool:
    """Publish enrichment without turning a committed write into an API error."""
    if not fact_ids:
        return False
    try:
        enrich_memori_facts_task.apply_async(
            kwargs={
                "fact_ids": fact_ids,
                "entity_id": entity_id,
                "workspace_id": workspace_id,
                "conversation_id": conversation_id,
            },
            countdown=countdown,
        )
        return True
    except Exception:
        logger.exception(
            "Could not publish memory enrichment for facts %s; facts remain persisted",
            fact_ids,
        )
        return False


async def _invalidate_user_memory_caches(
    session,
    *,
    workspace_id: str,
    entity_id: str,
    conversation_id: str | None = None,
) -> int:
    """Invalidate every conversation cache affected by user-scoped memories."""
    import redis.asyncio as redis

    from app.core.config import settings
    from app.db.models import Conversation
    from app.services.conversation.memory_cache import MemoryCacheManager

    conversation_ids: set[UUID] = set()
    if conversation_id:
        conversation_ids.add(UUID(conversation_id))

    try:
        user_id = UUID(entity_id)
    except (TypeError, ValueError):
        user_id = None

    if user_id:
        result = await session.execute(
            select(Conversation.id).where(
                Conversation.workspace_id == UUID(workspace_id),
                Conversation.created_by == user_id,
            )
        )
        conversation_ids.update(result.scalars().all())

    if not conversation_ids:
        return 0

    redis_client = redis.from_url(settings.redis_url)
    try:
        cache = MemoryCacheManager(redis_client)
        await asyncio.gather(
            *(cache.invalidate_conversation(item) for item in conversation_ids)
        )
    finally:
        await redis_client.aclose()
    return len(conversation_ids)


@shared_task(
    name="app.queue.tasks.memori_tasks.invalidate_memori_cache",
    queue="default",
)
def invalidate_memori_cache_task(entity_id: str, workspace_id: str) -> int:
    """Invalidate user memory caches after a mutation that needs no enrichment."""
    return asyncio.run(
        _invalidate_memori_cache_async(
            entity_id=entity_id,
            workspace_id=workspace_id,
        )
    )


async def _invalidate_memori_cache_async(*, entity_id: str, workspace_id: str) -> int:
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

    from app.core.config import settings

    db_url = settings.database_url
    if "asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(db_url, echo=False, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with session_factory() as session:
            return await _invalidate_user_memory_caches(
                session,
                workspace_id=workspace_id,
                entity_id=entity_id,
            )
    finally:
        await engine.dispose()


@shared_task(
    bind=True,
    name="app.queue.tasks.memori_tasks.enrich_memori_facts",
    queue="default",
    max_retries=3,
    default_retry_delay=20,
    retry_backoff=True,
    retry_jitter=True,
)
def enrich_memori_facts_task(
    self,
    fact_ids: list[int],
    entity_id: str,
    workspace_id: str,
    conversation_id: str | None = None,
):
    """Build embeddings and graph relationships after facts are persisted."""
    try:
        return asyncio.run(
            _enrich_memori_facts_async(
                fact_ids=fact_ids,
                entity_id=entity_id,
                workspace_id=workspace_id,
                conversation_id=conversation_id,
            )
        )
    except Exception as exc:
        logger.exception("Memory enrichment failed for facts %s", fact_ids)
        raise self.retry(exc=exc)


async def _enrich_memori_facts_async(
    fact_ids: list[int],
    entity_id: str,
    workspace_id: str,
    conversation_id: str | None,
):
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

    from app.core.config import settings
    from app.db.models import MemoriEntityFact, User
    from app.services.memori.extraction import embed_texts_sync, format_embedding_for_db
    from app.services.memori.manager_service import MemoriManager
    from app.services.memori.models import MemoriConfig, SemanticTriple

    if not fact_ids:
        return {"status": "skipped", "count": 0}

    db_url = settings.database_url
    if "asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(db_url, echo=False, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    try:
        async with session_factory() as session:
            result = await session.execute(
                select(MemoriEntityFact).where(MemoriEntityFact.id.in_(fact_ids))
            )
            facts = list(result.scalars().all())
            if not facts:
                return {"status": "skipped", "count": 0}

            texts = [fact.content for fact in facts]
            embeddings = await asyncio.to_thread(embed_texts_sync, texts)
            if len(embeddings) != len(facts):
                raise RuntimeError("Embedding result count does not match memory fact count")
            for fact, embedding in zip(facts, embeddings):
                fact.content_embedding = format_embedding_for_db(embedding)

            manager = MemoriManager(
                session,
                MemoriConfig(entity_id=entity_id, workspace_id=UUID(workspace_id)),
            )
            user_result = await session.execute(select(User).where(User.id == UUID(entity_id)))
            user = user_result.scalar_one_or_none()
            cloudcode_token = None
            if user:
                from app.api.v1.cloudcode import _visible_cloudcode_accounts
                from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
                    current_cloudcode_account_ids,
                    get_cloudcode_manager,
                )

                visible_accounts, _, _ = await _visible_cloudcode_accounts(
                    get_cloudcode_manager().list_accounts(),
                    user,
                    session,
                )
                cloudcode_token = current_cloudcode_account_ids.set(
                    frozenset(account.id for account in visible_accounts)
                )
            try:
                triples = await manager._extract_triples_from_facts(texts, entity_id)
            finally:
                if cloudcode_token is not None:
                    current_cloudcode_account_ids.reset(cloudcode_token)
            if not triples and facts[0].memory_type == "study":
                triples = [
                    SemanticTriple(
                        subject_name="user",
                        subject_type="person",
                        predicate="studies",
                        object_name=text[:120],
                        object_type="concept",
                        confidence=0.6,
                        memory_type="study",
                        source_type=facts[0].source_type,
                    )
                    for text in texts
                    if text.strip()
                ]
            if triples:
                await manager.add_semantic_triples(
                    entity_id=entity_id,
                    triples=triples,
                    conversation_id=UUID(conversation_id) if conversation_id else None,
                    memory_type=facts[0].memory_type,
                    source_type=facts[0].source_type,
                )
            await session.commit()
            invalidated_count = await _invalidate_user_memory_caches(
                session,
                workspace_id=workspace_id,
                entity_id=entity_id,
                conversation_id=conversation_id,
            )
            logger.info(
                "Memory enrichment completed for %s facts; invalidated %s conversations at %s",
                len(facts),
                invalidated_count,
                datetime.now(timezone.utc).isoformat(),
            )
            return {"status": "done", "count": len(facts)}
    finally:
        await engine.dispose()


@shared_task(
    bind=True,
    name="app.queue.tasks.memori_tasks.extract_memori_facts",
    queue="default",
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
)
def extract_memori_facts_task(
    self,
    conversation_id: str,
    workspace_id: str,
    user_id: str,
):
    """
    Background task to extract Memori facts from conversation.
    
    This task:
    1. Gets recent messages from conversation
    2. Extracts facts, preferences, attributes using LLM
    3. Stores results to database
    
    Runs asynchronously after chat response is sent to user.
    
    Args:
        conversation_id: UUID string of conversation
        workspace_id: UUID string of workspace
        user_id: UUID string of user
    """
    from app.core.config import settings
    from app.db.models import Message, Conversation
    
    logger.info(f"Starting Memori extraction for conversation {conversation_id}")
    
    db_url = settings.database_url
    if "asyncpg" in db_url:
        db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
    
    # Run async extraction in sync context
    try:
        asyncio.run(_extract_memori_async(
            conversation_id=conversation_id,
            workspace_id=workspace_id,
            user_id=user_id,
            db_url=db_url,
        ))
        logger.info(f"Memori extraction completed for conversation {conversation_id}")
    except Exception as exc:
        logger.error(f"Memori extraction failed for conversation {conversation_id}: {exc}")
        # Retry with exponential backoff
        raise self.retry(exc=exc)


async def _extract_memori_async(
    conversation_id: str,
    workspace_id: str,
    user_id: str,
    db_url: str,
):
    """
    Async helper function to extract Memori facts.
    
    This is called by the Celery task in an asyncio.run() context.
    """
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
    from sqlalchemy import select
    from app.core.config import settings
    from app.db.models import Message, Conversation
    from app.services.memori import MemoriManager, MemoriConfig
    # Removed AugmentationPipeline and FactExtractor imports -> using MemoriManager directly
    
    # Convert to async URL
    if "postgresql://" in db_url and "asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    
    # Create async engine and session
    async_engine = create_async_engine(db_url, echo=False)
    AsyncSessionLocal = async_sessionmaker(
        bind=async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    
    async with AsyncSessionLocal() as session:
        try:
            # Get conversation messages
            query = (
                select(Message)
                .where(Message.conversation_id == UUID(conversation_id))
                .order_by(Message.created_at.desc())
                .limit(10)
            )
            result = await session.execute(query)
            messages = list(reversed(result.scalars().all()))
            
            if len(messages) < 2:
                logger.debug(f"Not enough messages ({len(messages)}) for extraction")
                return
            
            # Build message list for extraction (last 6 messages max)
            recent_messages = [
                {"role": m.role, "content": m.content}
                for m in messages[-6:]
            ]
            
            logger.debug(f"Extracting from {len(recent_messages)} messages")
            
            # Setup Memori manager
            memori_config = MemoriConfig.from_conversation(
                conversation_id=UUID(conversation_id),
                workspace_id=UUID(workspace_id),
                user_id=UUID(user_id),
            )
            memori_manager = MemoriManager(session, memori_config)
            
            # Use MemoriManager to extract facts (Better Prompt & JSON output)
            # This replaces AugmentationPipeline which used a weaker prompt
            memories = await memori_manager.extract_facts_from_messages(
                messages=recent_messages,
                entity_id=user_id,
                conversation_id=UUID(conversation_id),
            )
            
            # Access extracted data
            facts_count = len(memories.entity.facts) if memories.entity.facts else 0
            triples_count = len(memories.entity.semantic_triples) if memories.entity.semantic_triples else 0
            
            logger.info(
                f"Extracted {facts_count} facts and {triples_count} triples "
                f"for conversation {conversation_id}"
            )
            
            # Note: extract_facts_from_messages ALREADY saves facts and triples to DB
            # We don't need to manually call add_facts here.
            
            await session.commit()
            await _invalidate_user_memory_caches(
                session,
                workspace_id=workspace_id,
                entity_id=user_id,
                conversation_id=conversation_id,
            )

        except Exception as e:
            logger.error(f"Extraction error: {e}")
            await session.rollback()
            raise
        finally:
            await async_engine.dispose()


def _determine_preference_category(key: str) -> str:
    """Determine preference category from key."""
    if key.startswith('ui_'):
        return 'ui'
    elif key == 'language':
        return 'language'
    elif key.startswith('response_'):
        return 'response'
    return 'general'


def _determine_attribute_category(key: str) -> str:
    """Determine attribute category from key."""
    if key in ['role', 'job_title', 'position']:
        return 'role'
    elif key in ['skill', 'expertise', 'programming_language']:
        return 'skill'
    elif key in ['location', 'city', 'country']:
        return 'location'
    return 'general'
