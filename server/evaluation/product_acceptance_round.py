"""Bounded local round-one acceptance; no product fixes or live AI generation.

Disposable account credentials stay in memory. Shared services are not restarted.
The API probe retains only its own workspaces and records failures, not fake passes.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import secrets
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import func, select, text

from app.core.config import settings
from app.db.models import AgentRun, Document, DocumentCategory, Job, JobStatus, JobType, User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.runner import _source_fingerprint


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class AcceptanceProbe:
    def __init__(self, directory: Path):
        self.directory = directory
        self.secret_values: list[str] = []
        self.accounts: dict[str, dict] = {}
        self.requests: list[dict] = []
        self.results: list[dict] = []
        self.workspaces: list[str] = []
        self.tag = directory.name
        self.retry_after_seconds = None
        self.client = httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=30, trust_env=False)

    def record(self, name: str, case_ids: list[str], passed: bool, **facts) -> None:
        self.results.append({"name": name, "case_ids": case_ids,
                             "status": "PASS" if passed else "FAIL", "evidence_kind": "LIVE-API", **facts})
        print(f"{name}: {'PASS' if passed else 'FAIL'}", flush=True)

    async def request(self, actor: str | None, method: str, path: str, *, body=None, files=None, data=None):
        self.client.cookies.clear()
        token = self.accounts.get(actor or "", {}).get("token")
        started = time.perf_counter()
        response = await self.client.request(method, "/api/v1" + path,
                                             headers={"Authorization": f"Bearer {token}"} if token else {},
                                             json=body, files=files, data=data)
        retry_after = response.headers.get("Retry-After", "")
        self.retry_after_seconds = int(retry_after) if response.status_code == 429 and retry_after.isdigit() else None
        self.requests.append({"actor": actor or "anonymous", "method": method, "path": path,
                              "status": response.status_code, "latency_ms": round((time.perf_counter()-started)*1000)})
        try:
            value = response.json()
        except ValueError:
            value = None
        return response.status_code, value

    async def account(self, actor: str) -> None:
        account = {"email": f"accept-{secrets.token_hex(10)}@example.com",
                   "password": f"Acceptance!9{secrets.token_hex(12)}"}
        self.secret_values.extend([account["email"], account["password"]])
        code, value = await self.request(None, "POST", "/auth/register", body={
            **account, "full_name": f"Disposable acceptance {actor}"})
        if code == 429 and self.retry_after_seconds is not None and self.retry_after_seconds <= 65:
            # Setup only: respect the real limiter; never clear its Redis key.
            self.record(f"setup_register_backoff_{actor}", [], True,
                        retry_after_seconds=self.retry_after_seconds, expected_rate_limit=True)
            await asyncio.sleep(self.retry_after_seconds + 1)
            code, value = await self.request(None, "POST", "/auth/register", body={
                **account, "full_name": f"Disposable acceptance {actor}"})
        self.record(f"register_{actor}", ["SETUP-01", "AUTH-01"], code == 201, http_status=code)
        if code != 201:
            raise RuntimeError("Disposable registration unavailable")
        account["id"] = value["user"]["id"]
        code, value = await self.request(None, "POST", "/auth/login", body={
            "email": account["email"], "password": account["password"]})
        if code == 429 and self.retry_after_seconds is not None and self.retry_after_seconds <= 65:
            self.record(f"setup_login_backoff_{actor}", [], True,
                        retry_after_seconds=self.retry_after_seconds, expected_rate_limit=True)
            await asyncio.sleep(self.retry_after_seconds + 1)
            code, value = await self.request(None, "POST", "/auth/login", body={
                "email": account["email"], "password": account["password"]})
        if code != 200:
            raise RuntimeError("Disposable login unavailable")
        account.update(token=value["access_token"], refresh=value["refresh_token"])
        self.secret_values.extend([account["token"], account["refresh"]])
        self.accounts[actor] = account
        self.record(f"login_{actor}", ["AUTH-04", "AUTH-06"], value["user"]["id"] == account["id"], http_status=code)

    async def workspace(self, actor: str, name: str) -> str:
        code, value = await self.request(actor, "POST", "/workspaces", body={"name": name})
        if code != 201:
            raise RuntimeError("Disposable workspace unavailable")
        wid = value["id"]
        self.workspaces.append(wid)
        correct = False
        visibility = []
        for attempt in range(10):
            async with AsyncSessionLocal() as db:
                workspace = await db.get(Workspace, UUID(wid))
                member = await db.scalar(select(WorkspaceUser).where(
                    WorkspaceUser.workspace_id == UUID(wid), WorkspaceUser.user_id == UUID(self.accounts[actor]["id"])))
                visibility.append({"workspace_visible": workspace is not None, "membership_visible": member is not None})
                correct = workspace is not None and str(workspace.owner_id) == self.accounts[actor]["id"] and member is not None and member.role == "OWNER"
            if correct:
                break
            if attempt < 9:
                await asyncio.sleep(0.1)
        self.record(f"create_workspace_{actor}_{len(self.workspaces)}", ["SETUP-03"], correct,
            workspace_id=wid, db_readbacks=visibility, readback_deadline_seconds=1,
            scope="Bounded post-response DB readback; no repeated POST and no commit-before-response/fault guarantee")
        return wid

    async def auth_checks(self) -> None:
        owner = self.accounts["UO"]
        for payload, name in [({"email": "invalid", "password": "valid-password"}, "invalid_email"),
                              ({"email": owner["email"], "password": "short"}, "short_password")]:
            code, _ = await self.request(None, "POST", "/auth/register", body=payload)
            self.record(name, ["AUTH-02", "AUTH-03"], code == 422, http_status=code)
        code, _ = await self.request(None, "POST", "/auth/register", body={
            "email": owner["email"], "password": owner["password"]})
        self.record("duplicate_email", ["AUTH-02"], code == 409, http_status=code)
        code, _ = await self.request(None, "POST", "/auth/login", body={
            "email": owner["email"], "password": "Incorrect-password!9"})
        self.record("incorrect_password", ["AUTH-04"], code == 401, http_status=code)
        code, _ = await self.request(None, "GET", "/auth/me")
        self.record("me_unauthenticated", ["AUTH-09"], code == 401, http_status=code)
        # A separate real login is used so rotation does not revoke the main probe session.
        code, value = await self.request(None, "POST", "/auth/login", body={
            "email": owner["email"], "password": owner["password"]})
        if code != 200:
            raise RuntimeError("Session rotation setup failed")
        original = value["refresh_token"]
        self.secret_values.extend([original, value["access_token"]])
        results = await asyncio.gather(*[self.request(None, "POST", "/auth/refresh", body={"refresh_token": original}) for _ in range(2)])
        statuses = sorted(code for code, _ in results)
        self.record("refresh_concurrent_replay", ["AUTH-08"], statuses == [200, 401], http_statuses=statuses)
        for status, pair in results:
            if status != 200:
                continue
            self.secret_values.extend([pair["access_token"], pair["refresh_token"]])
            self.accounts["rotation"] = {"token": pair["access_token"], "refresh": pair["refresh_token"]}
            code, _ = await self.request("rotation", "POST", "/auth/logout")
            after, _ = await self.request("rotation", "GET", "/auth/me")
            self.record("logout_without_refresh_body_revokes_sid", ["AUTH-11"], code == 200 and after == 401,
                        logout_status=code, old_access_status=after)

    async def acl_checks(self, wid: str) -> None:
        path = f"/workspaces/{wid}"
        for actor in (None, "UX"):
            code, _ = await self.request(actor, "GET", path)
            self.record(f"workspace_read_denied_{actor}", ["ACL-07"], code in {401, 403, 404}, http_status=code)
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, value = await self.request("UO", "POST", path + "/members", body={"email": self.accounts[actor]["email"], "role": role})
            self.record(f"add_{role}", ["ACL-03"], code == 201 and value.get("role") == role, http_status=code)
            code, _ = await self.request(actor, "GET", path)
            self.record(f"read_{role}", ["ACL-01"], code == 200, http_status=code)
            for method, payload in (("PUT", {"name": "must-not-rename"}), ("DELETE", None)):
                code, _ = await self.request(actor, method, path, body=payload)
                self.record(f"{role}_{method}_workspace_denied", ["ACL-03"], code == 403, http_status=code)
        code, _ = await self.request("UO", "POST", path + "/leave")
        self.record("owner_cannot_orphan_workspace", ["ACL-04"], code == 403, http_status=code)
        for query, name in (("", "list"), ("/overview", "overview")):
            code, _ = await self.request("UX", "GET", path + query)
            self.record(f"outsider_workspace_{name}", ["ACL-07"], code in {403, 404}, http_status=code)
        surfaces = {
            "documents": f"/documents?workspace_id={wid}&limit=1",
            "search": f"/search/index?workspace_id={wid}&query=Alfa",
            "analytics": f"/analytics/dashboard?workspace_id={wid}",
            "study": f"/study/runs?workspace_id={wid}",
            "memory": f"/memori/pending-facts/{self.accounts['UO']['id']}?workspace_id={wid}",
        }
        for name, route in surfaces.items():
            code, _ = await self.request("UX", "GET", route)
            self.record(f"outsider_{name}", ["ACL-07", "SEC-02"], code in {403, 404}, http_status=code)
        code, _ = await self.request("UV", "PUT", path + f"/members/{self.accounts['UE']['id']}", body={"role": "VIEWER"})
        self.record("viewer_cannot_change_member_role", ["ACL-03"], code == 403, http_status=code)
        code, _ = await self.request("UO", "DELETE", path + f"/members/{self.accounts['UE']['id']}")
        after, _ = await self.request("UE", "GET", path)
        self.record("revoke_member_denies_existing_session", ["ACL-09"], code == 200 and after in {403, 404}, http_statuses=[code, after])
        for actor in ("UO", "UE", "UV", "UX"):
            code, _ = await self.request(actor, "GET", "/admin/users")
            self.record(f"nonadmin_admin_users_{actor}", ["ADMIN-01"], code == 403, http_status=code)

    async def identity_checks(self) -> None:
        from jose import jwt
        from datetime import timedelta

        owner = self.accounts["UO"]
        for email, name in ((owner["email"].upper(), "uppercase"), ("  " + owner["email"] + "  ", "whitespace")):
            code, _ = await self.request(None, "POST", "/auth/register", body={"email": email, "password": owner["password"]})
            self.record(f"duplicate_identity_{name}", ["AUTH-02"], code == 409, http_status=code)
        for payload, label in (({}, "empty"), ({"email": "invalid", "password": "fixture-password"}, "invalid_email"),
                               ({"email": "fixture@example.com", "password": "short"}, "short_password"),
                               ({"email": "fixture@example.com", "password": "x" * 65}, "long_password")):
            code, _ = await self.request(None, "POST", "/auth/register", body=payload)
            self.record(f"register_validation_{label}", ["AUTH-02", "AUTH-03"], code == 422, http_status=code)
        code, info = await self.request("UO", "GET", "/auth/me")
        self.record("me_principal_matches_created_user", ["AUTH-06"], code == 200 and info["id"] == owner["id"] and info["role_global"] == "USER", http_status=code)
        errors = []
        for email, password in ((owner["email"], "wrong-fixture-password"),
                                (f"absent-{secrets.token_hex(8)}@example.com", owner["password"])):
            code, body = await self.request(None, "POST", "/auth/login", body={"email": email, "password": password})
            public_error = body.get("error", {}) if isinstance(body, dict) else {}
            errors.append((code, {key: value for key, value in public_error.items() if key != "correlation_id"}))
        self.record("login_unknown_and_wrong_password_uniform", ["AUTH-04"], errors[0] == errors[1] and errors[0][0] == 401,
                    http_statuses=[x[0] for x in errors])
        inactive_id = UUID(self.accounts["UX"]["id"])
        try:
            async with AsyncSessionLocal() as db:
                inactive = await db.get(User, inactive_id)
                inactive.is_active = False
                await db.commit()
            code, value = await self.request(None, "POST", "/auth/login", body={
                "email": self.accounts["UX"]["email"], "password": self.accounts["UX"]["password"]})
            self.record("inactive_login_issues_no_tokens", ["AUTH-04"], code == 401 and "access_token" not in value, http_status=code)
            code, _ = await self.request("UX", "GET", "/auth/me")
            self.record("inactive_existing_session_denied", ["AUTH-04"], code == 403, http_status=code)
        finally:
            async with AsyncSessionLocal() as db:
                (await db.get(User, inactive_id)).is_active = True
                await db.commit()
        for i in range(3):
            code, pair = await self.request(None, "POST", "/auth/login", body={"email": " " + owner["email"].upper() + " ", "password": owner["password"]})
            if code != 200:
                raise RuntimeError("Identity rotation setup failed")
            self.secret_values.extend([pair["access_token"], pair["refresh_token"]])
            results = await asyncio.gather(*(self.request(None, "POST", "/auth/refresh", body={"refresh_token": pair["refresh_token"]}) for _ in range(2)))
            statuses = sorted(s for s, _ in results)
            self.record(f"refresh_race_round_{i+1}", ["AUTH-08"], statuses == [200, 401], http_statuses=statuses)
            status, current = next((s, v) for s, v in results if s == 200)
            self.secret_values.extend([current["access_token"], current["refresh_token"]])
            actor = f"identity_rotation_{i}"
            self.accounts[actor] = {"token": current["access_token"], "refresh": current["refresh_token"]}
            code, _ = await self.request(None, "POST", "/auth/refresh", body={"refresh_token": pair["refresh_token"]})
            self.record(f"old_refresh_replay_{i+1}", ["AUTH-08"], code == 401, http_status=code)
        original_claims = jwt.get_unverified_claims(owner["token"])
        foreign_sid = jwt.get_unverified_claims(self.accounts["UX"]["token"])["sid"]
        cases = [
            ("missing_sid", {k: v for k, v in original_claims.items() if k != "sid"}, settings.jwt_secret_key),
            ("foreign_sid", {**original_claims, "sid": foreign_sid}, settings.jwt_secret_key),
            ("malformed_role", {**original_claims, "role": {}}, settings.jwt_secret_key),
            ("expired", {**original_claims, "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, settings.jwt_secret_key),
            ("wrong_signature", original_claims, secrets.token_urlsafe(40)),
        ]
        for label, claims, key in cases:
            token = jwt.encode(claims, key, algorithm=settings.jwt_algorithm)
            self.secret_values.append(token)
            self.accounts["invalid_identity"] = {"token": token}
            code, _ = await self.request("invalid_identity", "GET", "/auth/me")
            self.record(f"invalid_access_{label}", ["AUTH-09"], code == 401, http_status=code)
        self.accounts.pop("invalid_identity", None)
        # Negative OTP schema tests do not send mail or read a user's code.
        for payload in ({"email": owner["email"], "intent_id": "other", "otp": "123456"},
                        {"email": owner["email"], "intent_id": "email_verify", "otp": "abcdef"}):
            code, _ = await self.request(None, "POST", "/auth/otp/verify", body=payload)
            self.record("otp_schema_rejects_invalid_intent_or_code", ["MAIL-08"], code == 422, http_status=code)

    async def workspace_checks(self, wid: str) -> None:
        """Owned workspace lifecycle and direct member-management permissions."""
        path = f"/workspaces/{wid}"
        owner_id = self.accounts["UO"]["id"]
        for invalid in ("", "   ", "x" * 256):
            for method, route in (("POST", "/workspaces"), ("PUT", path)):
                code, _ = await self.request("UO", method, route, body={"name": invalid})
                self.record(f"workspace_invalid_name_{method}_{len(invalid)}", ["ACL-02"], code == 422, http_status=code)
        new_name = f"Owned renamed {self.tag}"
        code, _ = await self.request("UO", "PUT", path, body={"name": "  " + new_name + "  "})
        reread, value = await self.request("UO", "GET", path)
        listed, values = await self.request("UO", "GET", "/workspaces")
        matches = [row for row in values.get("workspaces", []) if row["id"] == wid]
        self.record("workspace_rename_reload_list", ["ACL-02"], code == reread == listed == 200
                    and value["name"] == new_name and len(matches) == 1 and matches[0]["name"] == new_name)
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, _ = await self.request("UO", "POST", path + "/members", body={"email": self.accounts[actor]["email"], "role": role})
            self.record(f"workspace_add_{role}", ["ACL-03"], code == 201, http_status=code)
        for actor in (None, "UX", "UE", "UV"):
            for method, route, payload in (
                ("POST", path + "/members", {"email": self.accounts["UX"]["email"], "role": "VIEWER"}),
                ("PUT", path + f"/members/{self.accounts['UE']['id']}", {"role": "VIEWER"}),
                ("DELETE", path + f"/members/{self.accounts['UE']['id']}", None),
                ("PUT", path, {"name": "must-not-rename"}),
                ("DELETE", path, None),
            ):
                code, _ = await self.request(actor, method, route, body=payload)
                async with AsyncSessionLocal() as db:
                    ws = await db.get(Workspace, UUID(wid))
                    roles = dict((await db.execute(select(WorkspaceUser.user_id, WorkspaceUser.role)
                        .where(WorkspaceUser.workspace_id == UUID(wid)))).all())
                unchanged = ws is not None and ws.name == new_name and str(ws.owner_id) == owner_id
                unchanged = unchanged and len(roles) == 3 and roles.get(UUID(self.accounts['UE']['id'])) == "EDITOR"
                self.record(f"workspace_denied_{actor}_{method}_{route.rsplit('/', 1)[-1]}", ["ACL-03", "ACL-18"],
                            code == (401 if actor is None else 403) and unchanged, http_status=code, database_unchanged=unchanged)
        for method, route, payload in (
            ("POST", path + "/leave", None),
            ("DELETE", path + "/members/" + owner_id, None),
            ("PUT", path + "/members/" + owner_id, {"role": "VIEWER"}),
        ):
            code, _ = await self.request("UO", method, route, body=payload)
            self.record(f"workspace_owner_invariant_{method}", ["ACL-04"], code == 403, http_status=code)
        for role in ("VIEWER", "EDITOR"):
            member_id = self.accounts["UE"]["id"]
            code, value = await self.request("UO", "PUT", path + "/members/" + member_id, body={"role": role})
            async with AsyncSessionLocal() as db:
                actual = await db.scalar(select(WorkspaceUser.role).where(WorkspaceUser.workspace_id == UUID(wid), WorkspaceUser.user_id == UUID(member_id)))
            self.record(f"workspace_owner_role_change_{role}", ["ACL-03"], code == 200 and value.get("role") == role and actual == role)
        code, _ = await self.request("UO", "POST", path + "/members", body={"email": "  " + self.accounts['UE']['email'].upper() + "  ", "role": "VIEWER"})
        self.record("workspace_duplicate_member_canonical_email", ["ACL-03"], code == 409, http_status=code)
        code, _ = await self.request("UO", "PUT", path + "/members/" + self.accounts['UX']['id'], body={"role": "VIEWER"})
        self.record("workspace_missing_member_update_is_not_500", ["ACL-03"], code == 404, http_status=code)
        outcomes = await asyncio.gather(*(self.request("UO", "POST", path + "/members", body={"email": self.accounts['UX']['email'], "role": "VIEWER"}) for _ in range(2)))
        statuses = sorted(code for code, _ in outcomes)
        self.record("workspace_concurrent_duplicate_member_one_row", ["ACL-03"], statuses == [201, 409], http_statuses=statuses)
        for actor in ("UE", "UV", "UX"):
            code, _ = await self.request("UO", "DELETE", path + "/members/" + self.accounts[actor]['id'])
            after, _ = await self.request(actor, "GET", path)
            self.record(f"workspace_revoke_{actor}", ["ACL-03", "ACL-09"], code == 200 and after == 403, http_statuses=[code, after])
        async with AsyncSessionLocal() as db:
            ws = await db.get(Workspace, UUID(wid))
            memberships = list((await db.scalars(select(WorkspaceUser).where(WorkspaceUser.workspace_id == UUID(wid)))).all())
        self.record("workspace_owner_invariant_persisted", ["ACL-04"], str(ws.owner_id) == owner_id and len(memberships) == 1
                    and str(memberships[0].user_id) == owner_id and memberships[0].role == "OWNER")

    async def category_checks(self, wid: str) -> None:
        route = f"/categories/{wid}"
        code, category = await self.request("UO", "POST", route, body={"name": "Acceptance owned category"})
        self.record("category_owner_create", ["KB-02"], code == 201, http_status=code)
        if code != 201:
            return
        cid = category["id"]
        self.category_id = cid
        code, value = await self.request("UX", "GET", route)
        leaked = isinstance(value, dict) and any(str(c.get("id")) == cid for c in value.get("categories", []))
        self.record("category_foreign_list_must_deny", ["ACL-07", "KB-02", "SEC-02"], code in {403, 404},
                    http_status=code, returned_owned_category=leaked, severity="S0")
        for actor in ("UV", "UX"):
            name = f"Unauthorized fixture change {actor}"
            code, _ = await self.request(actor, "PUT", f"/categories/{cid}", body={"name": name})
            async with AsyncSessionLocal() as db:
                current = await db.get(DocumentCategory, UUID(cid))
                changed = current is not None and current.name == name
            self.record(f"category_{actor}_write_must_deny", ["ACL-05" if actor == "UV" else "ACL-07", "KB-02", "SEC-02"],
                        code in {403, 404} and not changed, http_status=code, persisted_unauthorized_change=changed, severity="S0")
        # Restore only this probe's disposable fixture using the owning principal.
        code, _ = await self.request("UO", "PUT", f"/categories/{cid}", body={"name": "Acceptance owned category"})
        self.record("restore_owned_category_fixture", [], code == 200, http_status=code)

    async def input_checks(self, wid: str) -> None:
        for actor, name, content, expected in (("UO", "blocked.mp4", b"\x00\x00\x00\x18ftypmp42", {415}),
                                               ("UO", "empty.txt", b"", {415}),
                                               ("UO", "fake.pdf", b"not a PDF", {415}),
                                               ("UV", "viewer.txt", b"Viewer must not upload.", {403}),
                                               ("UX", "foreign.txt", b"Outsider must not upload.", {403,404})):
            code, _ = await self.request(actor, "POST", f"/workspaces/{wid}/documents/upload",
                                         files={"file": (name, content, "application/octet-stream")})
            self.record(f"upload_{name}", ["UPLOAD-11"] if name.endswith("mp4") else ["UPLOAD-03", "UPLOAD-04", "ACL-05"],
                        code in expected, http_status=code, expected_statuses=sorted(expected))
        for payload, name in (({"name": "   "}, "blank_workspace_name"), ({"name": "x"*256}, "long_workspace_name")):
            code, _ = await self.request("UO", "PUT", f"/workspaces/{wid}", body=payload)
            self.record(name, ["ACL-02"], code == 422, http_status=code)

    async def category_family_checks(self, wid: str, foreign_wid: str) -> None:
        """Focused ACL checks; metadata fixtures are not upload/ingestion evidence."""
        for actor, role in (("UE", "EDITOR"), ("UV", "VIEWER")):
            code, _ = await self.request("UO", "POST", f"/workspaces/{wid}/members", body={
                "email": self.accounts[actor]["email"], "role": role})
            self.record(f"category_setup_{role}", [], code == 201, http_status=code)
        await self.category_checks(wid)
        cid = self.category_id
        code, value = await self.request("UX", "POST", f"/categories/{foreign_wid}", body={"name": "Foreign fixture"})
        if code != 201:
            raise RuntimeError("Foreign category setup failed")
        foreign_cid = value["id"]
        async with AsyncSessionLocal() as db:
            doc = Document(workspace_id=UUID(wid), created_by=UUID(self.accounts["UO"]["id"]),
                           title="Category metadata fixture, not an uploaded source", doc_type="txt", source="acceptance_fixture")
            db.add(doc)
            await db.commit()
            doc_id = str(doc.id)
        self.record("category_metadata_fixture_scope", [], True, document_id=doc_id,
                    fixture_kind="Direct metadata only; no original/version/chunk/embedding or ingestion claim")
        try:
            for actor in ("UO", "UE", "UV"):
                code, _ = await self.request(actor, "GET", f"/categories/{wid}")
                self.record(f"category_read_{actor}", ["KB-02"], code == 200, http_status=code)
            mutations = [
                ("create", "POST", f"/categories/{wid}", {"name": "Must not be created"}),
                ("update", "PUT", f"/categories/{cid}", {"name": "Must not change"}),
                ("delete", "DELETE", f"/categories/{cid}", None),
                ("summary", "POST", f"/categories/{cid}/refresh-summary", None),
                ("categorize", "POST", f"/categories/documents/{doc_id}/categorize", None),
                ("assign", "PUT", f"/categories/documents/{doc_id}/category", {"category_id": cid}),
            ]
            for actor in ("UV", "UX"):
                for name, method, path, payload in mutations:
                    code, _ = await self.request(actor, method, path, body=payload)
                    self.record(f"category_deny_{actor}_{name}", ["ACL-05" if actor == "UV" else "ACL-07", "KB-02", "SEC-02"],
                                code in {403, 404}, http_status=code)
            async with AsyncSessionLocal() as db:
                current = await db.get(DocumentCategory, UUID(cid))
                stored = await db.get(Document, UUID(doc_id))
                self.record("category_denied_writes_leave_database_unchanged", ["KB-02", "SEC-02"],
                            current is not None and current.name == "Acceptance owned category" and stored.category_id is None)
            for actor in ("UO", "UE"):
                code, _ = await self.request(actor, "PUT", f"/categories/documents/{doc_id}/category", body={"category_id": foreign_cid})
                async with AsyncSessionLocal() as db:
                    assigned = (await db.get(Document, UUID(doc_id))).category_id
                self.record(f"category_cross_workspace_assignment_{actor}", ["KB-02", "SEC-02"],
                            code == 404 and assigned is None, http_status=code)
                code, value = await self.request(actor, "POST", f"/categories/{wid}", body={"name": f"Permitted {actor}"})
                self.record(f"category_create_{actor}", ["KB-02"], code == 201, http_status=code)
                created_id = value["id"]
                code, _ = await self.request(actor, "PUT", f"/categories/{created_id}", body={"name": f"Renamed {actor}"})
                self.record(f"category_update_{actor}", ["KB-02"], code == 200, http_status=code)
                for selected in (created_id, None):
                    code, _ = await self.request(actor, "PUT", f"/categories/documents/{doc_id}/category", body={"category_id": selected})
                    async with AsyncSessionLocal() as db:
                        assigned = (await db.get(Document, UUID(doc_id))).category_id
                    self.record(f"category_{'assign' if selected else 'unassign'}_{actor}", ["KB-02"],
                                code == 200 and str(assigned) == str(selected), http_status=code)
                code, _ = await self.request(actor, "DELETE", f"/categories/{created_id}")
                self.record(f"category_delete_{actor}", ["KB-02"], code == 204, http_status=code)
            code, _ = await self.request("UO", "DELETE", f"/workspaces/{wid}/members/{self.accounts['UV']['id']}")
            after, _ = await self.request("UV", "GET", f"/categories/{wid}")
            self.record("category_revoked_member_denied", ["ACL-09", "KB-02"], code == 200 and after == 404, http_status=after)
        finally:
            async with AsyncSessionLocal() as db:
                own_fixture = await db.get(Document, UUID(doc_id))
                if own_fixture is not None:
                    await db.delete(own_fixture)
                    await db.commit()

    async def save(self, error_type=None, *, retain_browser_sessions=()) -> None:
        for actor, account in self.accounts.items():
            if actor in retain_browser_sessions:
                continue
            if account.get("token"):
                try:
                    await self.client.post("/api/v1/auth/logout", headers={"Authorization": "Bearer " + account["token"]}, json={"refresh_token": account["refresh"]})
                except httpx.HTTPError:
                    pass
        result = {"completed_at": datetime.now(timezone.utc).isoformat(), "error_type": error_type,
                  "scope": "Local real API; disposable accounts/workspaces; no provider generation, OTP delivery, OAuth consent or production fault test",
                  "workspaces_retained": self.workspaces,
                  "actor_ids": {name: account.get("id") for name, account in self.accounts.items() if account.get("id")},
                  "retained_browser_actor_ids": {name: self.accounts[name]["id"] for name in retain_browser_sessions if name in self.accounts},
                  "requests": self.requests, "results": self.results,
                  "passed_subchecks": sum(r["status"] == "PASS" for r in self.results),
                  "failed_subchecks": sum(r["status"] == "FAIL" for r in self.results)}
        serialized = json.dumps(result, ensure_ascii=False)
        if any(secret and secret in serialized for secret in self.secret_values):
            raise RuntimeError("Secret evidence guard")
        write_json(self.directory / "api.json", result)
        await self.client.aclose()


async def preflight(directory: Path) -> None:
    names = ["MAX_FILE_SIZE", "ALLOWED_EXTENSIONS", "MALWARE_SCAN_MODE", "AGENTIC_MAX_STEPS", "AGENTIC_MAX_REPLANS",
             "AGENTIC_MAX_TOOL_CALLS", "AGENTIC_MAX_INPUT_TOKENS", "AGENTIC_MAX_OUTPUT_TOKENS", "AGENTIC_TIMEOUT_SECONDS",
             "otp_code_length", "otp_expire_minutes", "otp_resend_cooldown_seconds", "otp_max_verify_attempts"]
    config = {name: getattr(settings, name, None) for name in names}
    config["smtp_configured"] = all(bool(getattr(settings, name, None)) for name in ("smtp_host", "smtp_user", "smtp_password", "smtp_from"))
    async with AsyncSessionLocal() as db:
        await db.execute(text("SET TRANSACTION READ ONLY"))
        running = await db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.status.in_(["running", "recovering", "queued"])))
        study = await db.scalar(select(func.count()).select_from(Job).where(Job.type == JobType.TRANSFORMATION,
                                     Job.status.in_([JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING])))
        versions = list((await db.execute(text("SELECT version_num FROM alembic_version"))).scalars())
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=30, trust_env=False) as client:
        probes = {}
        for route in ("/api/health", "/api/v1/health", "/api/v1/health/ready"):
            response = await client.get(route)
            probes[route] = {"status": response.status_code, "body": response.json()}
        response = await client.get("/openapi.json")
        response.raise_for_status()
        spec = response.json()
        operations = [{"path": path, "method": method.upper(), "operation_id": value.get("operationId"),
                       "security": value.get("security", [])}
                      for path, methods in spec["paths"].items() for method, value in methods.items()
                      if method in {"get", "post", "put", "patch", "delete"}]
        write_json(directory / "openapi_operations.json", operations)
    write_json(directory / "preflight.json", {"measured_at": datetime.now(timezone.utc).isoformat(),
        "source_sha256": _source_fingerprint(), "config": config, "health": probes,
        "active_agent_runs": running, "active_transformation_jobs": study, "alembic_heads": versions,
        "runtime_operation_count": len(operations), "container_disk_free_bytes": shutil.disk_usage("/app").free,
        "secrets_included": False})


async def run(args) -> bool:
    directory = Path(args.output_dir)
    directory.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    write_json(directory / "started.json", {"started_at": datetime.now(timezone.utc).isoformat(),
                                           "source_before": before, "product_code_changes_permitted": False})
    await preflight(directory)
    probe = AcceptanceProbe(directory)
    error_type = None
    try:
        for actor in (("UO", "UX") if args.only == "identity" else ("UO", "UE", "UV", "UX")):
            await probe.account(actor)
        if args.only == "all":
            await probe.auth_checks()
        if args.only == "identity":
            await probe.identity_checks()
        else:
            wid = await probe.workspace("UO", f"final-acceptance-20261024-{directory.name}")
            foreign_wid = await probe.workspace("UX", f"final-isolation-20261024-{directory.name}")
            if args.only == "workspaces":
                await probe.workspace_checks(wid)
            elif args.only == "categories":
                await probe.category_family_checks(wid, foreign_wid)
            else:
                await probe.workspace("UO", f"final-learning-20261024-{directory.name}")
                await probe.acl_checks(wid)
                await probe.category_checks(wid)
                await probe.input_checks(wid)
    except Exception as exc:
        error_type = type(exc).__name__
        print(f"Probe interrupted: {error_type}", flush=True)
    finally:
        await probe.save(error_type=error_type)
        after = _source_fingerprint()
        write_json(directory / "source_check.json", {"source_before": before, "source_after": after,
                                                     "source_unchanged": before == after})
        await async_engine.dispose()
    return error_type is None and all(result["status"] == "PASS" for result in probe.results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--only", choices=("all", "categories", "identity", "workspaces"), default="all")
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
