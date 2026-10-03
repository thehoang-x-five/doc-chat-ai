from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from app.api.v1.study import _deck_response


def _deck(cards: list[dict]) -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid4(),
        workspace_id=uuid4(),
        created_by=uuid4(),
        title="Legacy deck",
        source_mode="manual",
        document_ids=[],
        cards_json=cards,
        source_chunks_json=[],
        meta_json={},
        created_at=now,
        updated_at=now,
    )


def test_deck_response_omits_only_irrecoverable_legacy_cards() -> None:
    response = _deck_response(
        _deck(
            [
                {"id": "broken", "front": "Learning rate"},
                {"id": "valid", "front": "Epoch", "back": "One pass through the data"},
            ]
        )
    )

    assert [card.id for card in response.cards] == ["valid"]
    assert response.cards[0].back == "One pass through the data"


def test_deck_response_maps_supported_legacy_card_aliases() -> None:
    response = _deck_response(
        _deck(
            [
                {
                    "question": "What is RAG?",
                    "answer": "Retrieval-augmented generation",
                    "sourceHint": "Lecture 1",
                    "status": "unexpected-old-status",
                }
            ]
        )
    )

    assert len(response.cards) == 1
    assert response.cards[0].id == "legacy-card-1"
    assert response.cards[0].front == "What is RAG?"
    assert response.cards[0].back == "Retrieval-augmented generation"
    assert response.cards[0].source == "Lecture 1"
    assert response.cards[0].status is None
