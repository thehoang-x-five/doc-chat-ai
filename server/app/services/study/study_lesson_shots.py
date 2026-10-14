"""Stable narration-to-image shot plan for five-minute lessons."""

from __future__ import annotations

import re
from typing import Any


def lesson_shot_counts(scene_count: int, total_shots: int = 15) -> list[int]:
    if scene_count <= 0:
        return []
    if scene_count > 20:
        raise ValueError("A lesson video cannot have more than 20 scenes")
    total = min(20, max(15, total_shots))
    base, extra = divmod(total, scene_count)
    return [base + (index < extra) for index in range(scene_count)]


def narration_parts(scene: dict[str, Any], count: int) -> list[str]:
    narration = str(scene.get("narration") or scene.get("message") or scene.get("title") or "")
    narration = re.sub(r"\s+", " ", narration).strip()
    words = narration.split()
    if not words or count <= 0:
        return []
    if len(words) < count:
        raise ValueError("Lesson narration is too short for the planned image shots")
    return [
        " ".join(words[start:end])
        for index in range(count)
        if (start := round(index * len(words) / count)) < (end := round((index + 1) * len(words) / count))
    ]
