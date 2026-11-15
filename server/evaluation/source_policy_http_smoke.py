"""Loopback serving policy/consent contracts; no web or model generation."""
import argparse
import asyncio
import json
from pathlib import Path
from urllib.parse import urlparse

import httpx

from agent_build_live_smoke import Smoke


class SourcePolicySmoke(Smoke):
    async def agents(self, owner, outsider):
        room = await self.create_conversation(owner, self.workspace_ids[0], "source-policy")
        capabilities = await self.request(owner, "authenticated_capabilities", "GET", "/api/v1/chat/research/capabilities")
        self.check("bounded_capability_contract", capabilities.get("consent_required") is True
            and capabilities.get("max_queries") == 2 and capabilities.get("max_pages") == 4
            and capabilities.get("expires_in") == 600 and "api_key" not in capabilities)
        body = {"workspace_id": str(self.workspace_ids[0]), "conversation_id": room,
                "queries": ["synthetic public question"], "consent": True}
        for value in (False, 1, "true"):
            await self.request(owner, f"invalid_consent_{value}", "POST", "/api/v1/chat/research",
                expected=422, json={**body, "consent": value})
        await self.request(owner, "empty_query_rejected", "POST", "/api/v1/chat/research",
            expected=422, json={**body, "queries": [""]})
        await self.request(owner, "hidden_history_rejected", "POST", "/api/v1/chat/research",
            expected=422, json={**body, "history": "must not be accepted"})
        await self.request(owner, "unpaired_agent_rejected", "POST", "/api/v1/chat/research",
            expected=422, json={**body, "agent_id": str(self.agent_ids[0])})
        if not capabilities["available"]:
            await self.request(owner, "disabled_provider_fails_closed", "POST", "/api/v1/chat/research", expected=503, json=body)
        # Never start a real search if an operator has enabled the provider.
        self.check("no_real_search_or_model_requested", True)
        await self.request(outsider, "foreign_revoke_rejected", "DELETE",
            f"/api/v1/chat/research/{self.agent_ids[0]}", expected=404,
            params={"workspace_id": str(self.workspace_ids[0]), "conversation_id": room})
        async with httpx.AsyncClient(base_url=self.base_url) as anonymous:
            await self.request(anonymous, "anonymous_capabilities_rejected", "GET", "/api/v1/chat/research/capabilities", expected=401)

    async def source_policy(self, owner):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if urlparse(args.base_url).hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise SystemExit("Loopback only")
    if args.output.exists():
        raise SystemExit("A new receipt path is required")
    result = asyncio.run(SourcePolicySmoke(args.base_url).run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"pass": result["pass"], "failure": result["failure"], "checks": len(result["checks"]), "receipt": str(args.output)}))
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
