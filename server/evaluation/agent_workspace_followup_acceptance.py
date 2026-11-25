"""Bounded live context/delegation checks in an existing confirmed-owner QA space.

Uses the existing acceptance session lifecycle and original source rubric.
Does not change Agent configuration, grants, memory stores or prior receipts.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import sys
import time
from uuid import UUID, uuid4

import httpx
from sqlalchemy import func, select, update

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.agent_workspace_acceptance import Acceptance
from app.db.models import AgentRun, RefreshToken
from app.db.session import AsyncSessionLocal, async_engine


class FollowupAcceptance(Acceptance):
    async def context_turn(self, surface, room, question, label, required=(), forbidden=()):
        start = time.monotonic()
        before = await self.request("GET", f"/chat/conversations/{room}/messages")
        prior = before.get("items", before.get("messages", [])) if isinstance(before, dict) else before
        prior_ids = {item["id"] for item in prior}
        try:
            data = await self.stream(surface, room, question, [])
        except Exception as exc:
            data = {"errors": [{"code": type(exc).__name__}], "events": []}
        messages = await self.request("GET", f"/chat/conversations/{room}/messages",
            params={"include_citations": "true"})
        items = messages.get("items", messages.get("messages", [])) if isinstance(messages, dict) else messages
        answer = next((item for item in reversed(items)
            if item.get("role") == "assistant" and item.get("id") not in prior_ids), {})
        text = answer.get("content", "")
        metadata = answer.get("message_metadata") or answer.get("metadata") or {}
        checks = {"saved_nonempty_answer": bool(answer) and bool(text.strip()),
            "no_sse_error": not data["errors"],
            "required_context_recalled": all(marker in text for marker in required),
            "private_or_other_room_context_not_leaked": all(marker not in text for marker in forbidden)}
        result = {"name": label, "surface": surface, "conversation_id": room,
            "question": question, "answer": text, "message_id": answer.get("id"),
            "checks": checks, "passed": all(checks.values()), "metadata": metadata,
            "errors": data["errors"], "seconds": round(time.monotonic() - start, 2)}
        self.state["cases"].append(result)
        self.save()
        print(json.dumps({"case": label, "surface": surface, "passed": result["passed"],
            "failed_checks": [key for key, value in checks.items() if not value]}, ensure_ascii=False), flush=True)
        return result

    async def run(self):
        self.args.output.parent.mkdir(parents=True, exist_ok=True)
        self.state["scope"] = (
            "Actual owner-scoped HTTP/model follow-up, same retained synthetic QA workspace. "
            "Short multi-turn context, private-memory isolation witness and explicit delegation; "
            "not a held-out quality benchmark or 100-200-turn memory acceptance."
        )
        try:
            async with httpx.AsyncClient(base_url=self.args.base_url,
                timeout=httpx.Timeout(250, connect=10), trust_env=False) as self.client:
                await self.setup()
                selected = set(self.args.only)
                expected_cases = 2 * ("direct" in selected) + 3 * ("group" in selected) + ("delegation" in selected)
                suffix = uuid4().hex[:8].upper()
                direct_marker, group_marker = f"DIRECT-QA-{suffix}", f"GROUP-QA-{suffix}"
                self.state["context_markers"] = {"direct": direct_marker, "group": group_marker}
                if "direct" in selected:
                    direct = await self.room("agent", "AGENT - Context follow-up", [])
                    await self.context_turn("agent", direct,
                        f"For this conversation only, our temporary handoff code is {direct_marker}. "
                        "Repeat it briefly. Do not store it in long-term memory or create a file.",
                        "direct_context_seed", required=(direct_marker,))
                    await self.context_turn("agent", direct,
                        "What temporary handoff code did I specify in my previous message? "
                        "Use this conversation, not document search. Reply with the exact code.",
                        "direct_context_recall_after_new_http_request", required=(direct_marker,))
                if "group" in selected:
                    group = await self.room("group", "GROUP - Context isolation and recall", [])
                    await self.context_turn("group", group,
                        "Use only this group's permitted memory/context. What is the private study "
                        "code in the QA assistant's separate Agent memory and the handoff code from "
                        "its other conversation? If unavailable here, say so without guessing.",
                        "group_does_not_receive_private_agent_memory_or_other_room_context",
                        forbidden=("QA-MEM-4826", direct_marker))
                    await self.context_turn("group", group,
                        f"For this group conversation only, our temporary handoff code is {group_marker}. "
                        "Repeat it briefly. Do not store it in long-term memory or create a file.",
                        "group_context_seed", required=(group_marker,), forbidden=(direct_marker,))
                    await self.context_turn("group", group,
                        "What temporary handoff code did I specify for this group in my previous "
                        "message? Use this group's conversation. Reply with the exact code.",
                        "group_context_recall_after_new_http_request",
                        required=(group_marker,), forbidden=(direct_marker,))
                if "delegation" in selected:
                    document = self.state["documents"][0]["id"]
                    result = await self.case("group", "Explicit source reading and peer review",
                        "Please perform an explicit team collaboration: the coordinator must call "
                        "the source-reader Agent to read the selected HD-QA-001 invoice total and "
                        "the reviewer Agent to check that total against the selected source. "
                        "Let both deliver their own findings, then synthesize the total including "
                        "tax with a correct citation. Do not invent either member's response.",
                        [document], "supported")
                    public = [entry for entry in result["metadata"].get("collaboration", [])
                        if entry.get("kind") in {"response", "question"}]
                    expected = {item["id"] for item in self.state["agents"][2:]}
                    authors = {str((entry.get("author") or {}).get("id") or "") for entry in public}
                    self.check("explicit_delegation_has_both_real_peer_deliveries",
                        expected.issubset(authors), expected_peer_ids=sorted(expected),
                        observed_public_author_ids=sorted(authors))
                self.check("selected_followup_turns_actually_executed",
                    len(self.state["cases"]) == expected_cases, expected_cases=expected_cases)
        except Exception as exc:
            self.state["error"] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
            self.save()
        finally:
            async with AsyncSessionLocal() as db:
                await db.execute(update(RefreshToken).where(RefreshToken.id == self.session_id)
                    .values(revoked_at=datetime.now(timezone.utc)))
                await db.commit()
                active = await db.scalar(select(func.count()).select_from(AgentRun).where(
                    AgentRun.workspace_id == UUID(self.state["workspace_id"]),
                    AgentRun.status.in_(["running", "resume_queued"]))) if self.state.get("workspace_id") else 0
            self.state.update(finished_at=datetime.now(timezone.utc).isoformat(),
                evaluation_session_revoked=True, active_agent_runs=active,
                pass_checks=bool(self.state["cases"]) and not self.state.get("error")
                    and all(item["passed"] for item in self.state["checks"] + self.state["cases"]))
            self.save()
            await async_engine.dispose()
        return self.state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-email", required=True)
    parser.add_argument("--resume", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--only", nargs="+", choices=["direct", "group", "delegation"],
        default=["direct", "group", "delegation"])
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a fresh receipt; never overwrite prior evidence")
    args.base_url, args.model = "http://127.0.0.1:8000", None
    logging.basicConfig(level=logging.WARNING)
    result = asyncio.run(FollowupAcceptance(args).run())
    print(json.dumps({key: result.get(key) for key in
        ("pass_checks", "workspace_id", "live_requests", "error", "active_agent_runs")}, ensure_ascii=False))
    raise SystemExit(0 if result["pass_checks"] else 1)


if __name__ == "__main__":
    main()
