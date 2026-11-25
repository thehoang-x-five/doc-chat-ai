"""Read-only serving/catalog smoke; never send a model prompt or edit user data."""
import asyncio
import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from sqlalchemy import func, select, update

from app.core.security import create_token_pair
from app.db.models import RefreshToken, User, Workspace
from app.db.session import AsyncSessionLocal, async_engine
from app.schemas.agents import AgentWrite
from app.services.conversation.chat_pipeline import ChatPipeline
from app.services.study.document_file_repository import stage_answer_document
from evaluation.huhuhu_workspace_acceptance import protected_snapshot


async def main():
    result = {'started_at': datetime.now(timezone.utc).isoformat(), 'checks': [],
        'scope': 'Serving API catalog and file-error admission, no model or web calls.'}
    sid = None
    def check(name, passed):
        result['checks'].append({'name': name, 'passed': bool(passed)})
    try:
        async with AsyncSessionLocal() as db:
            user = await db.scalar(select(User).where(func.lower(User.email) == '52300065@student.tdtu.edu.vn',
                User.is_active.is_(True)))
            workspace = await db.get(Workspace, UUID('322ee8a9-ddc2-445d-9f71-af0b9f91829b'))
            assert user and workspace and workspace.name == 'huhuhu' and workspace.owner_id == user.id
            result['protected_before'] = await protected_snapshot(db)
            sid = uuid4()
            pair, digest, expiry = create_token_pair(str(user.id), user.role_global, str(sid))
            db.add(RefreshToken(id=sid, user_id=user.id, token_hash=digest, expires_at=expiry, ip_address='127.0.0.1'))
            await db.commit()
            async with httpx.AsyncClient(base_url='http://127.0.0.1:8000', timeout=30) as client:
                response = await client.get('/api/v1/agents/catalog', params={'workspace_id': str(workspace.id)},
                    headers={'Authorization': f'Bearer {pair.access_token}'})
            check('serving_agent_catalog_http200', response.status_code == 200)
            response.raise_for_status()
            catalog = response.json()
            for template in catalog['templates']:
                AgentWrite.model_validate({key: value for key, value in template.items() if key != 'id'})
            check('all_five_templates_fit_existing_schema', len(catalog['templates']) == 5)
            check('office_grant_opt_in_not_template_default', all('create_document_file:v1' not in item['config']['tool_ids']
                for item in catalog['templates']))
            assistant = next(item for item in catalog['capabilities'] if item['id'] == 'AssistantAgent')
            check('office_tool_available_for_explicit_grant', 'create_document_file:v1' in assistant['tool_ids'])
            result['template_tool_counts'] = {item['id']: len(item['config']['tool_ids']) for item in catalog['templates']}
            for state in ['error', 'unavailable']:
                value = await stage_answer_document(None, owner=user.id, workspace=workspace.id,
                    question='Create report.docx', answer='Verification unavailable.', binding={}, source_policy={'state': state})
                check(f'{state}_answer_creates_no_file', value == {'document_file_error': 'FILE_ANSWER_UNAVAILABLE'})
            result['cache_policy'] = ChatPipeline._CACHE_POLICY_VERSION
            check('new_chat_cache_policy_loaded', result['cache_policy'] == 'policy:v29-document-answer-availability')
            files = ['app/services/conversation/chat_pipeline.py', 'app/services/conversation/evidence_policy.py',
                'app/services/conversation/document_answer_repair.py', 'app/services/agentic/definitions.py',
                'app/services/study/document_file_repository.py', 'app/services/study/notebook_assistant_service.py']
            result['source_sha256'] = {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in files}
    finally:
        if sid:
            async with AsyncSessionLocal() as db:
                await db.execute(update(RefreshToken).where(RefreshToken.id == sid).values(revoked_at=datetime.now(timezone.utc)))
                await db.commit()
                result['evaluation_session_revoked'] = True
                result['protected_after'] = await protected_snapshot(db)
                check('documents_agents_skills_memory_unchanged', result['protected_before'] == result['protected_after'])
        await async_engine.dispose()
    result['passed'] = all(item['passed'] for item in result['checks'])
    result['completed_at'] = datetime.now(timezone.utc).isoformat()
    output = Path('evaluation/results/chat-file-live-serving-20261122-v1.json')
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'passed': result['passed'], 'checks': len(result['checks']), 'output': str(output)}))
    if not result['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    logging.disable(logging.CRITICAL)
    asyncio.run(main())
