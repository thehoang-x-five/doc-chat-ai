"""Conversation and chat services with lazy package exports."""

from importlib import import_module
from typing import Any


_EXPORTS = {
    "ConversationService": (
        "app.services.conversation.conversation_service",
        "ConversationService",
    ),
    "ChatPipeline": ("app.services.conversation.chat_pipeline", "ChatPipeline"),
    "MemoryManager": ("app.services.conversation.memory_service", "MemoryManager"),
    "IntentDetector": ("app.services.conversation.intent_detector", "IntentDetector"),
    "IntentCache": ("app.services.conversation.intent_cache", "IntentCache"),
}

__all__ = [*_EXPORTS, "ChatService"]


def __getattr__(name: str) -> Any:
    if name == "ChatService":
        value = __getattr__("ConversationService")
        globals()[name] = value
        return value

    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute_name = target
    value = getattr(import_module(module_name), attribute_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})
