"""Lazy exports for study generation and durable transformation services."""

from importlib import import_module
from typing import Any


_EXPORTS = {
    "StudyPracticeService": ("app.services.study.study_practice_service", "StudyPracticeService"),
    "StudyArtifactQualityService": (
        "app.services.study.study_quality_service",
        "StudyArtifactQualityService",
    ),
    "StudyTransformationService": (
        "app.services.study.study_transformation_service",
        "StudyTransformationService",
    ),
    "StudyVisualService": ("app.services.study.study_visual_service", "StudyVisualService"),
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute_name = target
    value = getattr(import_module(module_name), attribute_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})
