"""
Shared fixtures for integration tests.
Uses REAL DB (PostgreSQL) and REAL Redis — no mocks.
"""
import sys
import os
import pytest
import pytest_asyncio
from uuid import uuid4

# Keep transformers/sentence-transformers from importing TensorFlow during
# pytest collection. The local TF/protobuf pair can be incompatible on dev
# machines, while chat tests only need the PyTorch/sentence-transformers path.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ["DEBUG"] = "false"
os.environ["DATABASE_URL"] = (
    os.environ.get("TEST_DATABASE_URL")
    or os.environ.get("DATABASE_URL")
    or "postgresql+asyncpg://postgres:postgres@localhost:5432/thedocai"
)
os.environ["REDIS_URL"] = (
    os.environ.get("TEST_REDIS_URL")
    or os.environ.get("REDIS_URL")
    or "redis://localhost:6380/0"
)
os.environ["NEO4J_URI"] = (
    os.environ.get("TEST_NEO4J_URI")
    or os.environ.get("NEO4J_URI")
    or "bolt://localhost:7687"
)
os.environ["NEO4J_USERNAME"] = "neo4j"
os.environ["NEO4J_PASSWORD"] = "neo4jpassword"
os.environ["STORAGE_DIR"] = (
    os.environ.get("TEST_STORAGE_DIR")
    or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "storage"))
)

# Ensure server is on sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.db.session import AsyncSessionLocal, async_engine
from app.core.config import settings


@pytest_asyncio.fixture(autouse=True)
async def cleanup_async_singletons():
    """Drain shared resources before pytest closes each isolated test loop."""
    yield

    from app.services.core.rag.service import RAGService
    from app.services.infrastructure.redis_manager import RedisManager
    from app.services.search.hybrid_retriever_service import HybridRetriever

    await HybridRetriever.drain_background_graph_tasks(timeout=5.0)
    await RAGService.shutdown()
    await RedisManager.close()
    await async_engine.dispose()


@pytest_asyncio.fixture
async def db_session():
    """Real async DB session — auto-rollback after each test."""
    async with AsyncSessionLocal() as session:
        yield session
        # Rollback any uncommitted changes
        try:
            await session.rollback()
        except Exception:
            pass


@pytest_asyncio.fixture
async def redis_client():
    """Real Redis client."""
    from app.services.infrastructure.redis_manager import get_redis
    client = await get_redis()
    yield client


@pytest_asyncio.fixture
async def workspace_id(db_session):
    """Get or create a test workspace, return its UUID."""
    from sqlalchemy import text
    result = await db_session.execute(
        text("SELECT id FROM workspaces LIMIT 1")
    )
    row = result.fetchone()
    if row:
        return row[0]
    # Fallback
    return uuid4()


@pytest_asyncio.fixture
async def user_id(db_session):
    """Get first user for testing."""
    from sqlalchemy import text
    result = await db_session.execute(
        text("SELECT id FROM users LIMIT 1")
    )
    row = result.fetchone()
    if row:
        return row[0]
    return uuid4()


@pytest_asyncio.fixture
async def conversation_id(db_session, workspace_id, user_id):
    """Create a real test conversation, return its ID."""
    from app.services.conversation.conversation_service import ConversationService
    svc = ConversationService(db_session)
    conv = await svc.create_conversation(
        workspace_id=workspace_id,
        user_id=user_id,
        title="Test Conversation (auto-created)",
    )
    return conv.id


@pytest_asyncio.fixture
async def conversation_with_messages(db_session, conversation_id):
    """Conversation with a few test messages for history testing."""
    from app.services.conversation.conversation_service import ConversationService
    svc = ConversationService(db_session)
    await svc.add_user_message(conversation_id, "Xin chào, tôi là Hoàng")
    await svc.add_assistant_message(
        conversation_id=conversation_id,
        content="Chào Hoàng! Tôi có thể giúp gì cho bạn?",
        provider="test",
        model="test-model",
    )
    await svc.add_user_message(conversation_id, "Giúp tôi tìm tài liệu về AI")
    return conversation_id
