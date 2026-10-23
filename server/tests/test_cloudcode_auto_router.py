import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from datetime import timedelta

import httpx
import pytest

from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    AutoTaskProfile,
    CloudCodeAccount,
    CloudCodeProviderManager,
    CloudCodeResponse,
    GoogleToken,
    ModelQuota,
    _auto_model_candidates,
    _auto_route_tier,
    _auto_task_profile,
    cloudcode_upstream_id,
    _auto_task_profile_with_semantics,
)
from app.services.infrastructure.ai_providers.manager import AIProviderManager
from app.api.v1.models import CLOUDCODE_MODELS
from app.models.enums import ProviderName
from app.services.infrastructure.ai_providers.base_provider import ProviderException
from app.utils.time import utc_now


def _account(account_id: str, quotas: dict[str, float]) -> CloudCodeAccount:
    return CloudCodeAccount(
        id=account_id,
        email=f"{account_id}@example.com",
        name=account_id,
        token=GoogleToken(
            access_token="token",
            refresh_token="refresh",
            expires_in=3600,
            expiry_timestamp=4_102_444_800,
            email=f"{account_id}@example.com",
            project_id="project",
        ),
        quotas={name: ModelQuota(name=name, percentage=quota) for name, quota in quotas.items()},
    )


def test_auto_tiers_are_rules_not_catalog_scores():
    short = [{"role": "user", "content": "Explain this briefly"}]
    document = [{"role": "user", "content": "Summarize this document"}]
    complex_request = [{"role": "user", "content": "Verify contradictory claims across sources"}]

    assert _auto_route_tier(short, "text") == "fast"
    assert _auto_route_tier(document, "text") == "balanced"
    assert _auto_route_tier(complex_request, "text") == "capable"
    assert _auto_route_tier([{"role": "user", "content": "Đối chiếu các nguồn"}], "text") == "capable"
    assert _auto_route_tier(short, "text", "Use [Source 1] citation.") == "balanced"
    assert _auto_route_tier(short, "code") == "balanced"
    assert _auto_route_tier(complex_request, "code") == "capable"
    assert _auto_route_tier([
        {"role": "system", "content": "Answer with [Source 1] citation."},
        {"role": "user", "content": "What is X?"},
    ], "text") == "balanced"
    assert _auto_model_candidates(short, "text")[0] == "gemini-3.1-flash-lite"
    assert _auto_model_candidates(complex_request, "text")[0] == "claude-opus-4-6-thinking"
    assert all("-image" not in model for model in _auto_model_candidates(short, "text"))


def test_auto_classifies_task_and_uses_only_real_upstream_ids():
    code = [{"role": "user", "content": "Debug this Python function"}]
    profile = _auto_task_profile(code, "code")
    assert (profile.task, profile.tier, profile.difficulty) == ("coding", "balanced", 0.55)
    assert _auto_model_candidates(code, "code")[0] == "claude-sonnet-4-6"
    assert _auto_task_profile([{"role": "user", "content": "Solve this equation"}], "text").task == "math"
    assert _auto_task_profile([{"role": "user", "content": [{"type": "image_url"}]}], "image_analysis").task == "vision"
    for model in _auto_model_candidates([{"role": "user", "content": "Hi"}], "text"):
        assert cloudcode_upstream_id(model) == model


@pytest.mark.parametrize(("question", "task", "tier"), [
    ("Chứng minh rằng căn bậc hai của 2 là số vô tỉ.", "math", "capable"),
    ("Prove that the square root of two is irrational.", "math", "capable"),
    ("Tính tích phân của x bình phương.", "math", "balanced"),
    ("Calculate the derivative of x squared.", "math", "balanced"),
    ("Tính 2+2 bằng bao nhiêu?", "math", "balanced"),
    ("What is 2+2?", "math", "balanced"),
    ("Viết hàm Python kiểm tra số nguyên tố.", "coding", "balanced"),
    ("Debug this JavaScript function.", "coding", "balanced"),
    ("Đối chiếu hai tài liệu và nêu mâu thuẫn giữa các nguồn.", "document", "capable"),
    ("Summarize the source material and cite the document.", "document", "balanced"),
    ("Câu này nằm ở trang nào?", "document", "balanced"),
    ("What does this mean?", "general", "fast"),
    ("Phân tích trải nghiệm người dùng.", "general", "fast"),
    ("Explain why this proof of payment is valid.", "general", "fast"),
    ("Meeting on 10/18 at 8am.", "general", "fast"),
])
def test_auto_bilingual_task_signals(question, task, tier):
    profile = _auto_task_profile([{"role": "user", "content": question}], "text")
    assert (profile.task, profile.tier) == (task, tier)


def test_auto_document_context_accepts_vietnamese_system_prompt():
    profile = _auto_task_profile([
        {"role": "system", "content": "Chỉ trả lời bằng trích dẫn từ tài liệu nội bộ."},
        {"role": "user", "content": "Điều đó nghĩa là gì?"},
    ], "text")
    assert (profile.task, profile.tier) == ("document", "balanced")


@pytest.mark.parametrize(("instruction", "task", "tier"), [
    ("Summarize the selected material briefly.", "document", "balanced"),
    ("Create a mind map.", "document", "balanced"),
    ("Write a Python function based on the document.", "coding", "balanced"),
    ("Verify contradictory claims across sources.", "document", "capable"),
    ("", "document", "balanced"),
])
def test_study_source_and_previous_draft_do_not_classify_the_task(instruction, task, tier):
    from app.services.study.study_practice_service import StudyPracticeService

    content = StudyPracticeService._build_user_message(
        title="audio_script", instruction=instruction,
        context="Python script function matrix prove root cause. " * 500,
        previous_output="debug this race condition " * 500,
    )
    profile = _auto_task_profile([{"role": "user", "content": content}], "text")
    assert (profile.task, profile.tier) == (task, tier)
    assert "Python script" in content  # The model still receives the complete source.


@pytest.mark.parametrize("content", [
    '{"user_preferences":"short", "source_material":"Python script"}',
    "Generate the artifact from the following JSON task data. invalid Python script",
    "Please debug this Python script.",
])
def test_unknown_or_malformed_study_envelope_keeps_existing_classification(content):
    assert _auto_task_profile([{"role": "user", "content": content}], "text").task == "coding"


@pytest.mark.asyncio
async def test_study_semantic_refinement_never_reads_source_or_previous_output(monkeypatch):
    from app.services.conversation import semantic_router
    from app.services.study.study_practice_service import StudyPracticeService

    seen = []
    def classify(query):
        seen.append(query)
        return SimpleNamespace(route_name="document_query", score=0.93)

    monkeypatch.setattr(semantic_router, "_router_instance", SimpleNamespace(
        _initialized=True, classify=classify,
    ))
    instruction = "Explain the Python code in this document."
    content = StudyPracticeService._build_user_message(
        title="Study", instruction=instruction,
        context="PRIVATE_SOURCE " * 500, previous_output="OLD_DRAFT " * 500,
    )
    profile = await _auto_task_profile_with_semantics([{"role": "user", "content": content}], "text")
    assert seen == [instruction]
    assert (profile.task, profile.tier) == ("document", "balanced")


@pytest.mark.asyncio
async def test_real_local_semantic_router_refines_ambiguous_auto_prompt(monkeypatch):
    from app.services.conversation import semantic_router
    from app.services.core import embedding_service

    class LocalEmbeddings:
        @staticmethod
        def embed_text_simple(text):
            return [1.0, 0.0] if text in {"write a function", "Could you implement this behavior for me?"} else [0.0, 1.0]

        def embed_batch_simple(self, texts):
            return [self.embed_text_simple(text) for text in texts]

    monkeypatch.setattr(embedding_service, "get_embedding_service", lambda: LocalEmbeddings())
    router = semantic_router.SemanticRouter()
    assert router._initialized
    monkeypatch.setattr(semantic_router, "_router_instance", router)

    profile = await _auto_task_profile_with_semantics(
        [{"role": "user", "content": "Could you implement this behavior for me?"}], "text"
    )
    assert (profile.task, profile.tier) == ("coding", "balanced")


@pytest.mark.asyncio
async def test_auto_semantic_timeout_keeps_rule_result(monkeypatch):
    from app.services.conversation import semantic_router
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(semantic_router, "_router_instance", SimpleNamespace(_initialized=True))

    async def slow_classification(*_args, **_kwargs):
        await asyncio.sleep(2)

    monkeypatch.setattr(cloudcode_provider_service.asyncio, "to_thread", slow_classification)
    profile = await _auto_task_profile_with_semantics(
        [{"role": "user", "content": "Could you implement this behavior for me?"}], "text"
    )
    assert (profile.task, profile.tier) == ("general", "fast")


@pytest.mark.asyncio
async def test_auto_semantic_accepts_slow_first_embedding(monkeypatch):
    from app.services.conversation import semantic_router

    def cold_classification(_query):
        import time

        time.sleep(0.6)
        return SimpleNamespace(route_name="code_generation", score=0.93)

    monkeypatch.setattr(semantic_router, "_router_instance", SimpleNamespace(
        _initialized=True, classify=cold_classification,
    ))
    profile = await _auto_task_profile_with_semantics(
        [{"role": "user", "content": "Could you implement this behavior for me?"}], "text"
    )
    assert (profile.task, profile.tier) == ("coding", "balanced")


@pytest.mark.asyncio
async def test_trivial_code_does_not_force_a_large_model(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    lite = "gemini-3.1-flash-lite"
    sonnet = "claude-sonnet-4-6"
    account = _account("code", {lite: 100, sonnet: 100})
    manager._accounts_for_request = lambda: [account]
    profile = _auto_task_profile([{"role": "user", "content": "Write Python print hello world"}], "code")
    assert (profile.task, profile.tier) == ("coding", "fast")
    assert (await manager._get_best_account(
        model_candidates=(sonnet, lite), auto_profile=profile,
    ))[1] == lite


@pytest.mark.asyncio
async def test_uncertain_request_uses_warm_local_semantic_router(monkeypatch):
    from app.services.conversation import semantic_router

    router = SimpleNamespace(
        _initialized=True,
        classify=lambda _query: SimpleNamespace(route_name="code_generation", score=0.91),
    )
    monkeypatch.setattr(semantic_router, "_router_instance", router)
    profile = await _auto_task_profile_with_semantics(
        [{"role": "user", "content": "Could you implement this behavior for me?"}], "text"
    )
    assert (profile.task, profile.tier) == ("coding", "balanced")
    assert _auto_model_candidates(
        [{"role": "user", "content": "Could you implement this behavior for me?"}],
        "text", profile=profile,
    )[0] == "claude-sonnet-4-6"
    monkeypatch.setattr(semantic_router, "_router_instance", None)
    fallback = await _auto_task_profile_with_semantics(
        [{"role": "user", "content": "Could you implement this behavior for me?"}], "text"
    )
    assert fallback.task == "general"


@pytest.mark.asyncio
async def test_semantic_refines_ambiguous_writing_and_mixed_task_without_downgrading(monkeypatch):
    from app.services.conversation import semantic_router

    router = SimpleNamespace(
        _initialized=True,
        classify=lambda _query: SimpleNamespace(route_name="document_query", score=0.93),
    )
    monkeypatch.setattr(semantic_router, "_router_instance", router)
    writing = await _auto_task_profile_with_semantics(
        [{"role": "user", "content": "Write a short explanation of this source"}], "text"
    )
    assert (writing.task, writing.tier) == ("document", "balanced")

    mixed = await _auto_task_profile_with_semantics(
        [{"role": "user", "content": "Trace the root cause of this Python code in the document"}], "text"
    )
    assert mixed.task == "document"
    assert mixed.tier == "capable"

    router.classify = lambda _query: SimpleNamespace(route_name="document_query", score=0.89)
    uncertain = await _auto_task_profile_with_semantics(
        [{"role": "user", "content": "Trace the root cause of this Python code in the document"}], "text"
    )
    assert uncertain.task == "coding"


def test_auto_attempt_limit_is_hard_capped_even_when_caller_requests_more(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    manager._accounts_for_request = lambda: [_account("a", {"gemini-3.1-flash-lite": 100})]
    assert manager._generation_attempt_limit(99, True) == 12
    assert manager._generation_attempt_limit(99, False) == 99


def test_auto_uses_previous_turn_and_image_attachment_for_task():
    assert _auto_task_profile([
        {"role": "user", "content": "Compare the citations in these documents"},
        {"role": "user", "content": "It has a contradiction"},
    ], "text").tier == "capable"
    assert _auto_task_profile([
        {"role": "user", "content": "Đối chiếu hai tài liệu này và chỉ ra mâu thuẫn"},
        {"role": "user", "content": "Nó có đúng không?"},
    ], "text").tier == "capable"
    assert _auto_task_profile([
        {"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,AA=="}}]},
    ], "text").task == "vision"


@pytest.mark.parametrize("question", [
    "Prove that the sequence converges.",
    "Debug this race condition.",
    "So sánh hai tài liệu này.",
])
def test_short_but_hard_questions_use_capable_tier(question):
    assert _auto_route_tier([{"role": "user", "content": question}], "text") == "capable"


def test_greeting_stays_fast_even_with_document_context_absent():
    assert _auto_route_tier([{"role": "user", "content": "Xin chào"}], "text") == "fast"


def test_every_published_cloudcode_model_resolves_to_its_advertised_upstream(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    for definition in CLOUDCODE_MODELS:
        display_id = definition["id"]
        assert manager.resolve_model(display_id) == cloudcode_upstream_id(display_id)


@pytest.mark.asyncio
async def test_auto_prefers_observed_fast_account_only_with_enough_samples(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    slow = _account("slow", {"gemini-3.1-flash-lite": 100})
    fast = _account("fast", {"gemini-3.1-flash-lite": 100})
    model = "gemini-3.1-flash-lite"
    slow.model_usage[model] = {"requests": 3, "failures": 0, "success_latency_ms": 9000}
    fast.model_usage[model] = {"requests": 3, "failures": 0, "success_latency_ms": 900}
    manager._accounts_for_request = lambda: [slow, fast]
    assert (await manager._get_best_account(model_candidates=(model,)))[0].id == "fast"
    fast.model_usage[model]["requests"] = 2
    assert (await manager._get_best_account(model_candidates=(model,)))[0].id == "slow"


@pytest.mark.asyncio
async def test_dynamic_auto_scores_fit_by_difficulty_not_candidate_order(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    fast = "gemini-3.1-flash-lite"
    capable = "claude-opus-4-6-thinking"
    account = _account("scored", {fast: 100, capable: 100})
    manager._accounts_for_request = lambda: [account]
    candidates = (capable, fast)

    easy = AutoTaskProfile(task="general", difficulty=0.15, tier="fast")
    hard = AutoTaskProfile(task="general", difficulty=0.9, tier="capable")
    assert (await manager._get_best_account(model_candidates=candidates, auto_profile=easy))[1] == fast
    assert (await manager._get_best_account(model_candidates=candidates, auto_profile=hard))[1] == capable


@pytest.mark.asyncio
async def test_dynamic_auto_uses_observed_latency_and_reliability(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    model = "gemini-3.1-flash-lite"
    slow = _account("slow", {model: 100})
    fast = _account("fast", {model: 100})
    slow.model_usage[model] = {"requests": 10, "failures": 0, "success_latency_ms": 80000}
    fast.model_usage[model] = {"requests": 10, "failures": 0, "success_latency_ms": 8000}
    manager._accounts_for_request = lambda: [slow, fast]
    profile = AutoTaskProfile(task="general", difficulty=0.15, tier="fast")
    assert (await manager._get_best_account(model_candidates=(model,), auto_profile=profile))[0].id == "fast"

    fast.model_usage[model] = {"requests": 10, "failures": 9, "success_latency_ms": 800}
    assert (await manager._get_best_account(model_candidates=(model,), auto_profile=profile))[0].id == "slow"


@pytest.mark.asyncio
async def test_dynamic_auto_filters_reported_quota_access_and_output_capacity(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    lite = "gemini-3.1-flash-lite"
    capable = "claude-opus-4-6-thinking"
    account = _account("scoped", {lite: 100, capable: 100})
    hidden = _account("hidden", {capable: 100})
    manager._accounts_for_request = lambda: [account]
    profile = AutoTaskProfile(task="general", difficulty=0.15, tier="fast")
    _, selected = await manager._get_best_account(
        model_candidates=(lite, capable), auto_profile=profile,
        required_output_tokens=20000,
    )
    assert selected == capable
    account.quotas[capable].percentage = 0
    with pytest.raises(RuntimeError, match="No eligible"):
        await manager._get_best_account(
            model_candidates=(lite, capable), auto_profile=profile,
            required_output_tokens=20000,
        )
    assert hidden.id != account.id


def test_new_catalog_model_routes_to_cloudcode_when_selected_explicitly():
    manager = AIProviderManager.__new__(AIProviderManager)
    manager.provider_configs = []
    manager.providers = {ProviderName.CLOUDCODE: object()}
    manager.provider_statuses = {}
    assert manager.get_specific_provider("claude-opus-5-5-high") is None
    assert manager.get_specific_provider("gemini-3.8-flash-low") == ProviderName.CLOUDCODE
    assert manager.get_specific_provider("gemini-3.6-flash-high") == ProviderName.CLOUDCODE
    assert manager.get_specific_provider("gemini-3.5-flash-lite") == ProviderName.CLOUDCODE
    for retired in ("gpt-4", "claude-3-sonnet", "claude-sonnet-4-5", "gemini-2.5-pro"):
        assert manager.get_specific_provider(retired) is None


def test_retired_cloudcode_models_are_not_selectable_or_auto_candidates(tmp_path):
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        MODEL_PRIORITY, MODEL_ROUTES, MODEL_RUNTIME_SPECS,
        RETIRED_CLOUDCODE_MODEL_IDS, RETIRED_CLOUDCODE_UPSTREAM_IDS,
    )

    manager = CloudCodeProviderManager(tmp_path)
    provider_manager = AIProviderManager.__new__(AIProviderManager)
    provider_manager.provider_configs = []
    provider_manager.providers = {ProviderName.CLOUDCODE: object()}
    provider_manager.provider_statuses = {}
    assert not RETIRED_CLOUDCODE_UPSTREAM_IDS & MODEL_PRIORITY.keys()
    assert not RETIRED_CLOUDCODE_MODEL_IDS & MODEL_ROUTES.keys()
    assert not RETIRED_CLOUDCODE_UPSTREAM_IDS & MODEL_RUNTIME_SPECS.keys()
    for retired in RETIRED_CLOUDCODE_MODEL_IDS:
        assert provider_manager.get_specific_provider(retired) is None
        with pytest.raises(ValueError, match="no longer supported"):
            manager.resolve_model(retired)
    candidates = _auto_model_candidates([{"role": "user", "content": "Hi"}], "text")
    assert not RETIRED_CLOUDCODE_UPSTREAM_IDS & set(candidates)
    account = _account("old-quota", {"gemini-3-flash-agent": 100, "gemini-3.1-flash-lite": 100})
    assert {row["name"] for row in manager.get_available_models([account])} == {"gemini-3.1-flash-lite"}


def test_no_speculative_or_cross_vendor_aliases_remain_in_runtime(tmp_path):
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        MODEL_PRIORITY, MODEL_ROUTES, MODEL_RUNTIME_SPECS,
    )

    assert not any("5-5" in model for model in (*MODEL_PRIORITY, *MODEL_ROUTES, *MODEL_RUNTIME_SPECS))
    assert not any(model.startswith("gpt-") for model in MODEL_ROUTES)
    assert not any(model.startswith(("gemini-2.5", "claude-3-", "claude-sonnet-4-5")) for model in MODEL_ROUTES)
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("only-reported", {"gemini-3.1-flash-lite": 100})
    assert {row["name"] for row in manager.get_available_models([account])} == {"gemini-3.1-flash-lite"}


@pytest.mark.asyncio
async def test_auto_selection_respects_scope_quota_and_rotates_model(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    permitted = _account("permitted", {
        "gemini-3.1-flash-lite": 100,
        "gemini-3.8-flash-low": 90,
        "claude-opus-4-6-thinking": 100,
    })
    hidden = _account("hidden", {"gemini-3.1-flash-lite": 100})
    manager._accounts = {permitted.id: permitted, hidden.id: hidden}
    manager._accounts_for_request = lambda: [permitted]
    candidates = _auto_model_candidates([{"role": "user", "content": "Hi"}], "text")

    first, first_model = await manager._get_best_account(model_candidates=candidates)
    second, second_model = await manager._get_best_account(
        model_candidates=candidates, excluded_pairs={(first.id, first_model)}
    )

    assert first.id == second.id == "permitted"
    assert first_model == "gemini-3.1-flash-lite"
    assert second_model == "gemini-3.8-flash-low"
    assert (await manager._get_best_account("claude-opus-4-6-thinking", allow_model_fallback=False))[1] == "claude-opus-4-6-thinking"


@pytest.mark.asyncio
async def test_auto_completion_falls_back_to_different_model_on_503(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("permitted", {
        "gemini-3.1-flash-lite": 100,
        "gemini-3.8-flash-low": 90,
    })
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    models_called = []

    async def generate_content(**kwargs):
        models_called.append(kwargs["model"])
        if len(models_called) == 1:
            return CloudCodeResponse(success=False, error="HTTP 503: temporarily unavailable")
        return CloudCodeResponse(success=True, content="answer")

    manager._client = SimpleNamespace(generate_content=generate_content)
    result = await manager.generate(
        [{"role": "user", "content": "Explain briefly"}],
        max_retries=2,
        auto_fallback=True,
    )

    assert result.success
    assert result.model == "gemini-3.8-flash-low"
    assert models_called == ["gemini-3.1-flash-lite", "gemini-3.8-flash-low"]
    assert account.get_model_quota("gemini-3.1-flash-lite") == 100


@pytest.mark.asyncio
async def test_auto_retry_budget_stops_new_attempts(monkeypatch, tmp_path):
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as service

    manager = CloudCodeProviderManager(tmp_path)
    model = "gemini-3.1-flash-lite"
    account = _account("permitted", {model: 100, "gemini-3.8-flash-low": 100})
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    generate = AsyncMock(return_value=CloudCodeResponse(success=False, error="HTTP 503"))
    manager._client = SimpleNamespace(generate_content=generate)
    monkeypatch.setattr(service, "AUTO_RETRY_BUDGET_SECONDS", 0.0)

    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=3)
    assert not result.success
    assert generate.await_count == 1


@pytest.mark.asyncio
async def test_auto_cancellation_records_attempt_before_propagating(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("cancelled", {"gemini-3.1-flash-lite": 100})
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()

    async def slow_generation(**kwargs):
        await asyncio.sleep(0.05)
        return CloudCodeResponse(success=True, content="late")

    manager._client = SimpleNamespace(generate_content=slow_generation)
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(
            manager.generate([{"role": "user", "content": "Hi"}]), timeout=0.005,
        )

    assert manager._record_account_request.await_count == 1
    assert manager._record_account_request.await_args.kwargs["success"] is False
    assert manager._record_account_request.await_args.kwargs["error"] == "Auto provider request cancelled"


@pytest.mark.asyncio
async def test_auto_completion_can_recover_after_two_model_429s(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    models = ("gemini-3.1-flash-lite", "gemini-3.8-flash-low", "gemini-pro-agent")
    account = _account("permitted", {name: 100 for name in models})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    called = []

    async def generate_content(**kwargs):
        called.append(kwargs["model"])
        if len(called) < 3:
            return CloudCodeResponse(success=False, error="HTTP 429 RESOURCE_EXHAUSTED")
        return CloudCodeResponse(success=True, content="ok")

    manager._client = SimpleNamespace(generate_content=generate_content)
    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=3)

    assert result.success and result.content == "ok"
    assert called == list(models)


@pytest.mark.asyncio
async def test_auto_stream_can_recover_after_two_model_429s(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    models = ("gemini-3.1-flash-lite", "gemini-3.8-flash-low", "gemini-pro-agent")
    account = _account("permitted", {name: 100 for name in models})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    called = []

    def handler(request):
        import json
        model = json.loads(request.content)["model"]
        called.append(model)
        if len(called) < 3:
            return httpx.Response(429, text="RESOURCE_EXHAUSTED")
        return httpx.Response(200, text=(
            'data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n'
        ))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager._client = SimpleNamespace(
        _get_client=AsyncMock(return_value=client),
        _convert_messages_to_gemini=lambda _messages: [],
        _extract_content=lambda payload: payload["response"]["candidates"][0]["content"]["parts"][0]["text"],
    )
    try:
        chunks = [chunk async for chunk in manager.stream_generate(
            [{"role": "user", "content": "Hi"}], max_retries=3,
        )]
    finally:
        await client.aclose()

    assert chunks == ["ok"] and called == list(models)


@pytest.mark.asyncio
async def test_model_specific_403_blocks_only_that_account_model_and_preserves_quota(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    first_model = "gemini-3.1-flash-lite"
    second_model = "gemini-3.8-flash-low"
    account = _account("permitted", {first_model: 100, second_model: 90})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    called = []

    async def generate_content(**kwargs):
        called.append(kwargs["model"])
        if kwargs["model"] == first_model:
            return CloudCodeResponse(success=False, error="HTTP 403: permission denied for model")
        return CloudCodeResponse(success=True, content="ok")

    manager._client = SimpleNamespace(generate_content=generate_content)
    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=2)
    assert result.success and called == [first_model, second_model]
    assert account.is_available
    assert account.quotas[first_model].percentage == 100
    assert account.is_model_access_blocked(first_model)
    assert account.has_quota_for_model(second_model)
    reloaded = CloudCodeProviderManager(tmp_path)
    assert await reloaded.load_accounts() == 1
    assert reloaded.list_accounts()[0].is_model_access_blocked(first_model)


@pytest.mark.asyncio
async def test_subscription_403_blocks_account_instead_of_one_model(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("subscription", {"gemini-3.1-flash-lite": 100})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._client = SimpleNamespace(generate_content=AsyncMock(return_value=CloudCodeResponse(
        success=False, error="HTTP 403: SUBSCRIPTION_REQUIRED: valid license missing",
    )))
    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=1)
    assert not result.success
    assert account.is_forbidden
    assert not account.is_model_access_blocked("gemini-3.1-flash-lite")


@pytest.mark.asyncio
async def test_ambiguous_403_cools_account_without_permanent_ban(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("ambiguous", {"gemini-3.1-flash-lite": 100})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._client = SimpleNamespace(generate_content=AsyncMock(return_value=CloudCodeResponse(
        success=False, error="HTTP 403: forbidden",
    )))
    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=1)
    assert not result.success
    assert not account.is_forbidden and not account.is_available
    assert not account.is_model_access_blocked("gemini-3.1-flash-lite")


@pytest.mark.asyncio
async def test_model_specific_stream_403_body_rotates_before_output(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    first_model = "gemini-3.1-flash-lite"
    second_model = "gemini-3.8-flash-low"
    account = _account("stream-access", {first_model: 100, second_model: 90})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    called = []

    def handler(request):
        import json
        model = json.loads(request.content)["model"]
        called.append(model)
        if model == first_model:
            return httpx.Response(403, text="Permission denied for model")
        return httpx.Response(200, text=(
            'data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n'
        ))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager._client = SimpleNamespace(
        _get_client=AsyncMock(return_value=client),
        _convert_messages_to_gemini=lambda _messages: [],
        _extract_content=lambda payload: payload["response"]["candidates"][0]["content"]["parts"][0]["text"],
    )
    try:
        chunks = [chunk async for chunk in manager.stream_generate(
            [{"role": "user", "content": "Hi"}], max_retries=2,
        )]
    finally:
        await client.aclose()
    assert chunks == ["ok"] and called == [first_model, second_model]
    assert account.is_available and account.is_model_access_blocked(first_model)
    account.model_usage[first_model]["access_blocked_until"] = (utc_now() - timedelta(seconds=1)).isoformat()
    assert account.has_quota_for_model(first_model)


@pytest.mark.asyncio
async def test_model_specific_sse_error_event_rotates_before_output(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    first_model = "gemini-3.1-flash-lite"
    second_model = "gemini-3.8-flash-low"
    account = _account("event-access", {first_model: 100, second_model: 90})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    called = []

    def handler(request):
        import json
        model = json.loads(request.content)["model"]
        called.append(model)
        if model == first_model:
            return httpx.Response(200, text=(
                'data: {"error":{"code":403,"message":"Permission denied for model"}}\n\n'
            ))
        return httpx.Response(200, text=(
            'data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n'
        ))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager._client = SimpleNamespace(
        _get_client=AsyncMock(return_value=client),
        _convert_messages_to_gemini=lambda _messages: [],
        _extract_content=lambda payload: payload["response"]["candidates"][0]["content"]["parts"][0]["text"],
    )
    try:
        chunks = [chunk async for chunk in manager.stream_generate(
            [{"role": "user", "content": "Hi"}], max_retries=2,
        )]
    finally:
        await client.aclose()
    assert chunks == ["ok"] and called == [first_model, second_model]
    assert account.is_available and account.is_model_access_blocked(first_model)


@pytest.mark.asyncio
async def test_auto_rejects_when_only_unscoped_accounts_have_quota(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    manager._accounts = {"hidden": _account("hidden", {"gemini-3.1-flash-lite": 100})}
    manager._accounts_for_request = lambda: []
    with pytest.raises(RuntimeError, match="No eligible"):
        await manager._get_best_account(model_candidates=("gemini-3.1-flash-lite",))


@pytest.mark.asyncio
@pytest.mark.parametrize("error_after_token", [False, True])
async def test_auto_stream_switches_model_only_before_first_token(tmp_path, error_after_token):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("permitted", {
        "gemini-3.1-flash-lite": 100,
        "gemini-3.8-flash-low": 90,
    })
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    requested_models = []

    def handler(request):
        import json

        model = json.loads(request.content)["model"]
        requested_models.append(model)
        if model == "gemini-3.1-flash-lite":
            if error_after_token:
                return httpx.Response(200, text=(
                    'data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n'
                    'data: {"error":{"code":503,"message":"unavailable"}}\n\n'
                ))
            return httpx.Response(503, text="temporarily unavailable")
        return httpx.Response(200, text=(
            'data: {"response":{"candidates":[{"content":{"parts":[{"text":"fallback"}]}}]}}\n\n'
        ))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager._client = SimpleNamespace(
        _get_client=AsyncMock(return_value=client),
        _convert_messages_to_gemini=lambda _messages: [],
        _extract_content=lambda payload: payload["response"]["candidates"][0]["content"]["parts"][0]["text"],
    )
    chunks = []
    try:
        if error_after_token:
            with pytest.raises(ProviderException, match="after output started"):
                async for chunk in manager.stream_generate(
                    [{"role": "user", "content": "Explain briefly"}], max_retries=2
                ):
                    chunks.append(chunk)
            assert chunks == ["ok"]
            assert set(requested_models) == {"gemini-3.1-flash-lite"}
        else:
            chunks = [chunk async for chunk in manager.stream_generate(
                [{"role": "user", "content": "Explain briefly"}], max_retries=2
            )]
            assert chunks == ["fallback"]
            assert requested_models[-1] == "gemini-3.8-flash-low"
    finally:
        await client.aclose()
