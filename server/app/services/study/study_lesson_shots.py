"""Stable narration-to-image shot plan for five-minute lessons."""

from __future__ import annotations

import re
from typing import Any

NARRATION_PARTS_VERSION = "sentence-boundaries:v1"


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
    sentence_ends = [index for index in range(1, len(words))
                     if re.search(r"[.!?][)\]\"']*$", words[index - 1])
                     and words[index - 1].casefold() not in {"e.g.", "i.e.", "mr.", "mrs.", "dr.", "prof.", "vs."}]
    boundaries = sentence_ends
    if len(boundaries) < count - 1:
        boundaries = sorted(set(sentence_ends) | {
            index for index in range(1, len(words)) if re.search(r"[;:][)\]\"']*$", words[index - 1])
        })
    cuts = [0]
    if len(boundaries) >= count - 1:
        # Reserve enough later boundaries so a long sentence cannot consume the
        # final shots. Never split decimal literals or rewrite spoken source.
        cursor = 0
        for index in range(1, count):
            last = len(boundaries) - (count - index)
            chosen = min(range(cursor, last + 1),
                         key=lambda position: (abs(boundaries[position] - index * len(words) / count), position))
            cuts.append(boundaries[chosen])
            cursor = chosen + 1
    else:
        # Unpunctuated legacy/OCR narration still needs exactly the saved count.
        cuts.extend(round(index * len(words) / count) for index in range(1, count))
    cuts.append(len(words))
    return [" ".join(words[start:end]) for start, end in zip(cuts, cuts[1:])]
