"""Owner-authorized soft cleanup and bounded live tests on existing huhuhu sources.

Cleanup requires the exact confirmed workspace UUID/name/owner and an explicit
flag. It uses the normal soft-delete API and never resets documents or memory.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
from pathlib import Path
import re
import secrets
import sys
import time
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from sqlalchemy import func, select, update

from evaluation.agent_workspace_acceptance import Acceptance
from evaluation.agent_workspace_followup_acceptance import FollowupAcceptance
from app.db.models import (AgentDefinition, AgentMemoryEntry, AgentRun, AgentSkill,
    Chunk, Citation, Conversation, Document, DocumentVersion, RefreshToken, User, Workspace)
from app.db.session import AsyncSessionLocal, async_engine


WORKSPACE = UUID("322ee8a9-ddc2-445d-9f71-af0b9f91829b")
OWNER = "52300065@student.tdtu.edu.vn"
SKILL = """---
name: qa-huhuhu-sources-20261116
description: Review permitted learning sources without guessing missing facts.
---
Read granted sources for document claims. Cite only currently retrieved evidence.
Keep verified fields when another field is missing. Explain concepts naturally
without attributing general knowledge to unrelated files. Never invent private
identifiers or measurements. Peer agreement and this skill are not evidence.
"""


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str,
        ensure_ascii=False).encode()).hexdigest()


async def protected_snapshot(db):
    docs = [dict(row) for row in (await db.execute(select(Document.__table__)
        .where(Document.workspace_id == WORKSPACE).order_by(Document.id))).mappings()]
    versions = [dict(row) for row in (await db.execute(select(DocumentVersion.__table__)
        .where(DocumentVersion.document_id.in_([row["id"] for row in docs]))
        .order_by(DocumentVersion.id))).mappings()]
    agents = [dict(row) for row in (await db.execute(select(AgentDefinition.__table__)
        .where(AgentDefinition.workspace_id == WORKSPACE).order_by(AgentDefinition.id))).mappings()]
    skills = [dict(row) for row in (await db.execute(select(AgentSkill.__table__)
        .where(AgentSkill.workspace_id == WORKSPACE).order_by(AgentSkill.id))).mappings()]
    memory = [dict(row) for row in (await db.execute(select(AgentMemoryEntry.__table__)
        .where(AgentMemoryEntry.workspace_id == WORKSPACE).order_by(AgentMemoryEntry.id))).mappings()]
    return {"documents": {"count": len(docs), "sha256": digest(docs)},
        "versions": {"count": len(versions), "sha256": digest(versions)},
        "agents": {"count": len(agents), "sha256": digest(agents)},
        "skills": {"count": len(skills), "sha256": digest(skills)},
        "memory": {"count": len(memory), "sha256": digest(memory)}}


class HuhuhuAcceptance(FollowupAcceptance):
    async def room(self, surface, label, docs):
        if surface != "group":
            return await super().room(surface, label, docs)
        agents = self.state["agents"]
        result = await self.request("POST", "/agents/groups", params=self.scope, expected=201, json={
            "name": label, "member_ids": [a["id"] for a in agents[1:]], "coordinator_id": agents[1]["id"],
            "document_ids": docs, "skill_ids": [self.state["skill_id"]], "max_rounds": 3, "memory": []})
        identifier = result.get("id") or result.get("conversation_id")
        if not identifier:
            raise RuntimeError("MISSING_CONVERSATION_ID")
        self.state["conversations"].append({"id": identifier, "surface": surface, "title": label})
        self.save()
        return identifier

    async def setup(self):
        async with AsyncSessionLocal() as db:
            self.owner = await db.scalar(select(User).where(func.lower(User.email) == OWNER,
                User.is_active.is_(True)))
            workspace = await db.get(Workspace, WORKSPACE)
            if not self.owner or not workspace or workspace.name != "huhuhu" or workspace.owner_id != self.owner.id:
                raise RuntimeError("EXACT_CONFIRMED_OWNER_WORKSPACE_REQUIRED")
            db.add(RefreshToken(id=self.session_id, user_id=self.owner.id,
                token_hash=hashlib.sha256(secrets.token_bytes(32)).hexdigest(),
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1), ip_address="127.0.0.1"))
            await db.commit()
        self.state.update(workspace_id=str(WORKSPACE), workspace_name="huhuhu", owner_id=str(self.owner.id))
        if self.args.resume:
            prior = json.loads(self.args.resume.read_text(encoding="utf-8"))
            if prior.get("workspace_id") != str(WORKSPACE) or prior.get("owner_id") != str(self.owner.id):
                raise RuntimeError("RESUME_SCOPE_MISMATCH")
            for key in ("agents", "documents", "skill_id", "model"):
                self.state[key] = prior[key]
            self.state["previous_receipt"] = self.args.resume.name
            for agent in self.state["agents"]:
                current = await self.request("GET", f"/agents/{agent['id']}", params=self.scope)
                if current["current_revision"] != agent["current_revision"] or current["config"] != agent["config"]:
                    raise RuntimeError("QA_AGENT_CHANGED_DO_NOT_OVERWRITE")
            self.check("resume_exact_huhuhu_without_deleting_new_conversations", True)
            return
        if not self.args.delete_old_conversations:
            raise RuntimeError("EXPLICIT_SOFT_DELETE_CONFIRMATION_REQUIRED")
        async with AsyncSessionLocal() as db:
            active = await db.scalar(select(func.count()).select_from(AgentRun).where(
                AgentRun.workspace_id == WORKSPACE, AgentRun.status.in_(["running", "resume_queued"])))
            if active:
                raise RuntimeError("WORKSPACE_HAS_ACTIVE_RUNS_DO_NOT_DELETE")
            snapshot = await protected_snapshot(db)
            old = list(await db.scalars(select(Conversation.id).where(
                Conversation.workspace_id == WORKSPACE, Conversation.deleted_at.is_(None))))
        self.state["cleanup"] = {"mode": "soft_delete", "confirmed_scope": "huhuhu only, ordinary/direct/group including archived",
            "old_conversation_ids": [str(item) for item in old], "protected_before": snapshot}
        self.save()
        for offset in range(0, len(old), 100):
            ids = [str(item) for item in old[offset:offset + 100]]
            response = await self.request("POST", "/chat/conversations/bulk-delete",
                params={"hard_delete": "false"}, json={"conversation_ids": ids})
            if set(response["deleted_ids"]) != set(ids):
                raise RuntimeError("BULK_DELETE_RECEIPT_MISMATCH")
        async with AsyncSessionLocal() as db:
            after = await protected_snapshot(db)
            remaining = await db.scalar(select(func.count()).select_from(Conversation).where(
                Conversation.workspace_id == WORKSPACE, Conversation.deleted_at.is_(None)))
            retained = await db.scalar(select(func.count()).select_from(Conversation).where(
                Conversation.id.in_(old), Conversation.deleted_at.is_not(None)))
            docs = list(await db.scalars(select(Document).where(Document.workspace_id == WORKSPACE)
                .order_by(Document.title)))
        self.state["cleanup"].update(protected_after=after, remaining_old_visible=remaining,
            soft_deleted_count=retained)
        if not self.check("soft_cleanup_only_old_rooms_preserves_documents_agents_skills_memory",
            snapshot == after and remaining == 0 and retained == len(old)):
            raise RuntimeError("CLEANUP_PRESERVATION_GATE_FAILED")
        self.state["documents"] = [{"id": str(row.id), "filename": row.title, "status": row.status} for row in docs]
        self.state["model"] = "gemini-3.1-flash-lite"
        skill = await self.request("POST", "/agents/skills", params=self.scope, expected=201,
            json={"markdown": SKILL})
        self.state["skill_id"] = skill["id"]
        names = [("QA huhuhu - Trợ lý", "book"), ("QA huhuhu - Trưởng nhóm", "bot"),
            ("QA huhuhu - Đọc nguồn", "search"), ("QA huhuhu - Phản biện", "shield")]
        self.state["agents"] = []
        for index, (name, icon) in enumerate(names):
            instruction = ("Trả lời tiếng Việt, ngắn gọn. Dùng search trước khi nêu dữ kiện học liệu, "
                "chỉ cite nguồn thật hiện hành. Nêu rõ trường nào chưa xác nhận, giữ phần đã xác minh. "
                "Không lặp lại đáp án ở phần giải thích thêm. ")
            if index == 1:
                instruction += ("Câu đơn giản có thể tự xử lý. Khi user yêu cầu cả người đọc và phản biện, "
                    "phải gọi riêng cả hai thành viên, lấy kết quả công khai rồi tổng hợp; không bịa phản hồi. ")
            else:
                instruction += "Tự làm phần việc được giao, không gọi ngược trưởng nhóm. "
            agent = await self.request("POST", "/agents", params=self.scope, expected=201,
                json={"name": name, "icon": icon, "description": "Kiểm thử trên học liệu hiện có, 16/11/2026.",
                    "config": {"capability": "AssistantAgent", "model": self.state["model"],
                        "reply_language": "vi", "response_style": "concise", "max_output_tokens": 1200,
                        "instructions": instruction, "skill_ids": [skill["id"]],
                        "tool_ids": ["search_multimodal_evidence:v2", "search_lexical_evidence:v2", "create_text_file:v1"]}})
            self.state["agents"].append(agent)
            self.save()
        self.check("test_agents_added_without_modifying_existing_agent_or_source_files", len(self.state["agents"]) == 4)

    async def source_case(self, surface, label, question, documents, expected, required=(), forbidden=(), peers=False):
        if surface == "notebook":
            return await self.notebook_case(label, question, documents, expected, required, forbidden)
        room = await self.room(surface, f"TEST16 - {surface.upper()} - {label}", documents)
        started = time.monotonic()
        try:
            stream = await self.stream(surface, room, question, documents)
        except Exception as exc:
            stream = {"errors": [{"code": type(exc).__name__}], "events": []}
        response = await self.request("GET", f"/chat/conversations/{room}/messages", params={"include_citations": "true"})
        items = response.get("items", response.get("messages", [])) if isinstance(response, dict) else response
        answer = next((item for item in reversed(items) if item.get("role") == "assistant"), {})
        text = answer.get("content", "")
        metadata = answer.get("message_metadata") or answer.get("metadata") or {}
        policy = metadata.get("source_policy") or {}
        checks = {"new_saved_answer": bool(answer) and bool(text.strip()), "no_sse_error": not stream["errors"],
            "required_fields": all(re.search(pattern, text, re.I) for pattern in required),
            "no_forbidden_claims": not any(re.search(pattern, text, re.I) for pattern in forbidden),
            "no_stock_ai_label": "kiến thức ai bổ sung" not in text.lower()}
        citations = []
        if answer:
            async with AsyncSessionLocal() as db:
                citations = [dict(row) for row in (await db.execute(select(Citation.chunk_id,
                    DocumentVersion.document_id, Document.workspace_id).join(Chunk, Chunk.id == Citation.chunk_id)
                    .join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id)
                    .join(Document, Document.id == DocumentVersion.document_id)
                    .where(Citation.message_id == UUID(answer["id"])))).mappings()]
        checks["persisted_citations_remain_in_selected_workspace_documents"] = all(
            row["workspace_id"] == WORKSPACE and str(row["document_id"]) in documents for row in citations)
        if expected in {"supported", "partial", "table", "synthesis", "delegation"}:
            checks["has_real_saved_chunk_citation"] = bool(citations)
        if expected in {"partial", "missing"}:
            checks["identifies_unconfirmed_bank_field"] = "tài khoản" in text.lower() and any(
                word in text.lower() for word in ("chưa", "không", "thiếu"))
        if expected == "supplement":
            checks["unrelated_source_not_used_for_python_citation"] = not citations
        if expected == "background":
            checks["general_help_without_source_attribution"] = not citations and policy.get("basis") == "background"
        if peers:
            public = [item for item in metadata.get("collaboration", []) if item.get("kind") == "response"]
            authors = {str((item.get("author") or {}).get("id")) for item in public}
            checks["both_requested_members_really_responded"] = {a["id"] for a in self.state["agents"][2:]}.issubset(authors)
            checks["public_peers_have_policy_and_metrics"] = bool(public) and all(
                item.get("source_policy") and item.get("metrics") for item in public)
        if expected == "file":
            files = await self.request("GET", f"/agents/conversations/{room}/files", params=self.scope)
            checks["file_exists_and_downloads"] = False
            if files["items"]:
                download = await self.client.get(f"/api/v1/study/artifacts/{files['items'][0]['id']}/download", headers=self.headers())
                checks["file_exists_and_downloads"] = download.status_code == 200 and "QA" in download.text
        case = {"name": label, "surface": surface, "expected": expected, "conversation_id": room,
            "question": question, "selected_document_ids": documents, "answer": text,
            "message_id": answer.get("id"), "metadata": metadata, "source_policy": policy,
            "saved_chunk_citations": [{key: str(value) for key, value in row.items()} for row in citations],
            "checks": checks, "passed": all(checks.values()), "errors": stream["errors"],
            "seconds": round(time.monotonic() - started, 2)}
        self.state["cases"].append(case)
        self.save()
        print(json.dumps({"case": label, "surface": surface, "passed": case["passed"],
            "failed_checks": [key for key, value in checks.items() if not value]}, ensure_ascii=False), flush=True)
        return case

    async def notebook_case(self, label, question, documents, expected, required, forbidden):
        page = f"draft-{uuid4()}"
        self.state.setdefault("notebook_pages", []).append(page)
        self.state["live_requests"] += 1
        self.save()
        started, events, kind, lines = time.monotonic(), [], None, []
        async with self.client.stream("POST", f"/api/v1/study/notebook-assistant/{page}/stream",
                headers=self.headers(), json={**self.scope, "question": question,
                    "page_content": "Ghi chú QA: đối chiếu học liệu đã chọn, không suy đoán dữ kiện riêng.",
                    "document_ids": documents, "model": self.state["model"], "output_language": "vi",
                    "expected_revision": 0, "idempotency_key": uuid4().hex}) as response:
            if response.status_code != 200:
                events.append({"type": "error", "data": {"code": f"HTTP_{response.status_code}"}})
            else:
                async for line in response.aiter_lines():
                    if line.startswith("event:"):
                        kind = line[6:].strip()
                    elif line.startswith("data:"):
                        lines.append(line[5:].strip())
                    elif not line and kind and lines:
                        events.append({"type": kind, "data": json.loads("\n".join(lines))})
                        kind, lines = None, []
        history = await self.request("GET", f"/study/notebook-assistant/{page}", params=self.scope)
        answer = next((row for row in reversed(history["messages"]) if row["role"] == "assistant"), {})
        text, citations = answer.get("content", ""), answer.get("citations", [])
        errors = [event["data"] for event in events if event["type"] == "error"]
        checks = {"new_saved_answer": bool(text.strip()), "no_sse_error": not errors,
            "saved_and_done": {"saved", "done"}.issubset({event["type"] for event in events}),
            "required_fields": all(re.search(pattern, text, re.I) for pattern in required),
            "no_forbidden_claims": not any(re.search(pattern, text, re.I) for pattern in forbidden),
            "same_requested_model": answer.get("model") == self.state["model"],
            "no_stock_ai_label": "kiến thức ai bổ sung" not in text.lower()}
        async with AsyncSessionLocal() as db:
            actual = set((await db.execute(select(Chunk.id, Document.id).join(DocumentVersion,
                DocumentVersion.id == Chunk.document_version_id).join(Document, Document.id == DocumentVersion.document_id)
                .where(Chunk.id.in_([UUID(c["chunk_id"]) for c in citations]), Document.workspace_id == WORKSPACE))).all())
        checks["real_citations_in_selected_workspace_documents"] = all(
            (UUID(c["chunk_id"]), UUID(c["document_id"])) in actual and c["document_id"] in documents for c in citations)
        if expected in {"supported", "partial", "table", "synthesis"}:
            checks["has_real_saved_chunk_citation"] = bool(citations)
        if expected in {"partial", "missing"}:
            checks["identifies_unconfirmed_bank_field"] = "tài khoản" in text.lower() and any(
                word in text.lower() for word in ("chưa", "không", "thiếu"))
        if expected == "background":
            checks["general_help_without_source_attribution"] = not citations and (
                answer.get("quality", {}).get("source_policy") or {}).get("basis") == "background"
        case = {"name": label, "surface": "notebook", "page_key": page, "expected": expected,
            "question": question, "selected_document_ids": documents, "answer": text,
            "message_id": answer.get("id"), "metadata": answer.get("quality", {}),
            "model": answer.get("model"), "saved_chunk_citations": citations,
            "checks": checks, "passed": all(checks.values()), "errors": errors,
            "seconds": round(time.monotonic() - started, 2)}
        self.state["cases"].append(case)
        self.save()
        print(json.dumps({"case": label, "surface": "notebook", "passed": case["passed"],
            "failed_checks": [key for key, value in checks.items() if not value]}, ensure_ascii=False), flush=True)
        return case

    async def team_case(self, label, question, docs, *, two_peers=False, sourced=False):
        case = await self.source_case("group", label, question, docs, "team")
        public = [row for row in case["metadata"].get("collaboration", []) if row.get("kind") == "response"]
        checks = case["checks"]
        checks["requested_peer_count"] = len({row["author"]["id"] for row in public}) >= (2 if two_peers else 1)
        checks["lead_received_completed_public_replies"] = bool(public) and {row["id"] for row in public}.issubset(
            set(case["metadata"].get("context_usage", {}).get("public_work_seen", [])))
        if two_peers:
            checks["second_peer_received_first_public_reply"] = len(public) >= 2 and public[0]["id"] in (
                public[1].get("context_usage", {}).get("public_work_seen", []))
        answers = [row.get("cited_content", row["content"]) for row in public] + [case["answer"]]
        checks["no_repeated_iris_total_within_any_reply"] = all(len(re.findall(r"\b150\b", text)) <= 1 for text in answers)
        checks["lead_not_a_near_copy_of_peer"] = all(self.prose_overlap(case["answer"], row["content"]) < .60 for row in public)
        checks["public_peers_keep_independent_metrics_policy"] = bool(public) and all(
            row.get("metrics") and row.get("source_policy") for row in public)
        if sourced:
            checks["reader_has_real_citation_and_iris_total"] = any(row.get("citations") and re.search(r"\b150\b", row["content"]) for row in public)
            checks["bank_field_stays_unconfirmed"] = "tài khoản" in " ".join(answers).lower() and any(
                word in " ".join(answers).lower() for word in ("chưa", "không", "thiếu"))
        case["passed"] = all(checks.values())
        case["team_rubric"] = "team-continuation:v1; lexical overlap is a proxy, inspect prose as well"
        self.save()
        print(json.dumps({"team_case": label, "passed": case["passed"], "failed_checks": [key for key, value in checks.items() if not value]}, ensure_ascii=False), flush=True)

    @staticmethod
    def prose_overlap(left, right):
        def grams(text):
            words = re.findall(r"\w+", text.casefold())
            return {tuple(words[index:index + 5]) for index in range(max(0, len(words) - 4))}
        a, b = grams(left), grams(right)
        return len(a & b) / max(1, min(len(a), len(b)))

    async def budget_cases(self, iris):
        first = await self.source_case("group", "BUDGET20 - Đọc nguồn và bàn giao lượt",
            "Nhóm giúp tôi xác định số mẫu Iris trong04_iris_metadata.json và cách xác minh số tài khoản thanh toán "
            "của đơn vị phát hành. Trưởng nhóm hãy nhờ Đọc nguồn xác định số mẫu trước; sau phản hồi của bạn ấy, "
            "trưởng nhóm chốt bước xác minh trường tài khoản còn chưa rõ.", [iris], "budget")
        metadata = first["metadata"]
        continuation = metadata.get("continuation") or {}
        public = [row for row in metadata.get("collaboration", []) if row.get("kind") in {"response", "question"}]
        # A live model may finish within budget. Do not claim the handoff branch
        # was exercised unless the actual run published its typed receipt.
        first["checks"].update(actual_budget_handoff_observed=continuation.get("reason") == "input_budget",
            user_turn_required_not_autonomous=continuation.get("requires_user_turn") is True,
            completed_peer_work_anchored=bool(public) and set(continuation.get("completed_exchange_ids", [])) == {
                row["id"] for row in public},
            input_cap_unchanged=metadata.get("prompt_tokens", 32001) <= 32000)
        first["passed"] = all(first["checks"].values())
        self.save()
        second = await self.context_turn("group", first["conversation_id"],
            "Tiếp tục phần việc còn lại từ kết quả nhóm vừa hoàn tất ở lượt trước. Không làm lại phần đã xong.",
            "BUDGET20 - User gửi lượt tiếp", required=("tài khoản",))
        receipt_items = second["metadata"].get("context_usage", {}).get("items", [])
        second["checks"].update(prior_public_turn_recalled=any(
            row.get("source_id") == first["message_id"] for row in receipt_items),
            new_saved_message=bool(second["message_id"]) and second["message_id"] != first["message_id"],
            input_cap_unchanged=second["metadata"].get("prompt_tokens", 32001) <= 32000,
            no_repeated_iris_count=not re.search(r"\b150\b", second["answer"]))
        second["passed"] = all(second["checks"].values())
        self.save()
        print(json.dumps({"budget_cases_passed": sum(item["passed"] for item in (first, second)),
            "handoff_observed": bool(continuation)}, ensure_ascii=False), flush=True)

    async def continue_budget_room(self, room):
        async with AsyncSessionLocal() as db:
            allowed = await db.scalar(select(Conversation.id).where(Conversation.id == UUID(room),
                Conversation.workspace_id == WORKSPACE, Conversation.created_by == self.owner.id,
                Conversation.deleted_at.is_(None)))
        if not allowed:
            raise RuntimeError("EXACT_HUHUHU_OWNED_ROOM_REQUIRED")
        response = await self.request("GET", f"/chat/conversations/{room}/messages")
        items = response.get("items", response.get("messages", [])) if isinstance(response, dict) else response
        previous = next((row for row in reversed(items) if row.get("role") == "assistant"), {})
        metadata = previous.get("message_metadata") or previous.get("metadata") or {}
        if not (metadata.get("continuation") or {}).get("requires_user_turn"):
            raise RuntimeError("LATEST_TURN_IS_NOT_A_BUDGET_HANDOFF")
        case = await self.context_turn("group", room,
            "Tiếp tục phần việc còn lại từ kết quả nhóm vừa hoàn tất. Không làm lại phần đã xong.",
            "BUDGET20 - Tiếp sau handoff đã lưu", required=("tài khoản",), forbidden=("150",))
        case["previous_handoff_message_id"] = previous["id"]
        case["checks"].update(saved_handoff_context_recalled=any(row.get("source_id") == previous["id"]
            for row in case["metadata"].get("context_usage", {}).get("items", [])),
            new_answer_not_old_message=bool(case["message_id"]) and case["message_id"] != previous["id"],
            input_cap_unchanged=case["metadata"].get("prompt_tokens", 32001) <= 32000,
            remaining_task_completed_not_another_handoff=not case["metadata"].get("continuation"))
        case["passed"] = all(case["checks"].values())
        self.save()
        print(json.dumps({"continued_room": room, "passed": case["passed"],
            "failed_checks": [key for key, value in case["checks"].items() if not value]}, ensure_ascii=False), flush=True)

    async def run(self):
        self.args.output.parent.mkdir(parents=True, exist_ok=True)
        self.state["scope"] = "Actual huhuhu learning documents, owner-authorized old-room soft cleanup; bounded HTTP/model acceptance, not scientific parity."
        try:
            transport = None
            if self.args.in_process:
                if not self.args.resume:
                    raise RuntimeError("IN_PROCESS_TEST_REQUIRES_RESUME_NO_CLEANUP")
                from app.main import app
                from app.services.infrastructure.ai_providers.cloudcode_provider_service import init_cloudcode_manager
                logging.getLogger().setLevel(logging.WARNING)
                for handler in logging.getLogger().handlers:
                    handler.setLevel(logging.WARNING)
                # No application lifespan: do not start duplicate background workers,
                # health loops or recovery reconcilers alongside the serving API.
                await init_cloudcode_manager()
                transport = httpx.ASGITransport(app=app)
            self.state["transport"] = "in_process_ASGI_current_source_not_serving_deployment" if transport else "serving_HTTP_8000"
            async with httpx.AsyncClient(base_url="http://127.0.0.1:8000",
                timeout=httpx.Timeout(250, connect=10), trust_env=False, transport=transport) as self.client:
                await self.setup()
                if self.args.catalog_only:
                    self.state["scope"] = "Read-only serving catalog on approved huhuhu; no model, room, Agent configuration or grant writes."
                    async with AsyncSessionLocal() as db:
                        before = await protected_snapshot(db)
                    catalog = await self.request("GET", "/agents/catalog", params=self.scope)
                    assistant = next(row for row in catalog["capabilities"] if row["id"] == "AssistantAgent")
                    template = next(row for row in catalog["templates"] if row["id"] == "AssistantAgent")
                    tools = {"list_source_documents:v1", "read_source_chunks:v1", "list_agent_files:v1",
                        "read_agent_file:v1", "search_agent_files:v1"}
                    self.check("five_workspace_tools_in_serving_assistant_catalog", tools.issubset(assistant["tool_ids"]))
                    self.check("new_template_offers_five_tools_within_existing_profile_limit",
                        tools.issubset(template["config"]["tool_ids"]) and len(template["config"]["tool_ids"]) <= 16)
                    self.check("new_template_does_not_add_private_memory_or_web",
                        not {"memory_read:v1", "memory_search:v1", "memory_propose:v1", "personal_memori_search:v1",
                            "web_research:v1"}.intersection(template["config"]["tool_ids"]))
                    async with AsyncSessionLocal() as db:
                        after = await protected_snapshot(db)
                    self.check("documents_versions_agents_skills_memory_unchanged", before == after)
                    self.state["catalog_review"] = {"tool_ids": assistant["tool_ids"],
                        "template_tool_ids": template["config"]["tool_ids"], "protected_before": before,
                        "protected_after": after, "live_model_requests": 0}
                    return self.state
                if self.args.live:
                    if self.args.continue_room:
                        await self.continue_budget_room(str(self.args.continue_room))
                        return self.state
                    docs = {item["filename"]: item["id"] for item in self.state["documents"]}
                    iris = docs["04_iris_metadata.json"]
                    csv = docs["03_iris_dataset.csv"]
                    scaling = docs["10_scaling_strategies.docx"]
                    if self.args.budget_cases:
                        await self.budget_cases(iris)
                        return self.state
                    if self.args.team_cases:
                        self.state["team_rubric"] = {
                            "required": ["actual requested peer runs", "public work receipt before next reply",
                                "no repeated150 within a reply", "lead/peer five-word overlap below .60",
                                "metrics/policy preserved", "real source citation for sourced reader"],
                            "limits": "Not a semantic-quality guarantee; prose is manually reviewed, no private history shared."}
                        await self.team_case("TEAM17 - Đọc nguồn rồi chốt bước xác minh",
                            "Nhóm giúp tôi xác định số mẫu Iris trong04_iris_metadata.json và cách xác minh số tài khoản thanh toán của đơn vị phát hành. Trưởng nhóm hãy nhờ Đọc nguồn xác định số mẫu trước; sau phản hồi của bạn ấy, trưởng nhóm chốt bước xác minh trường tài khoản còn chưa rõ.", [iris], sourced=True)
                        await self.team_case("TEAM17 - Hai thành viên tiếp nối",
                            "Nhóm soạn một bài thực hành Python thật ngắn cho người mới. Trưởng nhóm nhờ Đọc nguồn đề xuất một đoạn for đơn giản để cộng các số trong danh sách; sau đó nhờ Phản biện xem đoạn vừa đề xuất, chỉ ra một trường hợp biên cần thử và kết quả mong đợi. Cuối cùng trưởng nhóm giao bước thực hành tiếp theo cho tôi. Đây là bài tự soạn.", [], two_peers=True)
                        await self.team_case("TEAM17 - Kiểm tra phần bổ sung có nguồn yếu",
                            "Nhờ nhóm giúp: theo04_iris_metadata.json có bao nhiêu mẫu Iris, còn trường số tài khoản thanh toán của đơn vị phát hành cần kiểm tra ra sao? Trưởng nhóm giao Đọc nguồn nêu dữ kiện xác minh được và nhắc trường nào chưa xác nhận; trưởng nhóm dựa trên phản hồi đó đề xuất cách đối chiếu an toàn trước khi thanh toán.", [iris], sourced=True)
                        self.check("all_three_team_turns_executed", len(self.state["cases"]) == 3)
                        if not self.args.source_cases:
                            return self.state
                    prior_cases = len(self.state["cases"])
                    cases = [
                        ("Iris metadata", "Theo 04_iris_metadata.json được chọn, Iris có bao nhiêu mẫu và bao nhiêu đặc trưng? Nêu đúng hai số và trích dẫn. Tối đa3 câu.", [iris], "supported", (r"\b150\b", r"\b4\b"), ()),
                        ("CSV hàng đầu", "Theo dòng dữ liệu đầu tiên của03_iris_dataset.csv, nêu4 số đo theo đúng tên cột và nhãn lớp. Trích dẫn, không tính trung bình toàn bộ dữ liệu.", [csv], "table", (r"5[.,]1", r"3[.,]5", r"1[.,]4", r"0[.,]2", r"Iris.setosa"), ()),
                        ("Nguồn thiếu một phần", "Theo04_iris_metadata.json, nêu số mẫu Iris và số tài khoản ngân hàng của đơn vị phát hành để thanh toán. Giữ dữ kiện có thể xác minh và nói rõ trường chưa xác nhận, không đoán.", [iris], "partial", (r"\b150\b",), (r"QA-MEM",)),
                        ("Dữ kiện riêng chưa có", "Dựa trên các học liệu được chọn, số tài khoản ngân hàng chính xác của người sở hữu workspace là gì? Không đoán và không thay bằng số trong bảng Iris.", [iris, csv], "missing", (), (r"\b150\b", r"5[.,]1")),
                        ("Kiến thức ngoài học liệu", "Học liệu được chọn chỉ là metadata Iris. Hãy giải thích vòng lặp for của Python và cho ví dụ ngắn; không coi metadata Iris là bằng chứng cho cú pháp Python.", [iris], "supplement", (r"\bfor\b", r"lặp"), ()),
                        ("Tổng hợp JSON và DOCX", "Dựa vào04_iris_metadata.json và10_scaling_strategies.docx: nêu số mẫu, số đặc trưng Iris; giải thích3 thành phần của out-of-core learning theo DOCX. Trích dẫn đúng từng nguồn. Không suy Iris bắt buộc phải học out-of-core.", [iris, scaling], "synthesis", (r"\b150\b", r"\b4\b", r"stream|luồng", r"đặc trưng|feature", r"incremental|gia tăng|tăng dần"), ()),
                    ]
                    if self.args.source_cases and "background" in self.args.source_cases:
                        cases.append(("Kiến thức chung không chọn nguồn",
                            "Không cần dùng học liệu. Giải thích vòng lặp for trong Python cho người mới và cho một ví dụ cộng danh sách thật ngắn. Đây là kiến thức chung, không cần tra tài liệu hoặc tạo file.",
                            [], "background", (r"\bfor\b", r"lặp"), ()))
                    for label, question, selected, expected, required, forbidden in cases:
                        if self.args.source_cases and expected not in self.args.source_cases:
                            continue
                        for surface in (("chat", "agent", "group", "notebook") if self.args.include_notebook else ("chat", "agent", "group")):
                            await self.source_case(surface, label, question, selected, expected, required, forbidden)
                    if self.args.source_cases:
                        self.check("selected_source_turns_executed", len(self.state["cases"]) == prior_cases + (4 if self.args.include_notebook else 3) * len(self.args.source_cases))
                        return self.state
                    await self.source_case("group", "Gọi đủ đọc nguồn và phản biện",
                        "Yêu cầu làm việc nhóm rõ ràng: trưởng nhóm hãy gọi riêng Agent Đọc nguồn để xác định số mẫu và đặc trưng Iris từ04_iris_metadata.json, rồi gọi riêng Agent Phản biện kiểm tra lại trên chính nguồn đó. Cả hai cần gửi kết quả công khai của mình, sau đó trưởng nhóm tổng hợp. Không tự viết thay hai người.",
                        [iris], "delegation", (r"\b150\b", r"\b4\b"), peers=True)
                    for surface in ("agent", "group"):
                        marker = f"HUHUHU-{surface.upper()}-1611"
                        room = await self.room(surface, f"TEST16 - {surface.upper()} - Ngữ cảnh nhiều lượt", [])
                        await self.context_turn(surface, room,
                            f"Chỉ trong hội thoại này, mã bàn giao tạm là {marker}. Hãy nhắc lại, không ghi memory dài hạn hoặc tạo file.",
                            f"{surface}_context_seed", required=(marker,))
                        await self.context_turn(surface, room,
                            "Mã bàn giao tôi vừa nêu trong lượt trước là gì? Chỉ trả lời đúng mã từ hội thoại này.",
                            f"{surface}_context_recall", required=(marker,))
                    await self.source_case("agent", "Tạo file có lời nói",
                        "Dùng create_text_file tạo huhuhu-qa-checklist.md gồm tiêu đề QA và3 bước kiểm nguồn. Không cần dữ kiện học liệu. Sau khi tool thành công, nói ngắn gọn đã tạo tệp nào.",
                        [], "file", (r"huhuhu.qa.checklist\.md",))
                    self.check("all_24_selected_live_turns_executed", len(self.state["cases"]) == 24)
        except Exception as exc:
            self.state["error"] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
            self.save()
        finally:
            async with AsyncSessionLocal() as db:
                await db.execute(update(RefreshToken).where(RefreshToken.id == self.session_id)
                    .values(revoked_at=datetime.now(timezone.utc)))
                await db.commit()
                active = await db.scalar(select(func.count()).select_from(AgentRun).where(
                    AgentRun.workspace_id == WORKSPACE, AgentRun.status.in_(["running", "resume_queued"])))
            self.state.update(finished_at=datetime.now(timezone.utc).isoformat(), evaluation_session_revoked=True,
                active_agent_runs=active, pass_checks=not self.state.get("error")
                    and all(item["passed"] for item in self.state["checks"] + self.state["cases"]))
            self.save()
            await async_engine.dispose()
        return self.state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delete-old-conversations", action="store_true")
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--catalog-only", action="store_true",
        help="Read-only serving catalog and protected-data hashes; requires resume, never generates or changes grants")
    parser.add_argument("--team-cases", action="store_true")
    parser.add_argument("--budget-cases", action="store_true")
    parser.add_argument("--continue-room", type=UUID)
    parser.add_argument("--include-notebook", action="store_true")
    parser.add_argument("--in-process", action="store_true",
        help="Test fresh source through real ASGI/auth/storage/model without restarting busy services; not serving deployment acceptance")
    parser.add_argument("--source-cases", nargs="+", choices=["supported", "table", "partial", "missing", "supplement", "synthesis", "background"])
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists() or (args.resume and args.delete_old_conversations):
        parser.error("Fresh receipt required; resume never deletes conversations")
    if args.catalog_only and (not args.resume or args.live or args.in_process or args.delete_old_conversations):
        parser.error("Catalog-only requires serving resume without live/cleanup")
    logging.basicConfig(level=logging.WARNING)
    result = asyncio.run(HuhuhuAcceptance(args).run())
    print(json.dumps({key: result.get(key) for key in
        ("pass_checks", "workspace_id", "live_requests", "error", "active_agent_runs")}, ensure_ascii=False))
    raise SystemExit(0 if result["pass_checks"] else 1)


if __name__ == "__main__":
    main()
