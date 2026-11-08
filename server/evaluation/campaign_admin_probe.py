"""Owned admin API fixtures; no existing user's roles or credentials are changed."""
from __future__ import annotations

import argparse
import asyncio
import secrets
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select, update

from app.db.models import User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.product_acceptance_round import AcceptanceProbe, preflight, write_json
from evaluation.runner import _source_fingerprint


async def run(args) -> bool:
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    await preflight(out)
    probe = AcceptanceProbe(out)
    error = None
    admin_id = None
    try:
        for actor in ("UA", "UO", "UE", "UV"):
            await probe.account(actor)
        # Explicit fixture provisioning, not evidence of an admin signup feature.
        admin_id = UUID(probe.accounts["UA"]["id"])
        async with AsyncSessionLocal() as db:
            await db.execute(update(User).where(User.id == admin_id).values(role_global="ADMIN"))
            await db.commit()
        write_json(out / "setup.json", {"admin_fixture_id": str(admin_id),
            "scope": "New disposable account provisioned ADMIN in DB; no existing principal changed. Last-production-admin tests forbidden."})
        created_email = f"campaign-{secrets.token_hex(12)}@example.com"
        created_password = "Acceptance!9" + secrets.token_hex(16)
        probe.secret_values.extend([created_email, created_password])
        status, created = await probe.request("UA", "POST", "/admin/users", body={"email": created_email,
            "password": created_password, "full_name": "Owned admin-created inactive fixture", "is_active": False})
        probe.record("admin_creates_inactive_owned_user", ["ADMIN-03"], status == 201
            and created.get("created_by") == str(admin_id) and created.get("is_active") is False)
        if status == 201:
            status, _ = await probe.request(None, "POST", "/auth/login", body={"email": created_email, "password": created_password})
            probe.record("admin_created_inactive_cannot_login", ["ADMIN-03"], status in {401, 403})
        wid = await probe.workspace("UO", "Owned admin acceptance fixture")
        for actor in ("UE", "UV"):
            status, _ = await probe.request("UO", "POST", f"/workspaces/{wid}/members",
                body={"email": probe.accounts[actor]["email"], "role": "VIEWER"})
            probe.record(f"add_{actor}", ["SETUP-05"], status == 201)

        owner = probe.accounts["UO"]["id"]
        for method, path, body in (
            ("GET", "/admin/users", None),
            ("PATCH", f"/admin/workspaces/{wid}", {"name": "Forbidden normal caller"}),
            ("POST", f"/admin/workspaces/{wid}/transfer-owner", {"new_owner_id": probe.accounts["UE"]["id"]}),
        ):
            status, _ = await probe.request("UO", method, path, body=body)
            probe.record("non_admin_" + method + path, ["ADMIN-01"], status == 403, http_status=status)

        for offset in (0, 1):
            status, payload = await probe.request("UA", "GET", "/admin/users?limit=1&offset=" + str(offset))
            async with AsyncSessionLocal() as db:
                actual_total = await db.scalar(select(func.count()).select_from(User))
            probe.record(f"admin_total_offset_{offset}", ["ADMIN-02"], status == 200
                and payload["total"] == actual_total and len(payload["users"]) == 1
                and all(not ({"password_hash", "refresh_token", "access_token", "api_key"} & row.keys()) for row in payload["users"]))
        search_key = probe.accounts["UO"]["email"].split("@")[0]
        status, payload = await probe.request("UA", "GET", "/admin/users?q=" + search_key)
        probe.record("admin_search_exact_owned_user", ["ADMIN-02"], status == 200
            and payload["total"] == 1 and payload["users"][0]["id"] == owner)

        for method, suffix, body in (
            ("PATCH", f"/users/{owner}/workspaces/{wid}/membership", {"role": "EDITOR"}),
            ("DELETE", f"/users/{owner}/workspaces/{wid}/membership", None),
        ):
            status, _ = await probe.request("UA", method, "/admin" + suffix, body=body)
            probe.record("admin_preserves_owner_" + method, ["ACL-04", "ADMIN-07"], status == 409)

        # Real independent API transactions, repeated on this owned workspace.
        for attempt in range(3):
            outcomes = await asyncio.gather(*[
                probe.request("UA", "POST", f"/admin/workspaces/{wid}/transfer-owner",
                    body={"new_owner_id": probe.accounts[actor]["id"]})
                for actor in ("UE", "UV")])
            async with AsyncSessionLocal() as db:
                owners = list((await db.scalars(select(WorkspaceUser.user_id).where(
                    WorkspaceUser.workspace_id == UUID(wid), WorkspaceUser.role == "OWNER"))).all())
                actual_owner = await db.scalar(select(Workspace.owner_id).where(Workspace.id == UUID(wid)))
            probe.record(f"concurrent_admin_transfer_{attempt}", ["ACL-04", "ADMIN-07"],
                all(status == 200 for status, _ in outcomes) and len(owners) == 1 and owners[0] == actual_owner,
                http_statuses=[status for status, _ in outcomes], owner_count=len(owners))
        status, _ = await probe.request("UO", "PUT", f"/workspaces/{wid}", body={"name": "Stale owner must not rename"})
        probe.record("former_owner_write_denied", ["ACL-04"], status == 403)
        status, _ = await probe.request("UA", "POST", f"/admin/workspaces/{wid}/transfer-owner", body={"new_owner_id": owner})
        probe.record("restore_owned_fixture_owner", ["ADMIN-07"], status == 200)
        status, _ = await probe.request("UA", "PATCH", f"/admin/workspaces/{wid}", body={"name": "Renamed owned admin fixture"})
        read_status, payload = await probe.request("UO", "GET", f"/workspaces/{wid}")
        probe.record("admin_rename_persisted", ["ADMIN-07"], status == read_status == 200 and payload["name"] == "Renamed owned admin fixture")
        editor_id = probe.accounts["UE"]["id"]
        status, _ = await probe.request("UA", "PATCH", f"/admin/users/{editor_id}/workspaces/{wid}/membership", body={"role": "EDITOR"})
        read_status, members = await probe.request("UO", "GET", f"/workspaces/{wid}/members")
        member_rows = members if isinstance(members, list) else members.get("members", [])
        probe.record("admin_updates_member_role", ["ADMIN-07"], status == read_status == 200
            and any(str(row.get("user_id")) == editor_id and row.get("role") == "EDITOR" for row in member_rows))
        status, _ = await probe.request("UA", "DELETE", f"/admin/users/{editor_id}/workspaces/{wid}/membership")
        read_status, _ = await probe.request("UE", "GET", f"/workspaces/{wid}")
        probe.record("admin_removes_member", ["ADMIN-07"], status == 200 and read_status in {403, 404})
        status, additional = await probe.request("UA", "POST", f"/admin/users/{owner}/workspaces", body={"name": "Owned admin-created workspace"})
        probe.record("admin_creates_owned_workspace", ["ADMIN-07"], status == 201
            and additional.get("owner_id") == owner and additional.get("member_role") == "OWNER")
        if status == 201:
            probe.workspaces.append(additional["id"])
            list_status, listed = await probe.request("UA", "GET", f"/admin/users/{owner}/workspaces")
            probe.record("admin_lists_created_workspace", ["ADMIN-07"], list_status == 200
                and any(row["id"] == additional["id"] for row in listed.get("workspaces", [])))
            deleted, _ = await probe.request("UA", "DELETE", f"/admin/workspaces/{additional['id']}")
            probe.record("admin_deletes_additional_owned_workspace", ["ADMIN-07"], deleted == 200)

        target = probe.accounts["UV"]["id"]
        for active in (False, True):
            status, _ = await probe.request("UA", "PATCH", f"/admin/users/{target}", body={"is_active": active, "full_name": "Owned acceptance learner"})
            me_status, _ = await probe.request("UV", "GET", "/auth/me")
            # deps.get_current_user deliberately uses 403 for an inactive account.
            probe.record("admin_active_" + str(active), ["ADMIN-03"], status == 200 and me_status == (200 if active else 403),
                         mutation_status=status, me_status=me_status)
            lookup, profile = await probe.request("UA", "GET", "/admin/users?q=" + probe.accounts["UV"]["email"].split("@")[0])
            probe.record("admin_profile_persisted_" + str(active), ["ADMIN-03"], lookup == 200 and profile["total"] == 1
                and profile["users"][0]["is_active"] == active and profile["users"][0]["full_name"] == "Owned acceptance learner")
        for role in ("ADMIN", "USER"):
            status, _ = await probe.request("UA", "PATCH", f"/admin/users/{target}/role", body={"role": role})
            access_status, _ = await probe.request("UV", "GET", "/admin/users?limit=1")
            probe.record("admin_role_" + role, ["ADMIN-04"], status == 200 and access_status == (200 if role == "ADMIN" else 403))
        password = "Acceptance!9" + secrets.token_hex(16)
        probe.secret_values.append(password)
        status, _ = await probe.request("UA", "POST", f"/admin/users/{target}/reset-password", body={"new_password": password})
        revoked, _ = await probe.request("UV", "GET", "/auth/me")
        old_status, _ = await probe.request(None, "POST", "/auth/login", body={"email": probe.accounts["UV"]["email"], "password": probe.accounts["UV"]["password"]})
        new_status, pair = await probe.request(None, "POST", "/auth/login", body={"email": probe.accounts["UV"]["email"], "password": password})
        if new_status == 200:
            probe.secret_values.extend([pair["access_token"], pair["refresh_token"]])
            probe.accounts["UV"].update(token=pair["access_token"], refresh=pair["refresh_token"])
        probe.record("admin_reset_password_revokes_old_session", ["ADMIN-04"], status == 200 and revoked == old_status == 401 and new_status == 200)
        status, _ = await probe.request("UA", "POST", f"/admin/users/{target}/revoke-sessions")
        revoked, _ = await probe.request("UV", "GET", "/auth/me")
        probe.record("admin_explicit_session_revocation", ["ADMIN-04"], status == 200 and revoked == 401)
        status, _ = await probe.request("UA", "DELETE", f"/admin/workspaces/{wid}")
        after, _ = await probe.request("UO", "GET", f"/workspaces/{wid}")
        probe.record("admin_delete_owned_workspace", ["ADMIN-07"], status == 200 and after in {403, 404})
    except Exception as exc:
        error = type(exc).__name__
        print("admin probe stopped", error, flush=True)
    finally:
        if admin_id:
            async with AsyncSessionLocal() as db:
                await db.execute(update(User).where(User.id == admin_id).values(role_global="USER"))
                await db.commit()
        await probe.save(error_type=error)
        write_json(out / "source_check.json", {"source_before": before, "source_after": _source_fingerprint()})
        await async_engine.dispose()
    return error is None and all(row["status"] == "PASS" for row in probe.results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
