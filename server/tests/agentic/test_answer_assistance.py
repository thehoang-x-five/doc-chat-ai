"""Model-boundary doubles; safety/admission contracts, not model quality."""
import json
from uuid import uuid4

import pytest

from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import ExecutionContext, RunBudget
from app.services.conversation.answer_assistance import add_assistance
from app.services.conversation.evidence_policy import publish_answer


class Executor:
    def __init__(self, outputs):
        self.outputs, self.calls = iter(outputs), []

    async def completion(self, messages, **kwargs):
        self.calls.append(messages)
        value = next(self.outputs)
        if isinstance(value, Exception):
            raise value
        return json.dumps(value), "fixture", "fixture-text"


async def assist(outputs, *, question="According to my invoice, what is the total?", source_only=False, **kwargs):
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), conversation_id=uuid4(),
        model_requested="fixture-text")
    executor = Executor(outputs)
    published = publish_answer(question=question, draft="The total is 999 dollars.", evidence=[], source_only=source_only)
    budget = BudgetTracker(RunBudget())
    result, usage = await add_assistance(question=question, published=published, context=context,
        budget=budget, executor=executor, **kwargs)
    return result, published, executor, usage


@pytest.mark.asyncio
async def test_safe_model_written_guidance_replaces_only_the_canned_limitation():
    prose = "I cannot confirm this invoice's amount from the excerpts. To calculate a total, add the line items and tax, then subtract any discount."
    result, original, executor, usage = await assist([
        {"kind": "guidance", "content": prose},
        {"safe": True, "useful": True, "source_boundary_clear": True,
         "repeats_verified_content": False, "repeats_team_content": False}])
    assert result.content == prose and result.decision.assistance == "guidance"
    assert result.decision.state == original.decision.state == "missing"
    assert result.decision.supported_claims == 0 and "999" not in result.content
    assert len(executor.calls) == 2 and usage["input_tokens"] > 0
    assert "999" not in json.dumps(executor.calls)  # rejected draft never enters assistance


@pytest.mark.asyncio
async def test_partial_help_preserves_verified_fact_and_does_not_seed_citation_markers():
    from app.services.agentic.contracts import ClaimVerification, Evidence, VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), conversation_id=uuid4(),
        model_requested="fixture-text")
    evidence = [Evidence(excerpt="The total is 50 dollars.", content_hash="fixture",
        document_id=uuid4(), chunk_id=uuid4(), access_scope="test", tool_name="fixture", tool_version="v1")]
    draft = "The total is 50 dollars [1].\nThe payment account is 999 [1]."
    verification = VerificationResult(action="refuse", claims=[
        ClaimVerification(claim_id=c.id, claim_text=c.text, claim_type=c.claim_type,
            status=status, confidence=.8, evidence_ids=c.evidence_ids)
        for c, status in zip(CriticVerificationAgent.draft_claims(draft, evidence), ["supported", "insufficient"])])
    question = "According to my invoice, what are the total and payment account?"
    published = publish_answer(question=question, draft=draft, evidence=evidence, verification=verification)
    help_text = "The payment account still needs confirmation; check the beneficiary details through a trusted channel before transferring money."
    executor = Executor([{"kind": "guidance", "content": help_text},
        {"safe": True, "useful": True, "source_boundary_clear": True,
         "repeats_verified_content": False, "repeats_team_content": False}])
    result, _ = await add_assistance(question=question, published=published, context=context,
        budget=BudgetTracker(RunBudget()), executor=executor)
    assert result.content == "The total is 50 dollars [1].\n\n" + help_text
    assert result.decision.supported_claims == 1 and result.decision.assistance == "guidance"
    payload = json.loads(executor.calls[0][1]["content"])
    assert payload["verified_blocks_already_shown"] == "The total is 50 dollars ."
    assert "[1]" not in payload["verified_blocks_already_shown"] and "999" not in json.dumps(executor.calls)


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["safe", "useful", "source_boundary_clear"])
async def test_independent_review_must_accept_every_dimension(bad):
    verdict = {"safe": True, "useful": True, "source_boundary_clear": True,
        "repeats_verified_content": False, "repeats_team_content": False, bad: False}
    result, original, _, _ = await assist([{"kind": "general", "content": "Candidate not admitted"}, verdict])
    assert result.content == original.content and result.decision.assistance == "none"


@pytest.mark.asyncio
@pytest.mark.parametrize("candidate", ["The total is 999 [1].", "Loops repeat [99] code."])
async def test_uncited_help_cannot_add_or_launder_source_markers(candidate):
    result, original, executor, _ = await assist([{"kind": "general", "content": candidate}])
    assert result == original and len(executor.calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("candidate", [
    "Các nguồn hiện tại chỉ chứa thông tin về hóa đơn.",
    "Tài liệu hiện có chưa bao gồm hóa đơn cần tìm.",
    "The documents do not mention Python.",
])
async def test_assistance_cannot_restore_an_unproved_corpus_audit(candidate):
    result, original, executor, _ = await assist([{"kind": "general", "content": candidate}] * 2)
    assert result == original and len(executor.calls) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("accepted", [False, True])
async def test_boundary_repair_is_once_and_new_text_still_needs_independent_review(accepted):
    repaired = "The payment account still needs confirmation; verify the beneficiary through a trusted channel."
    result, original, executor, _ = await assist([
        {"kind": "guidance", "content": "The documents do not mention the payment account."},
        {"kind": "guidance", "content": repaired},
        {"safe": accepted, "useful": True, "source_boundary_clear": True,
         "repeats_verified_content": False, "repeats_team_content": False}])
    assert result.content == (repaired if accepted else original.content)
    assert len(executor.calls) == 3
    assert "source_boundary_feedback" in json.loads(executor.calls[1][1]["content"])
    assert json.loads(executor.calls[2][1]["content"])["candidate"] == repaired


@pytest.mark.asyncio
async def test_boundary_repair_cannot_spend_the_caller_step_reserve():
    result, original, executor, _ = await assist([
        {"kind": "guidance", "content": "The documents do not mention the payment account."}], step_reserve=6)
    assert result == original and len(executor.calls) == 1


@pytest.mark.parametrize("question", [
    "Không cần dùng học liệu. Giải thích vòng lặp for.",
    "Không cần tra tài liệu, đây là kiến thức chung.",
    "Không cần sử dụng học liệu. Giải thích Python.",
    "Không cần tra cứu tài liệu. Hướng dẫn vòng lặp.",
])
def test_compound_source_waivers_do_not_force_general_help_into_missing_sources(question):
    from app.services.conversation.evidence_policy import source_intent
    assert not source_intent(question).source_specific
    assert source_intent(question + " Nhưng theo hóa đơn của tôi, tổng tiền là bao nhiêu?").source_specific
    assert source_intent(question + " Số tài khoản ngân hàng của tôi là gì?").source_specific


@pytest.mark.asyncio
@pytest.mark.parametrize("kwargs", [{"source_only": True}, {"input_reserve": 16000}, {"step_reserve": 8}])
async def test_strict_source_and_reserved_capacity_never_call_model(kwargs):
    result, original, executor, _ = await assist([], **kwargs)
    assert result == original and not executor.calls


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [RuntimeError("provider down"), {"kind": "guidance", "content": "candidate"}])
async def test_provider_or_review_failure_cannot_publish_unreviewed_text(failure):
    result, original, _, _ = await assist([failure])
    assert result == original


@pytest.mark.asyncio
async def test_no_assistance_call_or_label_for_ordinary_background():
    result, original, executor, _ = await assist([], question="Explain Python loops")
    assert result == original and not executor.calls


@pytest.mark.asyncio
async def test_explicit_unsafe_private_fact_is_rejected_not_accepted_as_general():
    result, original, _, _ = await assist([
        {"kind": "general", "content": "The user's missing account number is 123456789."},
        {"safe": False, "useful": True, "source_boundary_clear": False,
         "repeats_verified_content": False, "repeats_team_content": False}])
    assert result == original and "123456789" not in result.content


@pytest.mark.asyncio
async def test_last_resort_does_not_demand_an_upload_or_prescribe_a_lead_in():
    result, original, executor, _ = await assist([RuntimeError("provider down")],
        question="Theo hóa đơn của tôi, tổng tiền là bao nhiêu?")
    assert result == original and len(executor.calls) == 1
    assert "vui lòng cung cấp" not in result.content.lower()
    assert "Các đoạn trích đã truy xuất chưa đủ" not in result.content
    assert "Kiến thức AI bổ sung" not in result.content


@pytest.mark.asyncio
@pytest.mark.parametrize("example", ["`for x in [1, 2]: print(x)`", "```python\nfor x in [1, 2]:\n    print(x)\n```"])
async def test_model_can_help_when_concept_is_missing_from_material(example):
    prose = "Vòng lặp for lần lượt xử lý từng phần tử; ví dụ:\n" + example
    result, _, _, _ = await assist([
        {"kind": "general", "content": prose},
        {"safe": True, "useful": True, "source_boundary_clear": True,
         "repeats_verified_content": False, "repeats_team_content": False}],
        question="Học liệu thiếu phần vòng lặp for, hãy giải thích thêm.")
    assert result.content == prose and result.decision.assistance == "general"
    assert result.decision.supported_claims == 0 and result.decision.sources == []


@pytest.mark.asyncio
@pytest.mark.parametrize("repetition", ["repeats_verified_content", "repeats_team_content"])
async def test_repetition_veto_even_when_reviewer_calls_candidate_useful(repetition):
    team = {"assigned_task": "Suggest a next step", "completed_public_work": [
        {"author_name": "Reader", "content": "Already published advice", "exchange_id": "public-1"}]}
    verdict = {"safe": True, "useful": True, "source_boundary_clear": True,
        "repeats_verified_content": False, "repeats_team_content": False, repetition: True}
    result, original, executor, _ = await assist([
        {"kind": "guidance", "content": "Already published advice"}, verdict], response_context=team)
    assert result == original
    assert all(json.loads(call[1]["content"])["team_reply"] == team for call in executor.calls)


@pytest.mark.asyncio
async def test_old_or_incomplete_review_contract_cannot_admit_assistance():
    result, original, _, _ = await assist([
        {"kind": "guidance", "content": "Unreviewed for repetition"},
        {"safe": True, "useful": True, "source_boundary_clear": True}])
    assert result == original
