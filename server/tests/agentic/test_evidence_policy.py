"""Shared Chat/direct/group source decisions, not a model-quality benchmark."""
from hashlib import sha256
from uuid import uuid4

import pytest

from app.services.agentic.contracts import ClaimVerification, Evidence, VerificationResult
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.conversation.evidence_policy import (
    citations_to_evidence, publish_answer, repair_queries, source_intent,
)


def source():
    return Evidence(excerpt="The invoice total is 50 dollars.", content_hash=sha256(b"source").hexdigest(),
        document_id=uuid4(), chunk_id=uuid4(), title="invoice", access_scope="test", tool_name="fixture", tool_version="v1")


def reviewed(draft, evidence, statuses):
    return VerificationResult(action="accept", confidence=.8, claims=[
        ClaimVerification(claim_id=c.id, claim_text=c.text, claim_type=c.claim_type,
            status=status, confidence=.8, evidence_ids=c.evidence_ids)
        for c, status in zip(CriticVerificationAgent.draft_claims(draft, evidence), statuses)
    ])


@pytest.mark.parametrize("question", ["Theo tài liệu này tổng tiền là bao nhiêu?", "What is the invoice total?", "According to the uploaded file, who signed?"])
def test_private_missing_never_uses_background(question):
    result = publish_answer(question=question, draft="The total is 999 dollars.", evidence=[])
    assert result.decision.basis == "limitation"
    assert "999" not in result.content and result.decision.next_action == "ask_source"


@pytest.mark.parametrize("question", ["Giải thích vòng lặp Python", "Explain Python loops"])
def test_general_missing_preserves_model_prose_without_a_stock_label(question):
    result = publish_answer(question=question, draft="Python loops repeat a sequence of instructions.", evidence=[])
    assert result.decision.basis == "background" and result.decision.state == "missing"
    assert result.content == "Python loops repeat a sequence of instructions."


@pytest.mark.parametrize("question", [
    "Giải thích vòng lặp Python. Không cần học liệu.",
    "Không dùng tài liệu, hãy giải thích Python loops.",
    "Explain loops without using the uploaded files.",
    "No documents are required. Explain Python loops.",
])
def test_generic_material_waiver_is_not_a_private_source_request(question):
    assert source_intent(question).source_specific is False
    result = publish_answer(question=question, draft="Python loops repeat instructions.", evidence=[])
    assert result.decision.basis == "background"


@pytest.mark.parametrize("question", [
    "Không cần học liệu. Theo hóa đơn của tôi tổng tiền là bao nhiêu?",
    "No documents required. What is my contract number?",
    "Explain without sources; according to my invoice, what is the total?",
])
def test_generic_waiver_does_not_remove_other_private_fact_constraints(question):
    result = publish_answer(question=question, draft="The total is 999 dollars.", evidence=[])
    assert result.decision.intent.source_specific and result.decision.basis == "limitation"
    assert "999" not in result.content


@pytest.mark.parametrize("question", ["Giá mới nhất của sản phẩm?", "What is the latest version?"])
def test_latest_is_not_model_memory_or_indexed_url(question):
    evidence = [source()]
    evidence[0].locator.source_url = "https://example.com/old"
    draft = "The version is 99 [1]."
    result = publish_answer(question=question, draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ["supported"]))
    assert result.decision.next_action == "ask_source"
    assert "99" not in result.content and "freshness_unverified" in result.decision.gaps


@pytest.mark.parametrize("health", ["error", "unavailable"])
def test_outage_is_not_an_empty_corpus(health):
    result = publish_answer(question="Explain Python", draft="No document mentions Python.", evidence=[], retrieval_state=health)
    assert result.decision.state == health and result.decision.next_action == "retry"
    assert "No document" not in result.content


def test_citations_do_not_verify_themselves():
    result = publish_answer(question="What is the invoice total?", draft="The total is 999 [1].", evidence=[source()])
    assert result.decision.state == "partial" and "999" not in result.content


def test_exact_supported_claim_can_publish():
    evidence, draft = [source()], "The invoice total is 50 dollars [1]."
    result = publish_answer(question="What is the invoice total?", draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ["supported"]))
    assert result.content == draft and result.decision.state == "supported"
    assert result.decision.score_semantics == "not_accuracy_probability"


@pytest.mark.parametrize("question", [
    "Theo hóa đơn HD-QA-CHUA-CO, tổng tiền là bao nhiêu?",
    "According to invoice ID HD-QA-MISSING, what is the total?",
    "What is the total for contract number QA-002?",
    "Theo mã tài liệu: HD-QA-0010, tổng tiền là gì?",
])
def test_verified_fact_from_another_explicit_source_id_is_not_a_substitute(question):
    evidence = [source()]
    evidence[0].excerpt += " Invoice ID: HD-QA-001."
    draft = "The other invoice total is 50 dollars [1]."
    result = publish_answer(question=question, draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ["supported"]))
    assert "50 dollars" not in result.content and result.decision.sources == []
    assert "requested_source_identity_unverified" in result.decision.gaps


def test_delegation_cannot_change_the_explicit_original_source_identity():
    evidence = [source()]
    evidence[0].excerpt += " Invoice ID: HD-QA-001."
    draft = "The total is 50 dollars [1]."
    result = publish_answer(question="Invoice HD-QA-MISSING?\nCheck invoice HD-QA-001.",
        identity_question="Invoice HD-QA-MISSING?", draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ["supported"]))
    assert "50 dollars" not in result.content
    assert "requested_source_identity_unverified" in result.decision.gaps


@pytest.mark.parametrize("question", [
    "Theo hóa đơn HD-QA-001, tổng tiền là bao nhiêu?",
    "According to invoice ID HD-QA-001, what is the total?",
    "Compare invoice HD-QA-001 and invoice HD-QA-002.",
    "Theo hóa đơn, giải thích code `x = 'HD-QA-MISSING'`.",
])
def test_correct_explicit_source_or_non_identifier_code_does_not_lose_verified_facts(question):
    evidence = [source()]
    evidence[0].excerpt += " Invoice ID: HD-QA-001."
    draft = "The total is 50 dollars [1]."
    result = publish_answer(question=question, draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ["supported"]))
    assert result.content == draft and result.decision.state == "supported"


@pytest.mark.parametrize("draft", [
    "The invoice does not contain programming knowledge [1].",
    "The documents do not contain programming knowledge [1].",
    "Các hóa đơn không chứa kiến thức lập trình [1].",
    "Tài liệu không đề cập lập trình [1].",
    "Các nguồn hiện tại chỉ chứa thông tin về hóa đơn [1].",
])
def test_critic_accept_cannot_turn_silent_excerpts_into_a_source_wide_audit(draft):
    evidence = [source()]
    result = publish_answer(question="Explain Python using the invoice if relevant", draft=draft,
        evidence=evidence, verification=reviewed(draft, evidence, ["supported"]))
    assert result.content != draft and result.decision.sources == []
    assert result.decision.supported_claims == 0
    assert "unsupported_source_absence" in result.decision.gaps


def test_absence_guard_keeps_other_verified_facts_and_rejects_only_bad_claim():
    evidence = [source()]
    draft = "The invoice total is 50 dollars [1].\nThe invoice does not mention Python [1]."
    result = publish_answer(question="What is in my invoice?", draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ["supported", "supported"]))
    assert "50 dollars [1]" in result.content and "does not mention Python" not in result.content
    assert result.decision.supported_claims == 1


def test_literal_explicit_absence_is_not_confused_with_silent_excerpts():
    evidence = [source()]
    evidence[0].excerpt = "The invoice contains no payment account field."
    draft = "The invoice contains no payment account field [1]."
    result = publish_answer(question="What payment account is on my invoice?", draft=draft,
        evidence=evidence, verification=reviewed(draft, evidence, ["supported"]))
    assert result.content == draft and result.decision.state == "supported"


@pytest.mark.parametrize("quote,accepted", [
    ("There is no payment account field in this fixture.", False),
    ("There is no Python information in this fixture.", False),
    ("The invoice total is 50 dollars.", False),
])
def test_quote_presence_alone_cannot_exempt_a_paraphrased_negative_claim(quote, accepted):
    evidence = [source()]
    evidence[0].excerpt += " There is no payment account field in this fixture."
    draft = "Tài liệu không cung cấp số tài khoản ngân hàng [1]."
    verification = reviewed(draft, evidence, ["supported"])
    verification.claims[0].source_quote = quote
    result = publish_answer(question="Theo hóa đơn, số tài khoản là gì?", draft=draft,
        evidence=evidence, verification=verification)
    assert (result.content == draft) is accepted


def test_real_but_unrelated_negative_quote_cannot_prove_an_absence_claim():
    evidence = [source()]
    evidence[0].excerpt += " There is no payment account field in this fixture."
    draft = "Các hóa đơn không chứa kiến thức lập trình [1]."
    verification = reviewed(draft, evidence, ["supported"])
    verification.claims[0].source_quote = "There is no payment account field in this fixture."
    result = publish_answer(question="Explain Python using the invoice if relevant", draft=draft,
        evidence=evidence, verification=verification)
    assert result.decision.sources == [] and "kiến thức lập trình [1]" not in result.content
    assert "unsupported_source_absence" in result.decision.gaps


def test_refused_review_cannot_publish_an_accepted_label():
    evidence, draft = [source()], "The invoice total is 50 dollars [1]."
    verification = reviewed(draft, evidence, ["supported"])
    verification.action = "refuse"
    result = publish_answer(question="What is the invoice total?", draft=draft, evidence=evidence,
        verification=verification)
    assert result.decision.state != "supported"
    assert "verification_not_accepted" in result.decision.gaps
    assert "50 dollars" not in result.content


def test_partial_keeps_only_original_verified_text():
    evidence = [source()]
    draft = "The total is 50 dollars [1].\nThe signer is Alice [1]."
    verification = reviewed(draft, evidence, ["supported", "insufficient"])
    verification.revised_answer = "The signer is Eve [1]."
    result = publish_answer(question="What is in the invoice?", draft=draft, evidence=evidence, verification=verification)
    assert "50 dollars [1]" in result.content and "Alice" not in result.content and "Eve" not in result.content
    assert result.decision.supported_claims == 1 and result.decision.assessed_claims == 2


def test_partial_table_keeps_complete_verified_rows_and_native_table_structure():
    from app.services.study.document_files import blocks_from_markdown
    evidence = [source()]
    draft = '| Field | Value |\n|---|---|\n| Total | 50 dollars [1] |\n| Signer | Alice [1] |'
    result = publish_answer(question='What is in the invoice?', draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ['supported', 'insufficient']))
    tables = [block for block in blocks_from_markdown(result.content) if block.kind == 'table']
    assert len(tables) == 1 and len(tables[0].rows) == 2
    assert tables[0].rows[1] == ('Total', '50 dollars [1]')
    assert 'Alice' not in result.content and result.decision.supported_claims == 1


def test_partial_table_does_not_publish_a_mixed_unverified_row():
    evidence = [source()]
    draft = 'The total is 50 dollars [1].\n\n| Field | Value |\n|---|---|\n| Value | The total is 50 dollars [1]. The signer is Alice [1]. |'
    claims = CriticVerificationAgent.draft_claims(draft, evidence)
    verification = reviewed(draft, evidence, ['insufficient' if 'Alice' in claim.text else 'supported' for claim in claims])
    result = publish_answer(question='What is in the invoice?', draft=draft, evidence=evidence, verification=verification)
    assert 'Alice' not in result.content and '| Field |' not in result.content
    assert '50 dollars' in result.content


def test_refused_mixed_draft_preserves_only_independently_verified_original_claims():
    evidence = [source()]
    draft = "The total is 50 dollars [1].\nThe signer is Alice [1]."
    verification = reviewed(draft, evidence, ["supported", "insufficient"])
    verification.action = "refuse"
    verification.revised_answer = "The signer is Eve [1]."
    result = publish_answer(question="What is in the invoice?", draft=draft, evidence=evidence,
        verification=verification)
    assert "50 dollars [1]" in result.content
    assert "Alice" not in result.content and "Eve" not in result.content
    assert result.decision.basis == "sources" and result.decision.state == "partial"
    assert result.decision.supported_claims == 1 and result.decision.assessed_claims == 2
    assert "verification_not_accepted" in result.decision.gaps


@pytest.mark.parametrize("veto", ["decision_issue", "retrieval_error", "verification_error", "contradiction"])
def test_partial_refusal_never_overrides_contract_outage_or_conflict_veto(veto):
    evidence = [source()]
    draft = "The total is 50 dollars [1].\nThe signer is Alice [1]."
    verification = reviewed(draft, evidence, ["supported", "contradicted" if veto == "contradiction" else "insufficient"])
    verification.action = "refuse"
    if veto == "decision_issue":
        verification.decision_issues = ["approval_required"]
    result = publish_answer(question="What is in the invoice?", draft=draft, evidence=evidence,
        verification=verification, retrieval_state="error" if veto == "retrieval_error" else "ok",
        verification_failed=veto == "verification_error")
    assert "50 dollars" not in result.content and "Alice" not in result.content
    assert result.decision.supported_claims == 0


def test_conflict_is_explicit_not_majority_vote():
    evidence, draft = [source()], "The total is 999 dollars [1]."
    result = publish_answer(question="What is in the invoice?", draft=draft, evidence=evidence,
        verification=reviewed(draft, evidence, ["contradicted"]))
    assert result.decision.state == "conflict" and "conflict" in result.content
    assert "999" not in result.content


def test_strict_source_cannot_fall_back_to_background_or_web():
    result = publish_answer(question="Explain the latest Python syntax", draft="Python has loops.", evidence=[], source_only=True)
    assert result.decision.basis == "limitation" and result.decision.next_action == "ask_source"


@pytest.mark.parametrize("marker", ["[0]", "[2]", "[99]"])
def test_invalid_markers_cannot_be_laundered_as_ai(marker):
    result = publish_answer(question="Explain loops", draft=f"Loops repeat code {marker}.", evidence=[source()])
    assert "invalid_citation" in result.decision.gaps and "Loops repeat" not in result.content


def test_verification_outage_does_not_publish_draft():
    result = publish_answer(question="What is the invoice total?", draft="The total is 999 [1].",
        evidence=[source()], verification_failed=True)
    assert result.decision.state == "error" and "999" not in result.content


def test_repair_does_not_add_sources_or_outbound_queries():
    assert repair_queries("alpha-beta?", "original") == ["original", "alpha beta"]
    assert repair_queries("plain query") == ["plain query"]
    assert len(repair_queries("a\nb!c", "original")) <= 2


def test_canonical_adapter_keeps_stable_hashes_and_owner_scope():
    workspace, document, chunk = uuid4(), uuid4(), uuid4()
    raw = [{"document_id": str(document), "chunk_id": str(chunk), "content": "Exact source", "score": .99}]
    first = citations_to_evidence(raw, workspace_id=workspace)[0]
    assert first.id == citations_to_evidence(raw, workspace_id=workspace)[0].id
    assert first.content_hash == sha256(b"Exact source").hexdigest()
    assert first.access_scope == f"workspace:{workspace}" and first.retrieval_score == 0


def test_greeting_does_not_need_research():
    result = publish_answer(question="Hello", draft="Hello!", evidence=[])
    assert result.content == "Hello!" and not source_intent("Hello").freshness_required


@pytest.mark.asyncio
async def test_exhausted_review_budget_publishes_limitation_not_unverified_draft(monkeypatch):
    from unittest.mock import AsyncMock
    from app.services.agentic.budget import BudgetTracker
    from app.services.agentic.contracts import ExecutionContext, RunBudget
    from app.services.conversation.evidence_review import review_answer
    budget = BudgetTracker(RunBudget(max_steps=3))
    for _ in range(3):
        budget.consume_step()
    verify = AsyncMock()
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    result, _, _ = await review_answer(question="What is the invoice total?", draft="The total is 999 [1].",
        evidence=[source()], context=ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), conversation_id=uuid4()), budget=budget)
    assert result.decision.state == "error" and "999" not in result.content
    assert "verification_budget_exhausted" in result.decision.gaps
    assert "processing limit" in result.content and "source service" not in result.content
    verify.assert_not_awaited()


@pytest.mark.asyncio
async def test_verification_outage_is_not_reported_as_retrieval_outage(monkeypatch):
    from unittest.mock import AsyncMock
    from app.services.agentic.budget import BudgetTracker
    from app.services.agentic.contracts import ExecutionContext, RunBudget
    from app.services.conversation.evidence_review import review_answer
    monkeypatch.setattr(CriticVerificationAgent, "verify", AsyncMock(side_effect=ConnectionError("fixture")))
    result, _, _ = await review_answer(question="What is the invoice total?", draft="The total is 999 [1].",
        evidence=[source()], context=ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), conversation_id=uuid4()),
        budget=BudgetTracker(RunBudget()))
    assert "verification" in result.content and "source service" not in result.content
    assert "999" not in result.content and result.decision.basis == "limitation"
    assert "verification_budget_exhausted" not in result.decision.gaps


@pytest.mark.asyncio
async def test_critic_provider_outage_without_model_identity_is_not_a_model_mismatch(monkeypatch):
    from unittest.mock import AsyncMock
    from app.services.agentic.budget import BudgetTracker
    from app.services.agentic.contracts import ExecutionContext, RunBudget, VerificationResult
    from app.services.conversation.evidence_review import review_answer
    monkeypatch.setattr(CriticVerificationAgent, "verify", AsyncMock(return_value=(
        VerificationResult(action="refuse", summary="Verification unavailable: fixture"), None, None)))
    result, _, _ = await review_answer(question="According to the invoice, what is the total?",
        draft="The total is 999 [1].", evidence=[source()],
        context=ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), conversation_id=uuid4(), model_requested="fixture-text"),
        budget=BudgetTracker(RunBudget()))
    assert result.decision.state == "error" and "verification_unavailable" in result.decision.gaps
    assert "999" not in result.content


def test_real_retrieval_outage_keeps_its_own_status():
    result = publish_answer(question="What is the invoice total?", draft="Unreviewed [1].", evidence=[source()],
        retrieval_state="error", verification_failed=True, verification_budget_error="MAX_INPUT_TOKENS")
    assert "source service" in result.content and "processing limit" not in result.content
