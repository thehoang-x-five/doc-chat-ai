"""Live local auth/GET-ACL probe. Run inside an existing worker, not the app process.

Passwords and token pairs are generated/received in memory only. No response bodies,
headers, exception messages, JWT claims or credential hashes enter evidence.
See live_auth_browser_probe_20261019.md for commands and explicit scope.
"""

from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import secrets
import unittest
from urllib.parse import urlparse
from uuid import UUID, uuid4

import httpx


WORKSPACE = "322ee8a9-ddc2-445d-9f71-af0b9f91829b"
AGENT = "977f8100-1179-4453-8ff4-170867e6a1f4"
STUDY = "c18a5a33-27cc-43c0-b1ca-52116962b3e5"
RESULT_DIR = Path("evaluation/results/full_flow_55")


def local_url(value: str) -> str:
    parsed = urlparse(value)
    if (parsed.scheme != "http" or parsed.hostname not in {"backend", "localhost", "127.0.0.1"}
            or parsed.username or parsed.password or parsed.query or parsed.fragment
            or parsed.path not in {"", "/"}):
        raise argparse.ArgumentTypeError("Only a local HTTP service origin is permitted")
    return value.rstrip("/")


class Probe:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self.checks: dict[str, dict] = {}
        self.secrets: list[str] = []
        self.sessions: list[dict] = []

    def record(self, name: str, ok: bool, **facts) -> None:
        self.checks[name] = {"outcome": "pass" if ok else "fail", **facts}
        print(f"{name}: {self.checks[name]['outcome']}", flush=True)

    def skip(self, name: str, reason: str) -> None:
        self.checks[name] = {"outcome": "skip", "reason": reason}

    async def request(self, name: str, method: str, path: str, expected: set[int],
                      token: str | None = None, payload: dict | None = None):
        # Only auth POSTs are permitted; no jobs, approvals, uploads or mutations.
        if method not in {"GET", "POST"} or (
            method == "POST" and path not in {
                "/api/v1/auth/register", "/api/v1/auth/login",
                "/api/v1/auth/refresh", "/api/v1/auth/logout",
            }
        ):
            raise ValueError("Request outside the probe allowlist")
        try:
            self.client.cookies.clear()
            response = await self.client.request(
                method, path,
                headers={"Authorization": f"Bearer {token}"} if token else {},
                json=payload,
            )
        except httpx.HTTPError as exc:
            self.record(name, False, method=method, path=path,
                        expected_status=sorted(expected), error_type=type(exc).__name__)
            return None
        self.record(name, response.status_code in expected, method=method, path=path,
                    status=response.status_code, expected_status=sorted(expected))
        return response

    def pair(self, response, name: str, user_id: str) -> dict | None:
        try:
            data = response.json() if response is not None and response.status_code == 200 else {}
            valid = (isinstance(data.get("access_token"), str) and bool(data["access_token"])
                     and isinstance(data.get("refresh_token"), str) and bool(data["refresh_token"])
                     and data.get("user", {}).get("id") == user_id)
        except (ValueError, AttributeError, TypeError):
            valid = False
        self.record(name, valid)
        if not valid:
            return None
        pair = {key: data[key] for key in ("access_token", "refresh_token")}
        self.secrets.extend(pair.values())
        self.sessions.append(pair)
        return pair


async def metadata(probe: Probe) -> dict:
    """SELECT-only metadata; no existing user's identity or content is returned."""
    from sqlalchemy import select, text
    from app.db.models import AgentRun, Document, Job, Workspace
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        await session.execute(text("SET TRANSACTION READ ONLY"))
        workspace_name = await session.scalar(select(Workspace.name).where(Workspace.id == UUID(WORKSPACE)))
        document_id = await session.scalar(
            select(Document.id).where(Document.workspace_id == UUID(WORKSPACE))
            .where(Document.status.not_in(["DELETED", "ARCHIVED"]))
            .order_by(Document.id).limit(1)
        )
        agent_workspace = await session.scalar(select(AgentRun.workspace_id).where(AgentRun.id == UUID(AGENT)))
        study_workspace = await session.scalar(
            select(Job.workspace_id).where(Job.id == UUID(STUDY), Job.type == "TRANSFORMATION")
        )
        facts = {
            "workspace_exists": workspace_name is not None,
            "workspace_name_matches_huhuhu": workspace_name == "huhuhu",
            "document_id": str(document_id) if document_id else None,
            "agent_exists_in_workspace": str(agent_workspace) == WORKSPACE,
            "study_exists_in_workspace": str(study_workspace) == WORKSPACE,
            "metadata_transaction_read_only": True,
        }
    for key in ("workspace_exists", "workspace_name_matches_huhuhu",
                "agent_exists_in_workspace", "study_exists_in_workspace"):
        probe.record("target_" + key, facts[key])
    probe.record("target_document_exists", document_id is not None)
    return facts


async def verify_foreign(probe: Probe, user_id: str) -> bool:
    from sqlalchemy import select, text
    from app.db.models import WorkspaceUser
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        await session.execute(text("SET TRANSACTION READ ONLY"))
        member = await session.scalar(select(WorkspaceUser.user_id).where(
            WorkspaceUser.workspace_id == UUID(WORKSPACE), WorkspaceUser.user_id == UUID(user_id)))
    probe.record("test_account_not_workspace_member", member is None)
    return member is None


def browser_evidence(path: Path | None, checks: dict) -> dict:
    if path is None or not path.exists():
        checks["browser_evidence"] = {"outcome": "skip", "reason": "Browser artifact not supplied or absent"}
        return {"outcome": "skip", "scope": "No browser claims"}
    data = json.loads(path.read_text(encoding="utf-8"))
    checks["browser_execution"] = {"outcome": data["outcome"]}
    for view in data.get("views", []):
        for key, ok in view["checks"].items():
            checks[f"browser_{view['name']}_{key}"] = {"outcome": "pass" if ok else "fail"}
        screenshot = path.parent / view["screenshot"]
        digest_ok = hashlib.sha256(screenshot.read_bytes()).hexdigest() == view["sha256"]
        checks[f"browser_{view['name']}_screenshot_hash"] = {"outcome": "pass" if digest_ok else "fail"}
        try:
            from PIL import Image, ImageStat
            with Image.open(screenshot) as picture:
                variance = sum(ImageStat.Stat(picture.convert("RGB")).var)
                view["image_size"] = list(picture.size)
                view["pixel_variance_sum"] = round(variance, 2)
                checks[f"browser_{view['name']}_nonblank_pixels"] = {
                    "outcome": "pass" if variance > 50 else "fail"}
        except ImportError:
            checks[f"browser_{view['name']}_nonblank_pixels"] = {
                "outcome": "skip", "reason": "Pillow unavailable"}
    return data


async def run(args) -> dict:
    started = datetime.now(timezone.utc).isoformat()
    account = {"created": False, "retained": True, "label": "TEST disposable live auth 20261019"}
    facts = {}
    async with httpx.AsyncClient(base_url=args.base_url, timeout=20, trust_env=False,
                                 follow_redirects=False) as client:
        probe = Probe(client)
        try:
            await probe.request("health", "GET", "/api/health", {200})
            try:
                facts = await metadata(probe)
            except Exception as exc:
                probe.record("target_metadata", False, error_type=type(exc).__name__)

            endpoints = {
                "documents": (f"/api/v1/documents?workspace_id={WORKSPACE}&limit=1", facts.get("workspace_exists")),
                "workspace_documents": (f"/api/v1/workspaces/{WORKSPACE}/documents?limit=1", facts.get("workspace_exists")),
                "study_list": (f"/api/v1/study/runs?workspace_id={WORKSPACE}&limit=1", facts.get("workspace_exists")),
                "study_detail": (f"/api/v1/study/runs/{STUDY}", facts.get("study_exists_in_workspace")),
            }
            for suffix in ("", "/events", "/steps", "/decisions", "/recommendations", "/approvals"):
                endpoints["agent" + (suffix.replace("/", "_") or "_detail")] = (
                    f"/api/v1/agent-runs/{AGENT}{suffix}", facts.get("agent_exists_in_workspace"))
            if facts.get("document_id"):
                doc_path = f"/api/v1/documents/{facts['document_id']}"
                for suffix in ("", "/versions", "/chunks", "/text", "/download"):
                    endpoints["document" + (suffix.replace("/", "_") or "_detail")] = (doc_path + suffix, True)
            else:
                probe.skip("document_detail_acl", "No verified existing document ID")
            for name, (path, _) in endpoints.items():
                await probe.request(name + "_anonymous", "GET", path, {401})

            email = f"test-live-auth-20261019-{uuid4().hex}@example.com"
            password = secrets.token_urlsafe(32) + "aA9!"
            probe.secrets.append(password)
            response = await probe.request("register", "POST", "/api/v1/auth/register", {201},
                                           payload={"email": email, "password": password, "full_name": account["label"]})
            if response is not None and response.status_code == 201:
                user_id = str(UUID(response.json()["user"]["id"]))
                account.update(created=True, user_id=user_id, email=email)
                response = await probe.request("login", "POST", "/api/v1/auth/login", {200},
                                               payload={"email": email, "password": password})
                original = probe.pair(response, "login_token_pair_identity", user_id)
            else:
                original = None
            if original:
                response = await probe.request("login_access_me", "GET", "/api/v1/auth/me", {200}, original["access_token"])
                probe.record("me_identity", response is not None and response.status_code == 200
                             and response.json().get("id") == user_id)
                foreign = await verify_foreign(probe, user_id)
                for name, (path, verified) in endpoints.items():
                    if verified and foreign:
                        await probe.request(name + "_foreign", "GET", path, {403, 404}, original["access_token"])
                    else:
                        probe.skip(name + "_foreign", "Resource existence or non-membership not verified")
                response = await probe.request("refresh_rotate", "POST", "/api/v1/auth/refresh", {200},
                                               payload={"refresh_token": original["refresh_token"]})
                rotated = probe.pair(response, "rotated_token_pair_identity", user_id)
                if rotated:
                    probe.record("refresh_value_changed", rotated["refresh_token"] != original["refresh_token"])
                    probe.record("access_value_changed", rotated["access_token"] != original["access_token"])
                    await probe.request("old_refresh_replay_denied", "POST", "/api/v1/auth/refresh", {401},
                                        payload={"refresh_token": original["refresh_token"]})
                    await probe.request("pre_rotation_access_revoked", "GET", "/api/v1/auth/me", {401}, original["access_token"])
                    await probe.request("rotated_access_me", "GET", "/api/v1/auth/me", {200}, rotated["access_token"])
                    await probe.request("logout", "POST", "/api/v1/auth/logout", {200}, rotated["access_token"],
                                        {"refresh_token": rotated["refresh_token"]})
                    await probe.request("logout_old_access_denied", "GET", "/api/v1/auth/me", {401}, rotated["access_token"])
                    await probe.request("logout_old_refresh_denied", "POST", "/api/v1/auth/refresh", {401},
                                        payload={"refresh_token": rotated["refresh_token"]})
                    await probe.request("logout_original_access_denied", "GET", "/api/v1/auth/me", {401}, original["access_token"])
                else:
                    probe.skip("refresh_and_logout_assertions", "Refresh did not return a valid token pair")
            else:
                for name in ("foreign_acl", "refresh_rotation", "logout_revocation"):
                    probe.skip(name, "Fresh registration/login prerequisite failed")
        except Exception as exc:
            probe.record("unexpected_probe_error", False, error_type=type(exc).__name__)
        finally:
            # Touch only this run's sessions. An already revoked session should return 401.
            for number, pair in enumerate(probe.sessions):
                await probe.request(f"test_session_cleanup_{number}", "POST", "/api/v1/auth/logout", {200, 401},
                                    pair["access_token"], {"refresh_token": pair["refresh_token"]})

    try:
        browser = browser_evidence(args.browser_evidence, probe.checks)
    except Exception as exc:
        probe.record("browser_evidence_load", False, error_type=type(exc).__name__)
        browser = {"outcome": "fail", "reason": "Browser evidence could not be validated"}
    counts = Counter(check["outcome"] for check in probe.checks.values())
    result = {
        "schema_version": 1, "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url, "workspace_id": WORKSPACE, "agent_run_id": AGENT, "study_run_id": STUDY,
        "outcome": "fail" if counts["fail"] else ("partial" if counts["skip"] else "pass"),
        "summary": dict(counts), "test_account": account, "target_facts": facts,
        "scope": {
            "auth": "Real API registration/login, sequential refresh rotation/replay and session logout revocation",
            "acl": "Anonymous and fresh non-member GETs only; known target existence checked with read-only SQL",
            "browser": "Isolated logged-out real /login page at desktop/mobile; no credentialed UI login",
            "not_tested": ["OAuth/OTP/email", "concurrent refresh race", "expiry timing", "authenticated UI/navigation",
                           "owner positive controls (no owner credentials used)", "mutation ACLs", "provider/model behavior"],
            "mutations": "One labeled disposable account plus its own login/refresh/logout sessions only",
            "provider_or_model_requests": 0, "service_restarts": 0,
            "documentation": "AGENTS and inventory read; not edited because ownership is new evaluation files only",
        },
        "checks": probe.checks, "browser": browser,
        "prior_attempts": [
            {"file": str(path), "outcome": prior["outcome"], "summary": prior["summary"],
             "test_account": prior["test_account"],
             "reason_for_rerun": "Direct script invocation lacked the app import path; use python -m"}
            for path in args.prior_attempt
            for prior in [json.loads(path.read_text(encoding="utf-8"))]
        ],
        "reproduce": {
            "browser": "See evaluation/live_auth_browser_probe_20261019.md (cached browser automation, host Node)",
            "api": "docker exec -w /app thedocai-celery-index python -B -m evaluation.live_auth_browser_probe_20261019 --browser-evidence evaluation/results/full_flow_55/20261019_live_auth_browser.browser.json",
        },
    }
    serialized = json.dumps(result, indent=2, ensure_ascii=True) + "\n"
    if any(secret and secret in serialized for secret in probe.secrets):
        raise RuntimeError("Evidence secret guard rejected output")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(serialized, encoding="utf-8")
    print(f"SUMMARY {result['outcome']} {dict(counts)} {args.output}", flush=True)
    return result


class ProbeTests(unittest.IsolatedAsyncioTestCase):
    async def test_no_mutation_outside_auth(self):
        async with httpx.AsyncClient() as client:
            with self.assertRaises(ValueError):
                await Probe(client).request("bad", "POST", "/api/v1/study/runs", {200})

    async def test_error_body_and_request_secrets_not_recorded(self):
        async def handler(request):
            return httpx.Response(500, json={"detail": "secret-response-value"})
        async with httpx.AsyncClient(base_url="http://backend", transport=httpx.MockTransport(handler)) as client:
            probe = Probe(client)
            await probe.request("deny", "GET", "/api/v1/auth/me", {401}, "secret-request-value")
            self.assertEqual(probe.checks["deny"]["outcome"], "fail")
            self.assertNotIn("secret", json.dumps(probe.checks))

    async def test_422_does_not_pass_acl(self):
        async with httpx.AsyncClient(base_url="http://backend", transport=httpx.MockTransport(
                lambda request: httpx.Response(422))) as client:
            probe = Probe(client)
            await probe.request("deny", "GET", "/api/v1/documents", {403, 404})
            self.assertEqual(probe.checks["deny"]["outcome"], "fail")

    async def test_local_origin_only(self):
        for origin in ("https://example.com", "http://user:pass@backend", "http://backend/path"):
            with self.assertRaises(argparse.ArgumentTypeError):
                local_url(origin)
        self.assertEqual(local_url("http://backend:8000/"), "http://backend:8000")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=local_url, default="http://backend:8000")
    parser.add_argument("--output", type=Path, default=RESULT_DIR / "20261019_live_auth_browser.json")
    parser.add_argument("--browser-evidence", type=Path)
    parser.add_argument("--prior-attempt", type=Path, action="append", default=[])
    parser.add_argument("--self-test", action="store_true")
    options = parser.parse_args()
    if options.self_test:
        unittest.main(argv=[__file__])
    else:
        evidence = asyncio.run(run(options))
        raise SystemExit(1 if evidence["outcome"] == "fail" else 0)
