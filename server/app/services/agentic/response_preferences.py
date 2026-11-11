"""Allowlisted prose preferences; never change action schemas or permissions."""

LANGUAGES = {"vi": "Vietnamese", "en": "English", "zh": "Chinese", "ja": "Japanese", "ko": "Korean"}
STYLES = {
    "concise": "Keep the human-facing answer concise while preserving necessary evidence and caveats.",
    "step_by_step": "Explain the solution in clear numbered steps with useful worked examples.",
    "socratic": "Use guided questions to support learning, without withholding an explicitly requested final answer.",
}


def response_preferences_prompt(config):
    parts = []
    if config.reply_language in LANGUAGES:
        parts.append(f"Write human-facing prose in {LANGUAGES[config.reply_language]}.")
    if config.response_style in STYLES:
        parts.append(STYLES[config.response_style])
    if not parts:
        return ""
    return "Response preferences (prose only): " + " ".join(parts) + (
        " Preserve the JSON action schema, action names, tool arguments, file names, citations, "
        "evidence requirements, safety rules and access permissions unchanged."
    )
