from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    MODEL_RUNTIME_SPECS,
    _build_generation_config,
)


def test_thinking_model_respects_small_caller_output_limit_without_thinking():
    config = _build_generation_config(
        "claude-opus-4-6-thinking",
        max_tokens=1400,
        temperature=0.0,
    )

    assert config["maxOutputTokens"] == 1400
    assert "thinkingConfig" not in config


def test_thinking_is_disabled_when_output_limit_cannot_fit_upstream_minimum():
    config = _build_generation_config(
        "claude-opus-4-6-thinking",
        max_tokens=1024,
        temperature=0.0,
    )

    assert config["maxOutputTokens"] == 1024
    assert "thinkingConfig" not in config


def test_gemini_agent_uses_small_valid_thinking_budget_for_bounded_output():
    config = _build_generation_config(
        "gemini-pro-agent",
        max_tokens=5000,
        temperature=0.0,
    )

    assert config["maxOutputTokens"] == 5000
    assert config["thinkingConfig"] == {
        "includeThoughts": False,
        "thinkingBudget": 1024,
    }


def test_generation_config_never_exceeds_model_output_limit():
    model = "claude-opus-4-6-thinking"
    config = _build_generation_config(model, max_tokens=999999, temperature=0.1)

    assert config["maxOutputTokens"] == MODEL_RUNTIME_SPECS[model]["max_output_tokens"]
    assert config["thinkingConfig"]["thinkingBudget"] == MODEL_RUNTIME_SPECS[model]["thinking_budget"]
