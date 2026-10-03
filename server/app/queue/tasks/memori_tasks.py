"""
Memori extraction background tasks.

This module contains Celery tasks for extracting facts, preferences, and attributes
from conversations in the background (non-blocking).
"""
import asyncio
import hashlib
from datetime import datetime, timezone
from uuid import UUID
from celery import shared_task
from celery.utils.log import get_task_logger
from sqlalchemy import select, update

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
    queue="memori",
    max_retries=2,
    default_retry_delay=30,
)
def create_rolling_summary_task(self, conversation_id: str, user_id: str | None = None):
    """Create a rolling summary outside the request event loop."""
    try:
        async def run(session):
            from app.db.models import Conversation, User
            from app.services.conversation.rolling_summary_service import RollingSummaryService
            from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope

            conversation_uuid = UUID(conversation_id)
            conversation = await session.get(Conversation, conversation_uuid)
            scoped_user_id = UUID(user_id) if user_id else (
                conversation.created_by if conversation else None
            )
            user = await session.get(User, scoped_user_id) if scoped_user_id else None
            if not user:
                logger.warning(
                    "Skipping rolling summary without conversation owner scope: %s",
                    conversation_id,
                )
                return None
            async with user_ai_provider_scope(session, user):
                return await RollingSummaryService(session).create_new_version(
                    conversation_id=conversation_uuid,
                )

        return asyncio.run(_run_with_isolated_session(run))
    except Exception as exc:
        logger.exception("Rolling summary failed for conversation %s", conversation_id)
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.queue.tasks.memori_tasks.auto_title_conversation",
    queue="memori",
    max_retries=2,
    default_retry_delay=20,
)
def auto_title_conversation_task(self, conversation_id: str, user_id: str | None = None):
    """Generate an idempotent conversation title outside the request loop."""
    try:
        async def run(session):
            from app.db.models import Conversation, User
            from app.services.conversation.conversation_service import ConversationService
            from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope

            conversation_uuid = UUID(conversation_id)
            conversation = await session.get(Conversation, conversation_uuid)
            scoped_user_id = UUID(user_id) if user_id else (
                conversation.created_by if conversation else None
            )
            user = await session.get(User, scoped_user_id) if scoped_user_id else None
            if not user:
                logger.warning(
                    "Skipping auto-title without conversation owner scope: %s",
                    conversation_id,
                )
                return None
            async with user_ai_provider_scope(session, user):
                return await ConversationService(session).auto_title_conversation(
                    conversation_uuid,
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
    from app.db.models import Conversation, Message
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
            select(Conversation.id)
            .outerjoin(Message, Message.conversation_id == Conversation.id)
            .where(
                Conversation.workspace_id == UUID(workspace_id),
                (
                    (Conversation.created_by == user_id)
                    | (Message.created_by == user_id)
                ),
            )
            .distinct()
        )
        conversation_ids.update(result.scalars().all())

    if not conversation_ids:
        return 0

    redis_client = redis.from_url(settings.cache_redis_url or settings.redis_url)
    try:
        cache = MemoryCacheManager(redis_client)
        await asyncio.gather(
            *(
                cache.invalidate_conversation(item, user_id=user_id)
                for item in conversation_ids
            )
        )
    finally:
        await redis_client.aclose()
    return len(conversation_ids)


@shared_task(
    name="app.queue.tasks.memori_tasks.invalidate_memori_cache",
    queue="memori",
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
    queue="memori",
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
            existing_fact_ids: list[int] = []
            for fact, embedding in zip(facts, embeddings):
                update_result = await session.execute(
                    update(MemoriEntityFact)
                    .where(MemoriEntityFact.id == fact.id)
                    .values(content_embedding=format_embedding_for_db(embedding))
                    .execution_options(synchronize_session=False)
                )
                if update_result.rowcount:
                    existing_fact_ids.append(fact.id)
            if not existing_fact_ids:
                await session.rollback()
                return {"status": "skipped", "count": 0}

            refreshed_result = await session.execute(
                select(MemoriEntityFact).where(MemoriEntityFact.id.in_(existing_fact_ids))
            )
            facts = list(refreshed_result.scalars().all())

            manager = MemoriManager(
                session,
                MemoriConfig(entity_id=entity_id, workspace_id=UUID(workspace_id)),
            )
            user_result = await session.execute(select(User).where(User.id == UUID(entity_id)))
            user = user_result.scalar_one_or_none()
            if not user:
                await session.rollback()
                logger.warning("Skipping memory enrichment for missing user %s", entity_id)
                return {"status": "skipped", "count": 0}
            from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope

            async with user_ai_provider_scope(session, user):
                for fact in facts:
                    triples = await manager._extract_triples_from_facts([fact.content], entity_id)
                    if not triples:
                        triples = [SemanticTriple(
                            subject_name="user",
                            subject_type="person",
                            predicate=(
                                "studies" if fact.memory_type == "study" else "related_to"
                            ),
                            object_name=fact.content[:120],
                            object_type="concept",
                            confidence=0.6,
                            memory_type=fact.memory_type,
                            source_type=fact.source_type,
                        )]
                    if triples:
                        await manager.add_semantic_triples(
                            entity_id=entity_id,
                            triples=triples,
                            conversation_id=fact.conversation_id,
                            memory_type=fact.memory_type,
                            source_type=fact.source_type,
                            source_fact_id=fact.id,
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
    queue="memori",
    max_retries=3,
    default_retry_delay=60,
)
def extract_memori_facts_task(
    self,
    conversation_id: str,
    workspace_id: str,
    user_id: str,
    trigger_message_id: str | None = None,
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
            trigger_message_id=trigger_message_id,
        ))
        logger.info(f"Memori extraction completed for conversation {conversation_id}")
    except Exception as exc:
        logger.error(f"Memori extraction failed for conversation {conversation_id}: {exc}")
        countdown = min(300, 60 * (2 ** self.request.retries))
        raise self.retry(exc=exc, countdown=countdown)


async def _extract_memori_async(
    conversation_id: str,
    workspace_id: str,
    user_id: str,
    db_url: str,
    trigger_message_id: str | None = None,
):
    """
    Async helper function to extract Memori facts.
    
    This is called by the Celery task in an asyncio.run() context.
    """
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
    from sqlalchemy import func, select
    from app.db.models import Conversation, Message, User, WorkspaceUser
    from app.services.memori import MemoriManager, MemoriConfig
    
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
            conversation_uuid = UUID(conversation_id)
            workspace_uuid = UUID(workspace_id)
            user_uuid = UUID(user_id)
            conversation = await session.get(Conversation, conversation_uuid)
            if not conversation or conversation.workspace_id != workspace_uuid:
                logger.warning("Skipping memory extraction outside conversation workspace")
                return
            membership = await session.scalar(
                select(WorkspaceUser).where(
                    WorkspaceUser.workspace_id == workspace_uuid,
                    WorkspaceUser.user_id == user_uuid,
                )
            )
            if not membership:
                logger.warning("Skipping memory extraction for non-member user %s", user_id)
                return

            trigger_message = None
            if trigger_message_id:
                trigger_message = await session.scalar(
                    select(Message)
                    .where(
                        Message.id == UUID(trigger_message_id),
                        Message.conversation_id == conversation_uuid,
                        Message.created_by == user_uuid,
                    )
                )
                if not trigger_message:
                    logger.warning("Skipping memory extraction for invalid trigger message")
                    return

            # A shared conversation may contain turns authored on behalf of
            # several members. Personal memory extraction is strictly scoped
            # to the authenticated sender that triggered this task.
            query = (
                select(Message)
                .where(
                    Message.conversation_id == conversation_uuid,
                    Message.created_by == user_uuid,
                )
                .order_by(Message.created_at.desc())
                .limit(30)
            )
            result = await session.execute(query)
            messages = []
            for message in reversed(result.scalars().all()):
                metadata = message.message_metadata if isinstance(message.message_metadata, dict) else {}
                quality = metadata.get("quality") if isinstance(metadata.get("quality"), dict) else {}
                if (
                    metadata.get("edit_staged")
                    or metadata.get("input_blocked")
                    or quality.get("input_blocked")
                    or metadata.get("status") in {"error", "cancelled"}
                ):
                    continue
                messages.append(message)
            
            if len(messages) < 2:
                logger.debug(f"Not enough messages ({len(messages)}) for extraction")
                return
            
            # Redact direct identifiers before any provider sees the window.
            # Fail closed if the safety service cannot process the content.
            from app.services.quality.safety_checker import SafetyChecker

            checker = SafetyChecker()
            recent_messages = []
            try:
                for message in messages[-6:]:
                    content = message.content or ""
                    pii_result = checker.check_pii(content, redact=True)
                    if pii_result.has_pii:
                        if not pii_result.redacted_text:
                            logger.warning("Skipping memory extraction after incomplete PII redaction")
                            return
                        content = pii_result.redacted_text
                    recent_messages.append({"role": message.role, "content": content})
            except Exception:
                logger.exception("Skipping memory extraction because PII redaction failed")
                return

            extraction_hash = hashlib.sha256(
                "\n".join(
                    f"{message.id}:{payload['role']}:{payload['content']}"
                    for message, payload in zip(messages[-6:], recent_messages)
                ).encode("utf-8")
            ).hexdigest()

            # Serialize equal windows and check a durable marker. This prevents
            # retries or closely spaced turns from paying for the same LLM work.
            advisory_key = int(extraction_hash[:16], 16)
            if advisory_key >= 2**63:
                advisory_key -= 2**64
            lock_acquired = await session.scalar(
                select(func.pg_try_advisory_xact_lock(advisory_key))
            )
            if not lock_acquired:
                logger.info("Memory extraction window %s is already running", extraction_hash[:12])
                return
            already_processed = await session.scalar(
                select(Message.id)
                .where(
                    Message.conversation_id == conversation_uuid,
                    Message.created_by == user_uuid,
                    Message.message_metadata["memory_extraction_hash"].astext == extraction_hash,
                )
                .limit(1)
            )
            if already_processed:
                logger.info("Skipping duplicate memory extraction window %s", extraction_hash[:12])
                return
            
            logger.debug(f"Extracting from {len(recent_messages)} messages")
            
            # Setup Memori manager
            memori_config = MemoriConfig.from_conversation(
                conversation_id=conversation_uuid,
                workspace_id=workspace_uuid,
                user_id=user_uuid,
            )
            memori_manager = MemoriManager(session, memori_config)

            user = await session.get(User, user_uuid)
            if not user:
                logger.warning("Skipping memory extraction for missing user %s", user_id)
                return
            from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope
            
            # Use MemoriManager to extract facts (Better Prompt & JSON output)
            # This replaces AugmentationPipeline which used a weaker prompt
            async with user_ai_provider_scope(session, user):
                memories = await memori_manager.extract_facts_from_messages(
                    messages=recent_messages,
                    entity_id=user_id,
                    conversation_id=conversation_uuid,
                    persist=False,
                )
            
            # Access extracted data
            facts_count = len(memories.entity.facts) if memories.entity.facts else 0
            from app.services.memori.pending_fact_service import PendingFactService

            candidate_ids = await PendingFactService(session).create_candidates(
                entity_id=user_id,
                workspace_id=workspace_uuid,
                conversation_id=conversation_uuid,
                facts=(
                    memories.entity.fact_localizations
                    if memories.entity.fact_localizations
                    else memories.entity.facts or []
                ),
            )
            
            logger.info(
                f"Extracted {facts_count} facts and staged {len(candidate_ids)} candidates "
                f"for conversation {conversation_id}; no memory is active before approval"
            )
            
            if trigger_message:
                trigger_metadata = dict(trigger_message.message_metadata or {})
                trigger_metadata["memory_extraction_hash"] = extraction_hash
                trigger_metadata["memory_extracted_at"] = datetime.now(timezone.utc).isoformat()
                trigger_message.message_metadata = trigger_metadata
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
