"""
Function calling router for chat.

Boundary:
- This service only routes a user question to a concrete tool request.
- Real execution and result rendering live in tools_service_v2.py.
- ChatPipeline decides whether this router is allowed for the current mode.
"""

import asyncio
import logging
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.tools.tools_service_v2 import execute_tool, format_tool_answer

logger = logging.getLogger(__name__)


_TOOL_KEYWORDS_VI = [
    "bao nhiêu", "bao nhieu", "đếm", "dem", "số lượng", "so luong",
    "tổng số", "tong so", "liệt kê", "liet ke", "danh sách", "danh sach",
    "có những", "co nhung", "có file", "co file", "thống kê", "thong ke",
    "báo cáo nhanh", "bao cao nhanh", "mới nhất", "gan day", "gần đây",
    "metadata", "thông tin tài liệu", "chi tiết tài liệu", "tìm tài liệu",
    "tìm file", "đoạn", "trích đoạn", "nói về", "nội dung", "chunk",
]
_TOOL_KEYWORDS_EN = [
    "how many", "count", "list", "total", "enumerate", "how much", "statistics",
]
_STUDY_KEYWORDS = [
    "quiz", "tao quiz", "tạo quiz", "tao cau hoi", "tạo câu hỏi",
    "bo cau hoi", "bộ câu hỏi", "flashcard", "tao flashcard",
    "tạo flashcard", "the on tap", "thẻ ôn tập", "the ghi nho",
    "thẻ ghi nhớ", "create quiz", "generate quiz", "make quiz",
    "create flashcard", "generate flashcard", "make flashcard",
]
_ALL_KEYWORDS = _TOOL_KEYWORDS_VI + _TOOL_KEYWORDS_EN + _STUDY_KEYWORDS

_CONTEXT_TOOLS = {"get_document_chunks", "search_document_content"}


async def _llm_confirm_tool_use(question: str, model: Optional[str] = None) -> bool:
    """
    Ask the LLM whether this question should use a metadata tool.
    If the LLM confirmation fails, keep the deterministic route. These tools are
    read-only workspace document tools and still pass the workspace policy gate.
    """
    try:
        from app.services.infrastructure.ai_providers.manager import AIProviderManager

        manager = AIProviderManager()
        prompt = (
            "You are a query router. Answer ONLY 'yes' or 'no'.\n"
            "Should the following query use a workspace document tool before normal chat/RAG? "
            "Tools can count/list/search document metadata, get recent documents, "
            "get document stats, retrieve document chunks/content as context, "
            "or create a quiz/flashcard set from workspace documents.\n\n"
            f"Query: {question}\n\nAnswer (yes/no):"
        )
        content, _provider, _model = await asyncio.wait_for(
            manager.generate_completion(
                messages=[{"role": "user", "content": prompt}],
                model=model,
                max_tokens=3,
                temperature=0.0,
            ),
            timeout=1.5,
        )
        answer = (content or "").strip().lower()
        return answer.startswith("yes")
    except Exception as e:
        logger.debug(f"LLM tool-routing confirm failed: {e}")
        return True


async def _workspace_allows_tools(session: AsyncSession, workspace_id: UUID) -> bool:
    """Check workspace policy. Defaults to allow if the flag is absent."""
    try:
        from sqlalchemy import text

        result = await session.execute(
            text(
                "SELECT settings->>'allow_function_calling' "
                "FROM workspaces WHERE id = :wid"
            ),
            {"wid": str(workspace_id)},
        )
        row = result.scalar_one_or_none()
        if row is None:
            return True
        return str(row).lower() not in ("false", "0", "no")
    except Exception as e:
        logger.debug(f"Workspace tool policy check failed: {e}")
        return True


class FunctionCallingService:
    """
    Router for chat tool calls.

    Gates:
    1. Keyword fast-pass.
    2. Route to a supported tool.
    3. LLM confirmation.
    4. Workspace policy.
    5. Execute through tools_service_v2.py.
    """

    def __init__(self, session: AsyncSession, workspace_id: UUID):
        self.session = session
        self.workspace_id = workspace_id

    def _select_tool_call(self, question: str) -> Optional[Dict[str, Any]]:
        """Map a metadata question to a real tools_service_v2 executor call."""
        question_lower = question.lower()

        def _extract_quoted_or_tail(markers: list[str]) -> str:
            import re

            quoted = re.search(r'["“”\'`](.+?)["“”\'`]', question)
            if quoted:
                return quoted.group(1).strip()

            for marker in markers:
                if marker in question_lower:
                    idx = question_lower.find(marker)
                    tail = question[idx + len(marker):].strip(" :.-\n\t")
                    return tail or question
            return question

        def _extract_count(default: int, max_count: int) -> int:
            import re

            match = re.search(r"\b(\d{1,2})\b", question_lower)
            if not match:
                return default
            return max(3, min(max_count, int(match.group(1))))

        if any(kw in question_lower for kw in [
            "quiz", "tạo quiz", "tao quiz", "tạo câu hỏi", "tao cau hoi",
            "bộ câu hỏi", "bo cau hoi", "create quiz", "generate quiz", "make quiz",
        ]):
            topic = _extract_quoted_or_tail([
                "tạo quiz", "tao quiz", "tạo câu hỏi", "tao cau hoi",
                "bộ câu hỏi", "bo cau hoi", "create quiz", "generate quiz", "make quiz", "quiz",
            ])
            return {
                "tool_name": "create_quiz",
                "arguments": {"topic": topic, "count": _extract_count(8, 20)},
            }

        if any(kw in question_lower for kw in [
            "flashcard", "tạo flashcard", "tao flashcard", "thẻ ôn tập", "the on tap",
            "thẻ ghi nhớ", "the ghi nho", "create flashcard", "generate flashcard", "make flashcard",
        ]):
            topic = _extract_quoted_or_tail([
                "tạo flashcard", "tao flashcard", "flashcard", "thẻ ôn tập", "the on tap",
                "thẻ ghi nhớ", "the ghi nho", "create flashcard", "generate flashcard", "make flashcard",
            ])
            return {
                "tool_name": "create_flashcards",
                "arguments": {"topic": topic, "count": _extract_count(10, 30)},
            }

        if any(kw in question_lower for kw in [
            "thống kê", "thong ke", "stats", "statistics", "báo cáo nhanh", "bao cao nhanh",
        ]):
            return {"tool_name": "get_document_stats", "arguments": {}}

        if any(kw in question_lower for kw in [
            "bao nhiêu", "bao nhieu", "count", "đếm", "dem", "how many",
            "số lượng", "so luong", "tổng số", "tong so",
        ]):
            return {"tool_name": "count_documents", "arguments": {"status": "READY"}}

        if any(kw in question_lower for kw in [
            "mới nhất", "gần đây", "gan day", "recent", "vừa upload", "mới upload",
        ]):
            return {"tool_name": "get_recent_documents", "arguments": {"limit": 10}}

        if any(kw in question_lower for kw in [
            "thông tin tài liệu", "thong tin tai lieu", "chi tiết tài liệu",
            "chi tiet tai lieu", "metadata", "document info",
        ]):
            title = _extract_quoted_or_tail([
                "thông tin tài liệu", "thong tin tai lieu", "chi tiết tài liệu",
                "chi tiet tai lieu", "metadata", "document info",
            ])
            return {"tool_name": "get_document_info", "arguments": {"title": title}}

        if any(kw in question_lower for kw in [
            "tóm tắt tài liệu", "tom tat tai lieu", "đọc tài liệu", "doc tai lieu",
            "mở tài liệu", "mo tai lieu", "chunks", "chunk",
        ]):
            title = _extract_quoted_or_tail([
                "tóm tắt tài liệu", "tom tat tai lieu", "đọc tài liệu", "doc tai lieu",
                "mở tài liệu", "mo tai lieu", "chunks", "chunk",
            ])
            return {"tool_name": "get_document_chunks", "arguments": {"title": title, "limit": 8}}

        if any(kw in question_lower for kw in [
            "tìm đoạn", "tim doan", "trích đoạn", "trich doan", "nói về",
            "noi ve", "trong tài liệu nào", "trong tai lieu nao", "bảo mật",
            "bao mat", "double booking", "transformer",
        ]):
            search_query = _extract_quoted_or_tail([
                "tìm đoạn", "tim doan", "trích đoạn", "trich doan",
                "nói về", "noi ve", "về", "ve",
            ])
            return {"tool_name": "search_document_content", "arguments": {"query": search_query, "limit": 8}}

        if any(kw in question_lower for kw in [
            "tìm tài liệu", "tim tai lieu", "tìm file", "tim file",
            "tài liệu nào", "tai lieu nao", "file nào", "file nao",
        ]):
            search_query = _extract_quoted_or_tail([
                "tìm tài liệu", "tim tai lieu", "tìm file", "tim file",
                "tài liệu nào", "tai lieu nao", "file nào", "file nao",
            ])
            return {"tool_name": "search_documents", "arguments": {"query": search_query, "limit": 10}}

        if any(kw in question_lower for kw in [
            "liệt kê", "liet ke", "list", "danh sách", "danh sach",
            "có những", "co nhung", "có file", "co file",
        ]):
            return {"tool_name": "list_documents", "arguments": {"limit": 10}}

        return None

    async def should_use_function_calling(self, question: str) -> bool:
        """Return True only when routing, LLM confirmation, and policy all pass."""
        question_lower = question.lower()
        if not any(kw in question_lower for kw in _ALL_KEYWORDS):
            return False

        if not self._select_tool_call(question):
            return False

        confirmed = await _llm_confirm_tool_use(question)
        if not confirmed:
            logger.debug("LLM declined tool routing despite keyword match")
            return False

        allowed = await _workspace_allows_tools(self.session, self.workspace_id)
        if not allowed:
            logger.info(f"Workspace {self.workspace_id} disallows function calling")
            return False

        return True

    async def process_question(self, question: str) -> Dict[str, Any]:
        """
        Route and execute a tool request.

        Returns a no-op payload when the question should continue to normal chat/RAG.
        """
        no_op = {
            "answer": None,
            "used_function_calling": False,
            "tool_calls": [],
            "usage": None,
        }

        tool_call = self._select_tool_call(question)
        if not tool_call:
            return no_op

        if not await self.should_use_function_calling(question):
            return no_op

        try:
            result = await execute_tool(
                tool_name=tool_call["tool_name"],
                arguments=tool_call["arguments"],
                session=self.session,
                workspace_id=self.workspace_id,
            )
            is_context_tool = tool_call["tool_name"] in _CONTEXT_TOOLS
            return {
                "answer": None if is_context_tool else format_tool_answer(tool_call["tool_name"], result),
                "used_function_calling": True,
                "short_circuit": not is_context_tool,
                "context": result.get("context") if is_context_tool else None,
                "citations": result.get("citations", []) if is_context_tool else [],
                "tool_calls": [{
                    "tool": tool_call["tool_name"],
                    "arguments": tool_call["arguments"],
                    "result": result,
                }],
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
            }
        except Exception as e:
            logger.error(f"Function calling execution failed: {e}")
            return no_op
