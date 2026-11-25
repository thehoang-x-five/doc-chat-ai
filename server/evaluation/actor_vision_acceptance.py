"""Bounded serving Vision checks in confirmed huhuhu; no old-room cleanup."""
from __future__ import annotations

import argparse
import asyncio
import base64
from datetime import datetime, timezone
import io
import json
import logging
from pathlib import Path
import re
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from PIL import Image, ImageDraw
from sqlalchemy import func, select, update

from app.db.models import AgentDefinition, AgentRun, RefreshToken
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.huhuhu_workspace_acceptance import HuhuhuAcceptance, WORKSPACE, digest, protected_snapshot


class VisionAcceptance(HuhuhuAcceptance):
    async def protected(self, original_agents):
        async with AsyncSessionLocal() as db:
            snapshot = await protected_snapshot(db)
            agents = [dict(row) for row in (await db.execute(select(AgentDefinition.__table__).where(
                AgentDefinition.id.in_(original_agents)).order_by(AgentDefinition.id))).mappings()]
        snapshot["agents"] = {"count": len(agents), "sha256": digest(agents)}
        return snapshot

    async def vision_case(self, surface, agent, peer, encoded):
        title = f"QA Vision21/11 - {surface}"
        if surface == "agent":
            room = await self.request("POST", f"/agents/{agent['id']}/conversations", expected=201,
                params=self.scope, json={"expected_revision": agent["current_revision"]})
        else:
            room = await self.request("POST", "/agents/groups", expected=201, params=self.scope, json={
                "name": title, "member_ids": [agent["id"], peer["id"]], "coordinator_id": agent["id"],
                "document_ids": [], "skill_ids": [], "memory": [], "max_rounds": 2})
        identifier = room.get("id") or room.get("conversation_id")
        if not identifier:
            raise RuntimeError("MISSING_CONVERSATION_ID")
        await self.request("PUT", f"/chat/conversations/{identifier}", json={"title": title})
        self.state["conversations"].append({"id": identifier, "surface": surface, "title": title})
        self.state["live_requests"] += 1
        self.save()
        payload = {**self.scope, "conversation_id": identifier,
            "question": "Đọc đúng mã chữ/số và mô tả màu hình chữ nhật trong ảnh. Trả lời tối đa2 câu, dẫn chứng từ ảnh; không dùng học liệu khác.",
            "has_image": True, "image_data": encoded, "image_mime_type": "image/png", "document_ids": [],
            "model": self.state["model"], "max_agent_steps": 16, "idempotency_key": uuid4().hex}
        if surface == "agent":
            payload.update(agent_id=agent["id"], agent_revision=agent["current_revision"])
        kinds, errors, kind, lines = [], [], None, []
        async with self.client.stream("POST", "/api/v1/chat/stream", headers=self.headers(), json=payload) as response:
            if response.status_code != 200:
                errors.append({"code": f"HTTP_{response.status_code}"})
            else:
                async for line in response.aiter_lines():
                    if line.startswith("event:"):
                        kind = line[6:].strip()
                    elif line.startswith("data:"):
                        lines.append(line[5:].strip())
                    elif not line and kind and lines:
                        kinds.append(kind)
                        if kind in {"error", "failed"}:
                            errors.append(json.loads("\n".join(lines)))
                        kind, lines = None, []
        rows = await self.request("GET", f"/chat/conversations/{identifier}/messages",
            params={"include_citations": "true"})
        rows = rows.get("items", rows.get("messages", [])) if isinstance(rows, dict) else rows
        answer = next((row for row in reversed(rows) if row.get("role") == "assistant"), {})
        text = answer.get("content", "")
        metadata = answer.get("message_metadata") or answer.get("metadata") or {}
        citations = metadata.get("agent_citations") or []
        checks = {"saved_new_answer": bool(answer), "no_sse_error": not errors,
            "saved_and_done": {"saved", "done"}.issubset(kinds),
            "reads_visible_code": bool(re.search(r"QA\s*42", text, re.I)),
            "reads_green_rectangle": bool(re.search(r"xanh\s*(?:lá|lục)|green", text, re.I)),
            "actual_requested_model": metadata.get("model") == self.state["model"],
            "actual_responding_agent": (metadata.get("responding_agent") or {}).get("id") == agent["id"],
            "reviewed_image_not_fabricated_document_citation": bool(citations) and all(
                row.get("modality") == "image" and not row.get("document_id") and not row.get("chunk_id") for row in citations),
            "source_policy_origin_image": (metadata.get("source_policy") or {}).get("basis") == "sources"
                and all(row.get("origin") == "image" for row in (metadata.get("source_policy") or {}).get("sources", [])),
            "no_generated_image_claim": not metadata.get("is_image_response"),
            "within_32k_input": int((metadata.get("responding_agent_metrics") or {}).get("input_tokens") or 0) <= 32000}
        case = {"name": title, "surface": surface, "expected": "vision", "conversation_id": identifier, "message_id": answer.get("id"),
            "answer": text, "metadata": metadata, "checks": checks, "errors": errors, "event_types": kinds,
            "passed": all(checks.values())}
        self.state["cases"].append(case)
        self.save()
        print(json.dumps({"surface": surface, "passed": case["passed"],
            "failed_checks": [key for key, ok in checks.items() if not ok]}, ensure_ascii=False), flush=True)
        return case["passed"]

    async def run(self):
        original_ids, before = [], None
        self.state["scope"] = "Two bounded live serving image turns on new QA Agents/rooms in huhuhu, not a paired intelligence benchmark."
        try:
            async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=httpx.Timeout(250, connect=10),
                trust_env=False) as self.client:
                await self.setup()
                async with AsyncSessionLocal() as db:
                    original_ids = list(await db.scalars(select(AgentDefinition.id).where(AgentDefinition.workspace_id == WORKSPACE)))
                before = await self.protected(original_ids)
                new_agents = []
                for label, tools in [("Đọc ảnh", ["analyze_attached_image:v1"]), ("Hỗ trợ", [])]:
                    item = await self.request("POST", "/agents", expected=201, params=self.scope, json={
                        "name": "QA Vision21/11 - " + label, "icon": "bot", "description": "Agent kiểm thử riêng; không sửa Agent đã có.",
                        "config": {"capability": "AssistantAgent", "model": self.state["model"], "tool_ids": tools,
                            "max_output_tokens": 700, "reply_language": "vi", "response_style": "concise",
                            "instructions": "Use Vietnamese. Read only visible image content and cite its current evidence index. "
                                "For a simple request, answer yourself without unnecessary delegation. Do not claim image generation."}})
                    new_agents.append(item)
                    self.state["vision_agents"] = new_agents
                    self.save()
                image = Image.new("RGB", (100, 45), "white")
                draw = ImageDraw.Draw(image)
                draw.rectangle((6, 6, 94, 39), fill=(0, 160, 60))
                draw.text((35, 16), "QA 42", fill="white")
                image = image.resize((400, 180), resample=Image.Resampling.NEAREST)
                buffer = io.BytesIO()
                image.save(buffer, format="PNG")
                encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
                self.state["fixture"] = {"format": "png", "dimensions": [400, 180], "code": "QA 42",
                    "rectangle_rgb": [0, 160, 60], "sha256": digest(encoded), "raw_image_in_receipt": False}
                for surface in ("agent", "group"):
                    if not await self.vision_case(surface, *new_agents, encoded):
                        self.state["stopped_after_failure_no_automatic_provider_retry"] = True
                        break
                self.check("two_selected_live_vision_cases_executed", len(self.state["cases"]) == 2)
        except Exception as exc:
            self.state["error"] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
        finally:
            if before is not None:
                after = await self.protected(original_ids)
                self.state.update(protected_before=before, protected_after=after)
                self.check("original_documents_versions_agents_skills_memory_unchanged", before == after)
            async with AsyncSessionLocal() as db:
                await db.execute(update(RefreshToken).where(RefreshToken.id == self.session_id).values(revoked_at=datetime.now(timezone.utc)))
                await db.commit()
                active = await db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.workspace_id == WORKSPACE,
                    AgentRun.status.in_(["running", "resume_queued"])))
            self.state.update(finished_at=datetime.now(timezone.utc).isoformat(), evaluation_session_revoked=True,
                active_agent_runs=active, pass_checks=not self.state.get("error") and bool(self.state["cases"])
                    and all(item["passed"] for item in self.state["checks"] + self.state["cases"]))
            self.save()
            await async_engine.dispose()
        return self.state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("A fresh receipt is required")
    logging.basicConfig(level=logging.WARNING)
    result = asyncio.run(VisionAcceptance(args).run())
    print(json.dumps({key: result.get(key) for key in ("pass_checks", "live_requests", "error", "active_agent_runs")}, ensure_ascii=False))
    raise SystemExit(0 if result["pass_checks"] else 1)


if __name__ == "__main__":
    main()
