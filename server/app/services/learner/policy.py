"""Policy deciding whether a request needs learner-state reasoning."""

from __future__ import annotations

import re
import unicodedata


class LearningDecisionPolicy:
    version = "learning-decision-policy:v1"
    _PATTERN = re.compile(
        r"\b(weak|weakness|mastery|progress|score|mistake|review schedule|study plan|"
        r"learn next|what should i learn|personalized|"
        r"yeu|lo hong|tien do|diem|loi sai|on tap|ke hoach hoc|lich hoc|nen hoc gi|hoc tiep)\b",
        re.IGNORECASE,
    )

    def requires_decision(self, goal: str) -> bool:
        normalized = unicodedata.normalize("NFKD", goal or "")
        normalized = normalized.encode("ascii", "ignore").decode("ascii").lower()
        return bool(self._PATTERN.search(" ".join(normalized.split())))
