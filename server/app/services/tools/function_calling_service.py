"""Bounded chat tool routing. Tools own data; the pipeline owns mode policy."""
import asyncio
import hashlib
import json
import logging
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.tools.tools_service_v2 import execute_tool, get_tools_definitions
from app.services.tools.study_tool_routes import (
    match_study_artifact_requests, normalize_tool_text, tool_request_language,
)

logger = logging.getLogger(__name__)
_CONTEXT_TOOLS = {"get_document_chunks", "search_document_content"}


async def _workspace_allows_tools(session: AsyncSession, workspace_id: UUID) -> bool:
    from app.db.models import Workspace
    from sqlalchemy import select
    result = await session.execute(
        select(Workspace.allow_function_calling).where(Workspace.id == workspace_id)
    )
    policy = result.scalar_one_or_none()
    return policy is not False


class FunctionCallingService:
    def __init__(self, session: AsyncSession, workspace_id: UUID):
        self.session = session
        self.workspace_id = workspace_id
        self._tool_contracts = {
            item["function"]["name"]: item["function"]
            for item in get_tools_definitions()
        }

    def _validated_call(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Keep deterministic routing bound to the same public tool contract as execution."""
        if tool_name not in self._tool_contracts:
            raise ValueError(f"Unknown tool route: {tool_name}")
        return {"tool_name": tool_name, "arguments": arguments}

    def _select_tool_calls(self, question: str) -> list[Dict[str, Any]]:
        text = normalize_tool_text(question)
        study_routes = match_study_artifact_requests(question)
        if study_routes:
            calls = []
            for kind, title in study_routes:
                if kind == "flashcards":
                    count_pattern = r"\b(\d{1,2})\s*(?:the|cards?|flashcards?)\b"
                else:
                    count_pattern = (
                        r"\b(\d{1,2})\s*"
                        r"(?:(?:quiz|exam|multiple choice)\s+)?(?:cau|questions?)\b"
                    )
                count_match = re.search(count_pattern, text)
                count = int(count_match.group(1)) if count_match else (12 if kind == "flashcards" else 8)
                args = {"artifact_type": kind, "title": title, "instruction": question, "count": max(1, min(30, count))}
                if kind == "mock_exam":
                    multiple_choice = re.search(
                        r"\b(\d{1,2})\s*(?:cau\s*)?(?:trac nghiem|multiple choice)\b",
                        text,
                    )
                    essay = re.search(
                        r"\b(\d{1,2})\s*(?:cau\s*)?(?:tu luan|essay)\b",
                        text,
                    )
                    if multiple_choice:
                        args["multiple_choice_count"] = max(1, min(30, int(multiple_choice.group(1))))
                    if essay:
                        args["essay_count"] = max(1, min(30, int(essay.group(1))))
                    if multiple_choice or essay:
                        args["count"] = int(args.get("multiple_choice_count", 0)) + int(args.get("essay_count", 0))
                if kind == "summary":
                    args["summary_level"] = "standard"
                calls.append(self._validated_call("create_study_artifact", args))
            return calls
        if re.search(r"^(?:dung|khong|do not|don't|never|not|huy|cancel)\b", text):
            return []
        # A count/list about general knowledge belongs to RAG, not document metadata.
        if not re.search(r"\b(tai lieu|hoc lieu|files?|documents?|kho|workspace|library)\b", text):
            return []
        limit_match = re.search(r"\b(\d{1,3})\b", text)
        full_list_requested = bool(
            re.search(r"\b(?:day du|tat ca|toan bo|all|full|complete)\b", text)
        )
        limit = (
            max(1, min(50, int(limit_match.group(1))))
            if limit_match
            else 50
            if full_list_requested
            else 10
        )
        quoted = re.search(r"""["“'\x60](.+?)["”'\x60]""", question)
        name = quoted.group(1).strip() if quoted else ""
        args: Dict[str, Any] = {}
        count_requested = bool(re.search(
            r"\b(?:bao nhieu|how many|count|dem|so luong|tong so|total)\s+"
            r"(?:(?:my|the|all|cac|nhung|so)\s+)*(?:tai lieu|hoc lieu|files?|documents?)\b",
            text,
        ))
        list_requested = bool(re.search(
            r"\b(?:liet ke|danh sach|list|show|co nhung)\s+"
            r"(?:(?:my|the|all|cac|nhung|toi|tat ca|top|day du|full)\s+|\d{1,3}\s+)*"
            r"(?:ten\s+(?:cua\s+)?)?(?:tai lieu|hoc lieu|files?|documents?)\b",
            text,
        )) or bool(re.search(
            r"\b(?:liet ke|danh sach|list|show)\s+(?:day du\s+|full\s+)?"
            r"(?:ten|names?)\s+(?:cua\s+)?(?:chung|them|those|them)\b",
            text,
        ))
        if count_requested and list_requested:
            count_args: Dict[str, Any] = {}
            if re.search(r"\b(san sang|ready)\b", text):
                count_args["status"] = "READY"
            return [
                self._validated_call("count_documents", count_args),
                self._validated_call("list_documents", {"limit": limit}),
            ]
        if count_requested:
            tool = "count_documents"
            if re.search(r"\b(san sang|ready)\b", text):
                args["status"] = "READY"
        elif re.search(r"\b(thong ke|statistics|stats|bao cao)\b", text):
            tool = "get_document_stats"
        elif re.search(r"\b(moi nhat|gan day|recent|latest|moi upload)\b", text):
            tool, args = "get_recent_documents", {"limit": limit}
        elif re.search(r"\b(thong tin|chi tiet|metadata|info|details)\b", text):
            if not name:
                return []
            tool, args = "get_document_info", {"title": name}
        elif re.search(r"\b(doc|mo|read|open|chunks?)\b", text):
            read_command = re.match(
                r"^(?:(?:hay|vui long|please|giup toi|cho toi)\s+)*"
                r"(?:doc|mo|read|open|show\s+chunks?)\b", text,
            )
            # Mentioning reading inside an analysis/delegation request is not a file-open command.
            if not read_command:
                return []
            if not name:
                match = re.search(r"\b(?:tài liệu|tai lieu|học liệu|hoc lieu|files?|documents?)\b\s+(.+)", question, re.I)
                name = match.group(1).strip(" ?.") if match else ""
                if len(name) > 120 or len(name.split()) > 12 or re.search(r"[,;:\n]", name):
                    return []
            if not name:
                return []
            tool, args = "get_document_chunks", {"title": name, "limit": 8}
        elif re.search(r"\b(tim|search|find)\b", text):
            if re.search(r"\b(doan|trich doan|noi dung|passages?|content)\b", text):
                content_query = name
                if not content_query:
                    match = re.search(r"\b(?:nói về|noi ve|about)\b\s+(.+)", question, re.I)
                    content_query = match.group(1).strip(" ?.") if match else ""
                if content_query:
                    return [self._validated_call("search_document_content", {"query": content_query, "limit": limit})]
            if not name:
                match = re.search(r"\b(tài liệu|tai lieu|học liệu|hoc lieu|files?|documents?)\b\s*(?:về|ve|about|named|tên|ten)?\s*(.+)", question, re.I)
                name = match.group(2).strip(" ?.") if match else ""
            if not name:
                return []
            tool, args = "search_documents", {"query": name, "limit": limit}
        elif list_requested:
            tool, args = "list_documents", {"limit": limit}
        else:
            return []
        return [self._validated_call(tool, args)]

    def _select_tool_call(self, question: str) -> Optional[Dict[str, Any]]:
        calls = self._select_tool_calls(question)
        return calls[0] if calls else None

    async def should_use_function_calling(self, question: str) -> bool:
        return bool(self._select_tool_calls(question)) and await _workspace_allows_tools(self.session, self.workspace_id)

    async def process_question(
        self, question: str, *, user_id: Optional[UUID] = None,
        document_ids: Optional[list[UUID]] = None,
        model: Optional[str] = None, output_language: Optional[str] = None,
        conversation_id: Optional[UUID] = None, trace_id: Optional[str] = None,
        request_id: Optional[UUID] = None, idempotency_key: Optional[str] = None,
        defer_side_effects: bool = False,
    ) -> Dict[str, Any]:
        language = output_language if output_language in {"vi", "en"} else tool_request_language(question)
        calls = self._select_tool_calls(question)
        no_op = {"answer": None, "used_function_calling": False, "tool_calls": [], "usage": None}
        if not calls:
            return no_op
        if len(calls) > 4:
            return {
                **no_op, "used_function_calling": True, "short_circuit": True,
                "answer": "Bạn hãy chia yêu cầu thành tối đa 4 tác vụ mỗi lần." if language == "vi" else "Please request up to four study tasks at a time.",
            }
        try:
            allowed = await asyncio.wait_for(self.should_use_function_calling(question), timeout=3.0)
        except Exception:
            logger.exception("Tool policy lookup failed")
            allowed = False
            await self.session.rollback()
        if not allowed:
            return {
                **no_op, "used_function_calling": True, "short_circuit": True,
                "answer": "Hiện chưa thể sử dụng công cụ trong không gian này." if language == "vi" else "Tools are currently unavailable in this workspace.",
            }
        outcomes, contexts, citations = [], [], []
        for call in calls:
            name, arguments = call["tool_name"], dict(call["arguments"])
            if name == "create_study_artifact":
                from app.services.tools.tool_presentation import study_title
                arguments.update({
                    "document_ids": [str(value) for value in document_ids] if document_ids is not None else None,
                    "model": model, "output_language": language,
                    "title": study_title(arguments["artifact_type"], language),
                })
                identity = {
                    "workspace": str(self.workspace_id), "user": str(user_id),
                    "conversation": str(conversation_id), "arguments": arguments,
                    "client_request": idempotency_key or "",
                }
                digest = hashlib.sha256(json.dumps(identity, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:48]
                arguments["idempotency_key"] = f"chat-study-{digest}"
            if name in {"get_document_info", "get_document_chunks", "search_document_content"}:
                arguments["document_ids"] = [str(value) for value in document_ids] if document_ids is not None else None
            started = time.monotonic()
            try:
                result = await asyncio.wait_for(
                    execute_tool(tool_name=name, arguments=arguments, session=self.session, workspace_id=self.workspace_id,
                                 user_id=user_id, parent_trace_id=trace_id, conversation_id=conversation_id,
                                 defer_side_effects=defer_side_effects),
                    timeout=15.0 if name == "create_study_artifact" else 7.0,
                )
            except Exception as error:
                if self.session.in_transaction():
                    await self.session.rollback()
                logger.exception("Tool execution failed: %s", name)
                result = {
                    "status": "ERROR", "title": arguments.get("title"),
                    "error_code": "TOOL_TIMEOUT" if isinstance(error, asyncio.TimeoutError) else
                                  "STUDY_TASK_CREATION_FAILED" if name == "create_study_artifact" else "TOOL_EXECUTION_FAILED",
                }
            if name != "create_study_artifact":
                result.setdefault("evidence", {
                    "kind": "workspace_database",
                    "workspace_id": str(self.workspace_id),
                    "observed_at": datetime.now(timezone.utc).isoformat(),
                    "citation_policy": "chunk_citations" if name in _CONTEXT_TOOLS else "database_provenance",
                })
            empty = result.get("found") is False or result.get("total") == 0
            outcome = "error" if result.get("error_code") else "empty" if empty else "success"
            outcomes.append({"tool": name, "arguments": arguments, "result": result,
                             "outcome": outcome, "duration_ms": round((time.monotonic() - started) * 1000)})
            if name in _CONTEXT_TOOLS and result.get("context") and not result.get("error_code"):
                contexts.append(result["context"])
                citations.extend(result.get("citations") or [])
        presentable_outcomes = [
            item for item in outcomes
            if item["tool"] not in _CONTEXT_TOOLS
            or not item["result"].get("context")
            or item["result"].get("error_code")
        ]
        if presentable_outcomes:
            from app.services.tools.tool_presentation import format_tool_batch_answer
            answer = format_tool_batch_answer(presentable_outcomes, language)
        else:
            answer = None
        return {
            "answer": answer,
            "used_function_calling": True, "short_circuit": bool(answer),
            "context": "\n\n".join(contexts), "citations": citations,
            "output_language": language,
            "tool_calls": outcomes, "usage": {"prompt_tokens": 0, "completion_tokens": 0},
        }
