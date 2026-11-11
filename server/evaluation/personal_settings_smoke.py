"""Disposable live HTTP/DB smoke; no real user's preferences or AI provider calls."""
import asyncio
import json
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
from sqlalchemy import delete, func, select

from app.core.security import hash_password
from app.db.models import LearningGoal, LearningTask, User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal


async def main():
    ids, spaces = [uuid4(), uuid4()], [uuid4(), uuid4()]
    password = secrets.token_urlsafe(24)
    users = [User(id=id, email=f'preferences-smoke-{id}@example.com', password_hash=hash_password(password), role_global='USER', email_verified_at=datetime.now(timezone.utc)) for id in ids]
    checks = []
    def check(name, passed):
        checks.append({'name': name, 'passed': bool(passed)})
        if not passed:
            raise AssertionError(name)

    async with AsyncSessionLocal() as db:
        try:
            db.add_all(users)
            await db.flush()
            db.add_all([Workspace(id=ws, owner_id=uid, name='Disposable personal settings smoke') for ws, uid in zip(spaces, ids)])
            await db.flush()
            db.add_all([WorkspaceUser(workspace_id=ws, user_id=uid, role='OWNER') for ws, uid in zip(spaces, ids)])
            now = datetime.now(timezone.utc)
            db.add_all([LearningGoal(user_id=ids[0], workspace_id=spaces[0], title=f'Disposable goal {index}', target_at=now+timedelta(days=1)) for index in range(2)])
            db.add(LearningTask(user_id=ids[0], workspace_id=spaces[0], title='Disposable due task', notes='', due_date=now.date(), status='doing'))
            await db.commit()
            async with httpx.AsyncClient(base_url='http://127.0.0.1:8000/api/v1', timeout=30) as client:
                check('anonymous_preferences_rejected', (await client.get('/preferences')).status_code == 401)
                headers = []
                for user in users:
                    response = await client.post('/auth/login', json={'email': user.email, 'password': password})
                    check('disposable_password_login', response.status_code == 200)
                    headers.append({'Authorization': f"Bearer {response.json()['access_token']}"})
                response = await client.get('/preferences', headers=headers[0])
                check('serving_preferences_defaults_loaded', response.status_code == 200 and response.json()['revision'] == 0)
                value = response.json()
                value['display'].update(text_size=16, code_wrap=True)
                value['reminders'].update(enabled=True, hour=0, timezone='Asia/Bangkok')
                response = await client.put('/preferences', headers=headers[0], json=value)
                check('serving_preferences_saved', response.status_code == 200 and response.json()['revision'] == 1)
                check('stale_write_conflicts', (await client.put('/preferences', headers=headers[0], json=value)).status_code == 409)
                own = await client.get('/preferences', headers=headers[0])
                other = await client.get('/preferences', headers=headers[1])
                check('settings_roundtrip_and_cross_account_isolation', own.json()['display']['text_size'] == 16 and other.json()['revision'] == 0)
                check('reject_foreign_user_field', (await client.put('/preferences', headers=headers[1], json={**value, 'user_id': str(ids[0])})).status_code == 422)
                response = await client.post('/notifications/sync', headers=headers[0])
                check('serving_sync_creates_specific_reminders', response.status_code == 200 and response.json()['created'] == 3)
                response = await client.post('/notifications/sync', headers=headers[0])
                check('serving_sync_is_idempotent', response.status_code == 200 and response.json()['created'] == 0)
                inbox = (await client.get('/notifications/inbox?category=learning', headers=headers[0])).json()
                check('filtered_inbox_has_all_goals_and_task', inbox['total'] == 3 and all(str(spaces[0]) in item['action_url'] for item in inbox['items']))
                foreign = await client.put(f"/notifications/{inbox['items'][0]['id']}/read", headers=headers[1])
                check('foreign_notification_cannot_be_marked', foreign.status_code == 404)
                check('mark_all_read', (await client.put('/notifications/read-all', headers=headers[0])).status_code == 200)
                check('unread_filter_and_total', (await client.get('/notifications/inbox?unread_only=true', headers=headers[0])).json()['total'] == 0)
                for header in headers:
                    await client.post('/auth/logout', headers=header)
        finally:
            await db.rollback()
            await db.execute(delete(Workspace).where(Workspace.id.in_(spaces)))
            await db.execute(delete(User).where(User.id.in_(ids)))
            await db.commit()
            remaining = await db.scalar(select(func.count(User.id)).where(User.id.in_(ids)))
            check('disposable_accounts_and_cascades_removed', remaining == 0)
            print(json.dumps({'scope': 'Live local API and PostgreSQL; owned disposable accounts/workspaces only; no AI, SMTP or OAuth claim.', 'checks': checks}, ensure_ascii=True))


if __name__ == '__main__':
    asyncio.run(main())
