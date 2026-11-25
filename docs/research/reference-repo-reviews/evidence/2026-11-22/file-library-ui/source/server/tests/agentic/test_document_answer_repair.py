"""Bounded file-draft retry with the unchanged model, evidence and review gate."""
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import ExecutionContext, RunBudget
from app.services.conversation import document_answer_repair as module
from app.services.conversation.evidence_policy import publish_answer
from tests.agentic.test_evidence_policy import source, reviewed


@pytest.mark.asyncio
@pytest.mark.parametrize('outcome', ['supported', 'unverified', 'timeout', 'model_mismatch', 'capacity', 'unsafe'])
async def test_document_retry_is_bounded_and_never_publishes_unreviewed_content(monkeypatch, outcome):
    evidence = [source()]
    draft = 'The total is 50 dollars [1].\nThe signer is Alice [1].'
    original = publish_answer(question='According to the invoice', draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ['supported', 'insufficient']))
    candidate = publish_answer(question='According to the invoice', draft='The total is 50 dollars [1].',
        evidence=evidence, verification=reviewed('The total is 50 dollars [1].', evidence, ['supported']))
    runtime = AsyncMock()
    runtime.completion.return_value = ('# Invoice\n\nThe total is 50 dollars [1].', 'fixture', 'fixture-model')
    if outcome == 'timeout': runtime.completion.side_effect = TimeoutError
    if outcome == 'model_mismatch': runtime.completion.return_value = ('Unreviewed', 'fixture', 'wrong-model')
    if outcome == 'unsafe': runtime.completion.return_value = ('api_key=abcdefghijklmnopqrstuv', 'fixture', 'fixture-model')
    review = AsyncMock(return_value=(candidate if outcome == 'supported' else original, None, {}))
    monkeypatch.setattr(module, 'review_answer', review)
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), conversation_id=uuid4(),
        document_ids=[evidence[0].document_id], model_requested='fixture-model')
    budget = BudgetTracker(RunBudget(max_steps=3 if outcome == 'capacity' else 4))
    if outcome == 'capacity':
        budget.consume_step(); budget.consume_step()
    values = dict(question='Create invoice.docx', draft=draft, published=original, evidence=evidence,
        context=context, budget=budget, runtime=runtime)
    if outcome == 'model_mismatch':
        with pytest.raises(ValueError, match='AGENT_MODEL_MISMATCH'): await module.repair_document_answer(**values)
        review.assert_not_awaited(); return
    result, status = await module.repair_document_answer(**values)
    assert result is (candidate if outcome == 'supported' else original)
    assert runtime.completion.await_count <= 1 and review.await_count <= 1
    if outcome == 'capacity': runtime.completion.assert_not_awaited()
    if review.await_count:
        assert review.await_args.kwargs['context'] is context and review.await_args.kwargs['evidence'] is evidence
    assert 'Alice' not in result.content
    assert status['status'] in {'accepted', 'not_verified', 'capacity', 'unsafe'}
