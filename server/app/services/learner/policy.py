"""Policy deciding whether a request needs learner-state reasoning."""

from __future__ import annotations

import re
import unicodedata


class LearningDecisionPolicy:
    version = "learning-decision-policy:v3"
    _EXPLICIT_DECISION = re.compile(r"\b(?:ra|dua ra|de xuat|goi y) (?:mot )?quyet dinh hoc tap\b", re.I)
    _PERSONAL = re.compile(r"\b(?:toi|minh|ca nhan)\b", re.I)
    _PATTERN = re.compile(
        r"\b(weak(?:est|ness)?|mastery|progress|score|mistake|review schedule|study plan|"
        r"learn next|what should i learn|personalized|"
        r"yeu (?:phan|kien thuc|chu de|ky nang|nhat)|diem yeu|lo hong|tien do|"
        r"diem (?:so|quiz|kiem tra|thi|mastery|cua toi|hien tai)|danh gia diem|"
        r"loi sai|on tap|ke hoach hoc|lich hoc|nen hoc gi|hoc tiep)\b",
        re.IGNORECASE,
    )
    _DOCUMENT_PATTERN = re.compile(
        r"\b(document|documents|source|sources|material|materials|library|repository|"
        r"tai lieu|hoc lieu|nguon|kho hoc lieu|toan bo kho)\b",
        re.IGNORECASE,
    )

    def requires_decision(self, goal: str) -> bool:
        normalized = self._normalize(goal)
        return bool(self._PATTERN.search(normalized) or (
            self._EXPLICIT_DECISION.search(normalized) and self._PERSONAL.search(normalized)))

    @staticmethod
    def _normalize(goal: str) -> str:
        normalized = unicodedata.normalize(
            "NFKD", (goal or "").replace("đ", "d").replace("Đ", "D")
        )
        normalized = normalized.encode("ascii", "ignore").decode("ascii").lower()
        return " ".join(normalized.split())

    def evidence_scope(self, goal: str, document_ids: list | None) -> str:
        """Choose one source scope without conflating all documents with none."""
        if document_ids:
            return "selected_documents"
        normalized = self._normalize(goal)
        if self._DOCUMENT_PATTERN.search(normalized):
            return "all_documents"
        if self.requires_decision(goal):
            return "learner_only"
        return "all_documents"
