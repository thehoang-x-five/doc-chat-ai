"""Bounded, read-only learner context; chat/engagement never creates a grade."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, LearningTask, Message, StudyArtifact
from app.services.agentic.contracts import LearnerChatRequest, LearnerContext, LearnerRecentActivity


# Recognize a small set of explicit teaching requests, not arbitrary biographical
# claims. Only controlled labels/IDs leave this service; raw chat is not a prompt.
REQUESTS = {
    "examples": r"(?:ví dụ(?: minh họa)?|worked examples?|examples?)",
    "step_by_step": r"(?:từng bước|step.by.step)",
    "concise": r"(?:ngắn gọn|súc tích|concise|brief(?:ly)?)",
    "visual": r"(?:sơ đồ|hình minh họa|diagrams?|visual examples?)",
    "teach_first": r"(?:giải thích trước(?: khi (?:kiểm tra|làm bài))?|dạy trước|explain first|teach (?:me )?first)",
    "practice_first": r"(?:luyện tập trước|làm bài trước|practice first|quiz (?:me )?first)",
}
SELF = r"(?:tôi|mình|em|i)\s+(?:(?:muốn|thích|cần|prefer|want|need)\s+)"
NEGATIVE = r"(?:tôi|mình|em|i)\s+(?:không(?: còn)?\s+(?:muốn|thích|cần)|(?:no longer|do not|don't)\s+(?:prefer|want|need))\s+"
DIRECT = r"(?:hãy|vui lòng|please)\s+"
BRIDGE = r"(?:(?:học|được|được học|giải thích|bạn giải thích|trả lời|bạn trả lời|hướng dẫn|bạn hướng dẫn|dạy|bạn dạy|dùng|sử dụng|xem|bằng|với|theo|qua|learn|to learn|to be taught|you to explain|you to answer|an explanation|an answer|with|using|a|in|give me|explain|answer)\s+){0,5}"


def explicit_requests(content: str) -> list[tuple[str, bool]]:
    """Ignore code, quotes and hypotheticals; latest explicit match wins per key."""
    result: dict[str, bool] = {}
    fenced = False
    for line in (content or "").splitlines():
        line = line.strip()
        if line.startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced or any(character in line for character in ('"', '“', '”', '`', '>')):
            continue
        for sentence in re.split(r"[.!?;\n]+\s*", line):
            for kind, phrase in REQUESTS.items():
                if re.fullmatch(NEGATIVE + BRIDGE + phrase, sentence, re.I):
                    result[kind] = False
                elif re.fullmatch(r"(?:" + SELF + "|" + DIRECT + ")" + BRIDGE + phrase, sentence, re.I):
                    result[kind] = True
                    if kind in {"teach_first", "practice_first"}:
                        result.pop("practice_first" if kind == "teach_first" else "teach_first", None)
    return list(result.items())


class LearnerContextService:
    WINDOW_DAYS = 30
    MESSAGE_LIMIT = 100

    def __init__(self, session: AsyncSession):
        self.session = session

    async def load(self, *, user_id: UUID, workspace_id: UUID) -> LearnerContext:
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(days=self.WINDOW_DAYS)
        # Require authorship on both the message and its conversation; shared
        # workspace membership alone never authorizes another person's history.
        messages = (await self.session.execute(
            select(Message.id, Message.conversation_id, func.left(Message.content, 4000).label("content"),
                   func.length(Message.content).label("content_length"), Message.created_at)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .where(Conversation.workspace_id == workspace_id, Conversation.created_by == user_id,
                   Conversation.deleted_at.is_(None), Message.created_by == user_id,
                   Message.role == "user", Message.created_at >= cutoff, Message.created_at <= now)
            .order_by(Message.created_at.desc(), Message.id.desc()).limit(self.MESSAGE_LIMIT + 1)
        )).all()
        requests: dict[str, LearnerChatRequest] = {}
        strategy_seen = False
        for message in messages[:self.MESSAGE_LIMIT]:
            if message.content_length > 4000:
                continue
            for kind, preferred in explicit_requests(message.content):
                if kind in {"teach_first", "practice_first"}:
                    if strategy_seen:
                        continue
                    strategy_seen = True
                if kind not in requests:
                    requests[kind] = LearnerChatRequest(kind=kind, preferred=preferred, message_id=message.id,
                        conversation_id=message.conversation_id, observed_at=message.created_at)

        progress = StudyArtifact.meta_json["learning_progress"]
        observed = func.coalesce(StudyArtifact.updated_at, StudyArtifact.created_at)
        artifact_rows = (await self.session.execute(
            select(StudyArtifact.id, StudyArtifact.title, progress.label("progress"),
                   StudyArtifact.meta_json["progress_updated_at"].astext.label("progress_at"))
            .where(StudyArtifact.workspace_id == workspace_id, StudyArtifact.created_by == user_id,
                   observed >= cutoff, observed <= now,
                   func.jsonb_typeof(progress) == "object", progress != {})
            .order_by(observed.desc(), StudyArtifact.id.desc()).limit(30)
        )).all()
        task_rows = (await self.session.execute(
            select(LearningTask.id, LearningTask.title, LearningTask.updated_at.label("observed_at"))
            .where(LearningTask.workspace_id == workspace_id, LearningTask.user_id == user_id,
                   LearningTask.archived.is_(False), LearningTask.status == "done",
                   LearningTask.updated_at >= cutoff, LearningTask.updated_at <= now)
            .order_by(LearningTask.updated_at.desc(), LearningTask.id.desc()).limit(3)
        )).all()
        activity = [LearnerRecentActivity(kind="task", source_id=item.id, title=item.title, observed_at=item.observed_at) for item in task_rows]
        for item in artifact_rows:
            work = item.progress
            def values(key):
                return work[key].values() if isinstance(work.get(key), dict) else []
            answered = bool(isinstance(work.get("response"), str) and work["response"].strip()) or any(
                isinstance(value, str) and value.strip() for value in values("answers"))
            checked = any(value is True for key in ("completed_tasks", "mastered_topics", "checked_criteria")
                          for value in values(key))
            if not (answered or checked or work.get("submitted") is True):
                continue
            try:
                stamp = datetime.fromisoformat(str(item.progress_at).replace("Z", "+00:00"))
                if stamp.tzinfo is None or not cutoff <= stamp <= now:
                    continue
            except ValueError:
                continue
            activity.append(LearnerRecentActivity(kind="artifact", source_id=item.id, title=item.title, observed_at=stamp))
        return LearnerContext(window_days=self.WINDOW_DAYS, messages_scanned=min(len(messages), self.MESSAGE_LIMIT),
            messages_limit=self.MESSAGE_LIMIT, chat_truncated=len(messages) > self.MESSAGE_LIMIT,
            chat_requests=list(requests.values()), recent_activity=sorted(activity, key=lambda item: item.observed_at, reverse=True)[:3])
