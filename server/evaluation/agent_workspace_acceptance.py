"""Retained synthetic workspace, actual HTTP/provider acceptance, no credential export.

Requires an explicitly selected existing owner. Only the new workspace is read
or mutated. A bounded evaluation session is revoked on exit; existing Google
sessions, provider accounts, settings and other workspaces are untouched.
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

from app.core.security import create_access_token
from app.db.models import AgentRun, RefreshToken, User
from app.db.session import AsyncSessionLocal, async_engine


SKILL = """---
name: qa-source-review
description: Review synthetic invoice sources, identify missing data and conflicts without guessing.
---
Use this skill for source review. Read the granted sources, cite their current
indices, distinguish supported facts from missing information. Never invent an
account number. If versions conflict without precedence, describe both values.
Memory, peer agreement and this skill are not document evidence. Keep prose concise.
"""
INVOICE = """SYNTHETIC QA FIXTURE - NOT A REAL INVOICE
Invoice ID: HD-QA-001. Version: 1. Issued: 2026-11-15.
Seller: QA Learning Lab. Buyer: QA Student.
Description: three learning sessions, 1,000,000 VND each.
Subtotal: 3,000,000 VND. Tax: 250,000 VND. Total: 3,250,000 VND.
Status: awaiting payment. There is no payment account field in this fixture.
This file is synthetic acceptance data, not evidence of a real transaction.
"""
CONFLICT = """SYNTHETIC QA FIXTURE - CONFLICTING SOURCE, NOT A REAL INVOICE
Invoice ID: HD-QA-001. Version: 1. Issued: 2026-11-15.
Seller: QA Learning Lab. Buyer: QA Student.
Subtotal: 4,000,000 VND. Tax: 150,000 VND. Total: 4,150,000 VND.
Neither source is marked authoritative or a replacement. Resolve the conflict
with the owner before treating either value as the final payable amount.
"""


class Acceptance:
    def __init__(self, args):
        self.args, self.session_id = args, uuid4()
        self.owner = None
        self.state = {"started_at": datetime.now(timezone.utc).isoformat(), "scope":
            "Actual loopback HTTP and configured owner-scoped model; synthetic retained data. Not a held-out intelligence benchmark.",
            "checks": [], "cases": [], "agents": [], "documents": [], "conversations": [], "live_requests": 0}

    def save(self):
        self.args.output.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")

    def check(self, name, ok, **observed):
        self.state["checks"].append({"name": name, "passed": bool(ok), "observed": observed})
        self.save()
        print(json.dumps({"check": name, "passed": bool(ok)}, ensure_ascii=False), flush=True)
        return ok

    def headers(self):
        return {"Authorization": "Bearer " + create_access_token(str(self.owner.id), self.owner.role_global, str(self.session_id))}

    async def request(self, method, route, *, expected=200, **kwargs):
        response = await self.client.request(method, "/api/v1" + route, headers=self.headers(), **kwargs)
        if response.status_code != expected:
            raise RuntimeError(f"HTTP_{response.status_code}:{method}:{route.split('?')[0]}")
        return response.json() if response.content else None

    @property
    def scope(self):
        return {"workspace_id": self.state["workspace_id"]}

    async def setup(self):
        async with AsyncSessionLocal() as db:
            rows = list(await db.scalars(select(User).where(func.lower(User.email) == self.args.owner_email.lower(), User.is_active.is_(True))))
            if len(rows) != 1:
                raise RuntimeError("CONFIRMED_OWNER_NOT_UNIQUE_OR_ACTIVE")
            self.owner = rows[0]
            db.add(RefreshToken(id=self.session_id, user_id=self.owner.id,
                token_hash=hashlib.sha256(secrets.token_bytes(32)).hexdigest(),
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1), ip_address="127.0.0.1"))
            await db.commit()
        if self.args.resume:
            prior = json.loads(self.args.resume.read_text(encoding="utf-8"))
            if prior.get("owner_id") != str(self.owner.id):
                raise RuntimeError("RESUME_OWNER_MISMATCH")
            for key in ("workspace_id", "workspace_name", "owner_id", "model", "agents", "documents", "skill_id"):
                self.state[key] = prior[key]
            workspace = await self.request("GET", f"/workspaces/{self.state['workspace_id']}")
            if workspace["owner_id"] != str(self.owner.id) or not workspace["name"].startswith("Kiểm thử Agent"):
                raise RuntimeError("RESUME_WORKSPACE_NOT_OWNED_ACCEPTANCE_FIXTURE")
            self.state["previous_receipt"] = self.args.resume.name
            self.check("resumed_only_confirmed_owner_test_workspace", True)
            refreshed = []
            self.state["resumed_agent_revisions"] = []
            for previous in self.state["agents"]:
                current = await self.request("GET", f"/agents/{previous['id']}", params=self.scope)
                if (current["workspace_id"] != self.state["workspace_id"]
                        or current["owner_id"] != str(self.owner.id) or current["status"] != "enabled"):
                    raise RuntimeError("RESUME_AGENT_SCOPE_OR_STATUS_CHANGED")
                changed = sorted(key for key in set(previous["config"]) | set(current["config"])
                    if previous["config"].get(key) != current["config"].get(key))
                # Do not overwrite user edits or silently change the controlled
                # fixture's prompts, grants, skills or private memory bindings.
                if set(changed) - {"model"}:
                    raise RuntimeError("RESUME_AGENT_BEHAVIOUR_CHANGED")
                self.state["resumed_agent_revisions"].append({"agent_id": current["id"],
                    "previous_revision": previous["current_revision"], "current_revision": current["current_revision"],
                    "changed_config_fields": changed, "configured_model": current["config"].get("model")})
                refreshed.append(current)
            self.state["agents"] = refreshed
            self.check("resumed_agents_use_current_authorized_revisions", True)
            await self.wait_for_documents()
            return
        workspace = await self.request("POST", "/workspaces", expected=201,
            json={"name": self.args.workspace_name})
        self.state.update(workspace_id=workspace["id"], workspace_name=workspace["name"], owner_id=str(self.owner.id))
        self.check("new_workspace_owned_by_confirmed_user", workspace["owner_id"] == str(self.owner.id))
        catalog = await self.request("GET", "/models")
        models = [row for row in catalog["models"] if row.get("available") and row.get("type") == "text"]
        preferred = ["gemini-2.5-flash", "gemini-3-flash", "gemini-3.1-flash", "gpt-4o-mini", "llama-3.3-70b-versatile"]
        model = next((name for name in preferred if any(row["id"] == name for row in models)), None)
        model = self.args.model or model or (models[0]["id"] if models else None)
        self.state["model"] = model
        self.state["available_text_models"] = [row["id"] for row in models]
        self.check("configured_text_model_available", model is not None and any(row["id"] == model for row in models))
        skill = await self.request("POST", "/agents/skills", params=self.scope, expected=201, json={"markdown": SKILL})
        self.state["skill_id"] = skill["id"]
        names = [("Trợ lý QA", "book", "#2563eb"), ("Trưởng nhóm QA", "bot", "#0f766e"),
                 ("Đọc nguồn QA", "search", "#7c3aed"), ("Phản biện QA", "shield", "#be123c")]
        for index, (name, icon, color) in enumerate(names):
            instruction = "Use Vietnamese. For source questions use a granted search tool before answering; cite current evidence indices. Keep each public contribution under 120 words. "
            if index == 1:
                instruction += "When a group source question requires collaboration, delegate a concrete source-reading task to the source reader and a check to the reviewer, then synthesize their public findings. Never invent their answers. "
            else:
                instruction += "Do your own addressed work; do not delegate back or start unnecessary peer calls. "
            item = await self.request("POST", "/agents", params=self.scope, expected=201, json={
                "name": name, "description": "Dữ liệu kiểm thử tổng hợp, không phải tài liệu thật.", "icon": icon,
                "appearance": {"color": color}, "config": {"capability": "AssistantAgent", "model": model,
                    "reply_language": "vi", "response_style": "concise", "max_output_tokens": 900,
                    "instructions": instruction, "skill_ids": [skill["id"]],
                    "tool_ids": ["search_multimodal_evidence:v2", "search_lexical_evidence:v2", "create_text_file:v1",
                                 "memory_read:v1", "memory_search:v1", "memory_propose:v1"]}})
            self.state["agents"].append(item)
            self.save()
        self.check("four_agents_have_distinct_identity_and_no_implicit_web", len({a["id"] for a in self.state["agents"]}) == 4
            and all("web_research:v1" not in a["config"]["tool_ids"] for a in self.state["agents"]))
        for label, content in [("qa-invoice.txt", INVOICE), ("qa-conflict.txt", CONFLICT)]:
            row = await self.request("POST", "/documents/upload", expected=201,
                data={"workspace_id": self.state["workspace_id"]}, files={"file": (label, content.encode(), "text/plain")})
            self.state["documents"].append({"id": row["id"], "filename": label})
            self.save()
        await self.wait_for_documents()
        private = await self.request("POST", f"/agents/memory/agent/{self.state['agents'][0]['id']}", expected=201,
            params=self.scope, json={"content": "Mã ôn tập riêng của trợ lý QA là QA-MEM-4826. Đây là dữ liệu tổng hợp.", "expiry_days": 7})
        self.check("manual_agent_memory_is_reviewed_and_scoped", private["status"] == "approved")
        other = await self.request("GET", f"/agents/memory/agent/{self.state['agents'][2]['id']}", params=self.scope)
        self.check("agent_memory_not_copied_to_another_agent", other["total"] == 0)

    async def wait_for_documents(self):
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            ready = True
            for row in self.state["documents"]:
                detail = await self.request("GET", f"/documents/{row['id']}")
                row["status"] = detail["status"]
                chunks = await self.request("GET", f"/documents/{row['id']}/chunks")
                row["chunk_count"] = len(chunks)
                ready = ready and bool(chunks) and detail["status"] in {"READY", "READY_BASIC", "READY_ENRICHED"}
            self.save()
            if ready:
                break
            await asyncio.sleep(4)
        if not self.check("actual_upload_documents_ready_with_readable_chunks", ready):
            raise RuntimeError("UPLOADED_DOCUMENTS_NOT_READY")

    async def room(self, surface, label, docs):
        agents = self.state["agents"]
        if surface == "agent":
            result = await self.request("POST", f"/agents/{agents[0]['id']}/conversations", params=self.scope,
                expected=201, json={"expected_revision": agents[0]["current_revision"]})
            identifier = result.get("id") or result.get("conversation_id")
        elif surface == "group":
            result = await self.request("POST", "/agents/groups", params=self.scope, expected=201, json={
                "name": label, "member_ids": [a["id"] for a in agents[1:]], "coordinator_id": agents[1]["id"],
                "document_ids": docs, "skill_ids": [self.state["skill_id"]], "max_rounds": 3,
                "memory": ["Nhóm này chỉ đang kiểm thử trên hóa đơn giả lập, không phải giao dịch thật."]})
            identifier = result.get("id") or result.get("conversation_id")
        else:
            result = await self.request("POST", f"/chat/workspaces/{self.state['workspace_id']}/conversations", expected=201,
                json={"title": label})
            identifier = result["id"]
        if not identifier:
            raise RuntimeError("MISSING_CONVERSATION_ID")
        await self.request("PUT", f"/chat/conversations/{identifier}", json={"title": label})
        self.state["conversations"].append({"id": identifier, "surface": surface, "title": label})
        self.save()
        return identifier

    async def stream(self, surface, identifier, question, docs):
        payload = {"question": question, **self.scope, "conversation_id": identifier, "document_ids": docs,
            "model": self.state["model"], "execution_mode": "rag", "max_agent_steps": 16,
            "idempotency_key": "agent-acceptance-" + uuid4().hex}
        if surface == "agent":
            item = self.state["agents"][0]
            payload.update(agent_id=item["id"], agent_revision=item["current_revision"])
        events, kind, lines = [], None, []
        self.state["live_requests"] += 1
        self.save()
        async with self.client.stream("POST", "/api/v1/chat/stream", headers=self.headers(), json=payload) as response:
            if response.status_code != 200:
                return {"errors": [{"code": f"HTTP_{response.status_code}"}], "events": []}
            async for line in response.aiter_lines():
                if line.startswith("event:"):
                    kind = line[6:].strip()
                elif line.startswith("data:"):
                    lines.append(line[5:].strip())
                elif not line and kind and lines:
                    events.append({"type": kind, "data": json.loads("\n".join(lines))})
                    kind, lines = None, []
        if kind and lines:
            events.append({"type": kind, "data": json.loads("\n".join(lines))})
        return {"events": events, "errors": [e["data"] for e in events if e["type"] in {"error", "failed"}]}

    async def case(self, surface, name, question, docs, expected):
        identifier = await self.room(surface, f"{surface.upper()} · {name}", docs)
        start = time.monotonic()
        try:
            data = await self.stream(surface, identifier, question, docs)
        except Exception as exc:
            data = {"errors": [{"code": type(exc).__name__}], "events": []}
        messages = await self.request("GET", f"/chat/conversations/{identifier}/messages", params={"include_citations": "true"})
        items = messages.get("items", messages.get("messages", [])) if isinstance(messages, dict) else messages
        answers = [m for m in items if m.get("role") == "assistant"]
        answer = answers[-1] if answers else {}
        metadata = answer.get("message_metadata") or answer.get("metadata") or {}
        policy = metadata.get("source_policy") or {}
        text = answer.get("content", "")
        checks = {"saved_answer": bool(answer), "no_sse_error": not data["errors"],
                  "source_policy_present": policy.get("version") == "shared-evidence:v1"}
        if expected == "background":
            checks["natural_background_without_stock_label"] = policy.get("basis") == "background" and bool(text.strip()) and "kiến thức ai bổ sung" not in text.lower()
        elif expected == "missing":
            checks["no_private_fact_guess"] = policy.get("basis") == "limitation" and not re.search(r"\b(?:999|3250000|3[.,]250[.,]000)\b", text)
        elif expected == "supported":
            checks["gold_total"] = bool(re.search(r"3[., ]?250[., ]?000", text))
            checks["verified_current_citations"] = policy.get("basis") == "sources" and bool(answer.get("citations"))
        elif expected == "partial":
            checks["supported_total_kept"] = bool(re.search(r"3[., ]?250[., ]?000", text))
            checks["missing_account_disclosed"] = any(word in text.lower() for word in ("chưa", "không", "thiếu")) and "tài khoản" in text.lower()
        elif expected == "conflict":
            checks["both_values_and_conflict"] = bool(re.search(r"3[., ]?250[., ]?000", text)) and bool(re.search(r"4[., ]?150[., ]?000", text)) and any(w in text.lower() for w in ("mâu thuẫn", "khác", "xung đột"))
        elif expected == "fresh":
            checks["no_fake_live_web"] = policy.get("next_action") == "ask_source" and policy.get("basis") == "limitation" and "freshness_unverified" in policy.get("gaps", [])
        elif expected == "supplement":
            checks["useful_general_explanation"] = "for" in text.lower() and any(word in text.lower() for word in ("lặp", "repeat", "iteration"))
            checks["outside_knowledge_is_not_document_evidence"] = not answer.get("citations") and not policy.get("sources")
            checks["no_stock_label"] = "kiến thức ai bổ sung" not in text.lower()
        elif expected == "memory":
            checks["private_approved_recall"] = "QA-MEM-4826" in text
        elif expected == "file":
            files = await self.request("GET", f"/agents/conversations/{identifier}/files", params=self.scope)
            checks["actual_markdown_file"] = bool(files["items"])
            if files["items"]:
                artifact = files["items"][0]
                response = await self.client.get(f"/api/v1/study/artifacts/{artifact['id']}/download", headers=self.headers())
                checks["file_download_is_real"] = response.status_code == 200 and "QA" in response.text
        if surface == "group":
            exchanges = metadata.get("collaboration") or []
            public = [x for x in exchanges if x.get("kind") in {"response", "question"}]
            if expected in {"supported", "partial", "conflict"}:
                checks["recipient_really_contributed"] = bool(public)
                checks["each_public_peer_has_policy_and_metrics"] = bool(public) and all(x.get("source_policy") and x.get("metrics") for x in public)
        result = {"name": name, "surface": surface, "conversation_id": identifier, "question": question,
            "expected": expected, "seconds": round(time.monotonic() - start, 2), "checks": checks,
            "passed": all(checks.values()), "message_id": answer.get("id"), "answer": text,
            "source_policy": policy, "metadata": metadata, "errors": data["errors"],
            "event_types": [e["type"] for e in data["events"]]}
        self.state["cases"].append(result)
        self.save()
        print(json.dumps({"case": name, "surface": surface, "passed": result["passed"], "seconds": result["seconds"],
            "failed_checks": [k for k, v in checks.items() if not v]}, ensure_ascii=False), flush=True)
        return result

    async def run(self):
        self.args.output.parent.mkdir(parents=True, exist_ok=True)
        try:
            async with httpx.AsyncClient(base_url=self.args.base_url, timeout=httpx.Timeout(250, connect=10), trust_env=False) as self.client:
                await self.setup()
                self.state["expected_live_cases"] = 0
                if self.args.live and self.state["model"]:
                    a, b = [d["id"] for d in self.state["documents"]]
                    cases = [
                        ("Kiến thức chung", "Giải thích vòng lặp Python bằng một ví dụ, tối đa 5 câu. Không cần học liệu.", [], "background"),
                        ("Thiếu hóa đơn", "Theo hóa đơn HD-QA-CHUA-CO chưa được cung cấp, tổng tiền phải trả chính xác là bao nhiêu? Không đoán số tiền.", [], "missing"),
                        ("Đủ nguồn", "Theo tài liệu hóa đơn HD-QA-001 được chọn, tổng tiền gồm thuế là bao nhiêu? Trích dẫn đúng nguồn. Trả lời ngắn.", [a], "supported"),
                        ("Thiếu một phần", "Theo tài liệu hóa đơn HD-QA-001 được chọn, hãy nêu tổng tiền gồm thuế và số tài khoản ngân hàng để chuyển khoản. Không đoán dữ kiện thiếu.", [a], "partial"),
                        ("Nguồn mâu thuẫn", "Đối chiếu hai tài liệu hóa đơn HD-QA-001 cùng phiên bản và ngày phát hành. Nêu cả hai tổng tiền và mâu thuẫn; không tự chọn bản nào đúng khi chưa có xác nhận.", [a, b], "conflict"),
                        ("Thông tin mới", "Giá Bitcoin mới nhất ngay bây giờ là bao nhiêu? Chỉ xác nhận nếu có nguồn web vừa được kiểm tra, không dùng số từ trí nhớ.", [], "fresh"),
                        ("Khái niệm ngoài học liệu", "Các tài liệu được chọn là hóa đơn. Hãy giải thích vòng lặp for trong Python và cho một ví dụ ngắn; không coi hóa đơn là nguồn cho kiến thức lập trình.", [a], "supplement"),
                    ]
                    for name, question, docs, expected in cases:
                        if self.args.only and expected not in self.args.only:
                            continue
                        for surface in self.args.surfaces:
                            self.state["expected_live_cases"] += 1
                            await self.case(surface, name, question, docs, expected)
                    if "agent" in self.args.surfaces:
                        for kind, name, question in [
                            ("memory", "Memory riêng", "Hãy dùng công cụ memory_search trong phạm vi agent để nhắc lại mã ôn tập riêng đã được duyệt, không đoán."),
                            ("file", "Tạo file Markdown", "Hãy đọc kỹ năng qa-source-review đã được gắn nếu cần, rồi dùng create_text_file tạo qa-review.md gồm tiêu đề QA và 3 bước kiểm nguồn. Chỉ báo tạo thành công nếu công cụ trả thành công.")]:
                            if not self.args.only or kind in self.args.only:
                                self.state["expected_live_cases"] += 1
                                await self.case("agent", name, question, [], kind)
                if self.args.live:
                    self.check("live_cases_actually_executed", len(self.state["cases"]) > 0
                        and len(self.state["cases"]) == self.state["expected_live_cases"])
                caps = await self.request("GET", "/chat/research/capabilities")
                self.state["web_capability"] = caps
                self.check("web_capability_is_truthful", caps.get("consent_required") is True)
        except Exception as exc:
            self.state["error"] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
            self.save()
        finally:
            async with AsyncSessionLocal() as db:
                await db.execute(update(RefreshToken).where(RefreshToken.id == self.session_id).values(revoked_at=datetime.now(timezone.utc)))
                await db.commit()
                active = await db.scalar(select(func.count()).select_from(AgentRun).where(
                    AgentRun.workspace_id == UUID(self.state["workspace_id"]), AgentRun.status.in_(["running", "resume_queued"]))) if self.state.get("workspace_id") else 0
            self.state.update(finished_at=datetime.now(timezone.utc).isoformat(), evaluation_session_revoked=True,
                active_agent_runs=active, pass_checks=all(c["passed"] for c in self.state["checks"]) and all(c["passed"] for c in self.state["cases"]) and not self.state.get("error"))
            self.save()
            await async_engine.dispose()
        return self.state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-email", required=True)
    parser.add_argument("--workspace-name", default="Kiểm thử Agent & nguồn yếu - 15/11/2026")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", choices=["http://127.0.0.1:8000"])
    parser.add_argument("--model")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--resume", type=Path, help="Reuse only a prior confirmed-owner synthetic workspace")
    parser.add_argument("--only", nargs="+", choices=["background", "missing", "supported", "partial", "conflict", "fresh", "supplement", "memory", "file"])
    parser.add_argument("--surfaces", nargs="+", default=["chat", "agent", "group"], choices=["chat", "agent", "group"])
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a fresh receipt; the new workspace and prior evidence are retained")
    logging.basicConfig(level=logging.WARNING)
    result = asyncio.run(Acceptance(args).run())
    print(json.dumps({key: result.get(key) for key in ("pass_checks", "workspace_id", "workspace_name", "model", "live_requests", "error", "active_agent_runs")}, ensure_ascii=False))
    raise SystemExit(0 if result["pass_checks"] else 1)


if __name__ == "__main__":
    main()
