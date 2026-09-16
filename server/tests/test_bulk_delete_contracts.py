"""Contract tests for list bulk-delete operations."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.api.v1.chat import router as chat_router
from app.api.v1.memori import FactBulkDeleteRequest, router as memori_router
from app.api.v1.study import router as study_router
from app.schemas.chat import ConversationBulkDeleteRequest
from app.schemas.study import StudyResultBulkDeleteRequest
from app.services.conversation.conversation_service import ConversationService


def _post_paths(router) -> list[str]:
    return [route.path for route in router.routes if "POST" in (route.methods or set())]


def test_bulk_delete_routes_are_registered_before_dynamic_fact_route():
    assert "/chat/conversations/bulk-delete" in _post_paths(chat_router)
    assert "/study/results/bulk-delete" in _post_paths(study_router)
    memori_paths = _post_paths(memori_router)
    assert memori_paths.index("/memori/facts/bulk-delete") < memori_paths.index(
        "/memori/facts/{entity_id}"
    )


@pytest.mark.parametrize(
    "factory",
    [
        lambda count: ConversationBulkDeleteRequest(
            conversation_ids=[uuid4() for _ in range(count)]
        ),
        lambda count: FactBulkDeleteRequest(fact_ids=list(range(count))),
        lambda count: StudyResultBulkDeleteRequest(
            workspace_id=str(uuid4()),
            items=[{"kind": "artifact", "id": uuid4()} for _ in range(count)],
        ),
    ],
)
def test_bulk_delete_contract_requires_one_to_one_hundred_items(factory):
    with pytest.raises(ValidationError):
        factory(0)
    factory(100)
    with pytest.raises(ValidationError):
        factory(101)


@pytest.mark.asyncio
async def test_conversation_bulk_delete_uses_one_transaction_and_one_timestamp():
    conversation_ids = [uuid4(), uuid4()]
    conversations = [
        SimpleNamespace(id=conversation_id, deleted_at=None)
        for conversation_id in conversation_ids
    ]
    result = MagicMock()
    result.scalars.return_value.all.return_value = conversations
    session = MagicMock()
    session.execute = AsyncMock(return_value=result)
    session.commit = AsyncMock()
    session.delete = AsyncMock()

    deleted_ids = await ConversationService(session).delete_conversations(
        [conversation_ids[0], conversation_ids[0], conversation_ids[1]]
    )

    assert deleted_ids == conversation_ids
    assert conversations[0].deleted_at is not None
    assert conversations[0].deleted_at == conversations[1].deleted_at
    session.commit.assert_awaited_once()
    session.delete.assert_not_awaited()


@pytest.mark.asyncio
async def test_memory_bulk_delete_removes_graph_evidence_and_commits_once(monkeypatch):
    from app.api.v1 import memori as memori_api
    from app.services.memori import MemoriManager

    workspace_id = uuid4()
    user_id = uuid4()
    facts = [SimpleNamespace(id=11), SimpleNamespace(id=12)]
    result = MagicMock()
    result.all.return_value = [(facts[0], str(user_id)), (facts[1], str(user_id))]
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)
    db.delete = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    remove_evidence = AsyncMock(side_effect=[2, 1])
    monkeypatch.setattr(MemoriManager, "remove_graph_evidence_for_fact", remove_evidence)
    invalidate = MagicMock()
    monkeypatch.setattr(memori_api, "_queue_memory_cache_invalidation", invalidate)

    response = await memori_api.bulk_delete_facts(
        FactBulkDeleteRequest(fact_ids=[11, 12]),
        workspace_id=workspace_id,
        db=db,
        current_user=SimpleNamespace(id=user_id, role_global="USER"),
    )

    assert response == {
        "deleted_ids": [11, 12],
        "deleted_count": 2,
        "deleted_triples": 3,
    }
    assert db.delete.await_count == 2
    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()
    invalidate.assert_called_once_with(str(user_id), workspace_id)


@pytest.mark.asyncio
async def test_study_bulk_delete_handles_mixed_results_in_one_commit(monkeypatch):
    from app.api.v1 import study as study_api

    workspace_id = uuid4()
    user_id = uuid4()
    artifact_id = uuid4()
    quiz_id = uuid4()
    artifact = SimpleNamespace(id=artifact_id, meta_json={})
    quiz = SimpleNamespace(id=quiz_id)
    artifact_result = MagicMock()
    artifact_result.scalars.return_value.all.return_value = [artifact]
    quiz_result = MagicMock()
    quiz_result.scalars.return_value.all.return_value = [quiz]
    db = MagicMock()
    db.execute = AsyncMock(side_effect=[artifact_result, quiz_result])
    db.delete = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    monkeypatch.setattr(study_api, "resolve_workspace_id", AsyncMock(return_value=workspace_id))
    monkeypatch.setattr(study_api, "_ensure_workspace_access", AsyncMock())

    response = await study_api.bulk_delete_study_results(
        StudyResultBulkDeleteRequest(
            workspace_id=str(workspace_id),
            items=[
                {"kind": "artifact", "id": artifact_id},
                {"kind": "quiz", "id": quiz_id},
            ],
        ),
        db=db,
        current_user=SimpleNamespace(id=user_id),
    )

    assert response.deleted_count == 2
    assert response.deleted_ids == [f"artifact:{artifact_id}", f"quiz:{quiz_id}"]
    assert db.delete.await_count == 2
    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()
