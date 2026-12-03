from copy import deepcopy
import json


def without_peer_action(schema):
    schema = deepcopy(schema)
    schema.get('$defs', {}).pop('TeamMessageAction', None)
    schema['oneOf'] = [item for item in schema.get('oneOf', [])
                       if item.get('$ref') != '#/$defs/TeamMessageAction']
    schema.get('discriminator', {}).get('mapping', {}).pop('send_message', None)
    return schema


def isolate_worker_messages(messages):
    """Evaluation-only intervention: keep tasks, own tools/evidence and lead synthesis."""
    messages = deepcopy(messages)
    inbox = json.loads(messages[1]['content'])
    inbox['action_schema'] = without_peer_action(inbox['action_schema'])
    inbox['team_mailbox'] = []
    if not inbox.get('team_worker'):
        messages[1]['content'] = json.dumps(inbox, ensure_ascii=False, separators=(',', ':'))
        return messages, {'worker': False, 'peer_blocks_removed': 0}
    inbox['group_context'] = {}
    inbox['group_whiteboard'] = []
    inbox['shared_memory'] = []
    if inbox.get('team'):
        inbox['team']['completed_public_work'] = []
    messages[1]['content'] = json.dumps(inbox, ensure_ascii=False, separators=(',', ':'))
    retained, removed = [], 0
    for message in messages:
        try:
            value = json.loads(message['content'])
        except (TypeError, ValueError):
            value = None
        if isinstance(value, dict) and 'team_reply' in value:
            removed += 1
        else:
            retained.append(message)
    retained.append({'role': 'user', 'content': json.dumps({'evaluation_communication_policy': {
        'worker_mode': 'independent_source_work',
        'instruction': 'Complete the assigned task using your own granted sources/tools and finish. '
            'Peer messaging and peer answer context are unavailable. The coordinator will synthesize results.'}})})
    return retained, {'worker': True, 'peer_blocks_removed': removed,
        'own_evidence_count': len(inbox.get('evidence', []))}

"""Controlled real-route pilot. The scoring rubric is never injected here."""
import asyncio
from contextlib import ExitStack
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
from pathlib import Path
import secrets
import sys
import time
import traceback
from unittest.mock import patch
from uuid import UUID, uuid4

sys.path.insert(0, '/app')
logging.disable(logging.CRITICAL)
PROTOCOL = __PROTOCOL__
TASKS = __TASKS__
MODEL = PROTOCOL['model']
ROOT = Path('/tmp/' + PROTOCOL.get('cohort_id', 'product-evaluation-20261201-v2'))
WORKSPACE = UUID(PROTOCOL['workspace_id'])


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, default=str).encode()).hexdigest()


def source_snapshot():
    return {str(path.relative_to('/app')): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(Path('/app/app').rglob('*.py'))}


def input_estimate(value, encoding):
    image_count = 0

    def scrub(item):
        nonlocal image_count
        if isinstance(item, list):
            return [scrub(child) for child in item]
        if isinstance(item, dict):
            clean = {}
            for key, child in item.items():
                if key in ('inlineData', 'inline_data'):
                    image_count += 1
                    clean[key] = {'mimeType': child.get('mimeType'), 'data': '[image]'}
                else:
                    clean[key] = scrub(child)
            return clean
        return item

    prompt = {key: item for key, item in value.items() if key not in ('generationConfig', 'safetySettings')}
    text = json.dumps(scrub(prompt), ensure_ascii=False)
    # Pixels are not text tokens; reserve an explicitly estimated image allowance.
    return len(encoding.encode(text, disallowed_special=())) + image_count * 4096, image_count


def response_usage(response):
    try:
        values = [response.json()]
    except ValueError:
        values = []
        for line in response.text.splitlines():
            if line.startswith('data:'):
                try:
                    values.append(json.loads(line[5:].strip()))
                except ValueError:
                    pass
    usages = []
    for value in values:
        for item in value if isinstance(value, list) else [value]:
            if isinstance(item, dict):
                payload = item.get('response', item)
                if isinstance(payload, dict) and isinstance(payload.get('usageMetadata'), dict):
                    usages.append(payload['usageMetadata'])
    return {key: max((usage[key] for usage in usages if type(usage.get(key)) is int), default=None)
            for key in ('promptTokenCount', 'candidatesTokenCount', 'thoughtsTokenCount')}


def answer_outcome(messages, errors):
    if errors or not messages:
        return 'execution_incomplete'
    metadata = messages[-1].get('message_metadata') or {}
    quality = metadata.get('quality_scores') or metadata.get('quality') or {}
    agentic = quality.get('agentic') or {}
    if (metadata.get('agent_status') == 'refused'
            or agentic.get('verification_action') == 'refuse'):
        return 'controlled_refusal'
    return 'published'


class Campaign:
    def __init__(self):
        ROOT.mkdir(exist_ok=True)
        self.phase = sys.argv[1]
        lock = ROOT / 'protocol.json'
        if lock.exists():
            assert json.loads(lock.read_text()) == PROTOCOL, 'FROZEN_PROTOCOL_CHANGED'
        else:
            lock.write_text(json.dumps(PROTOCOL, ensure_ascii=False, indent=2), encoding='utf-8')
        self.state = json.loads((ROOT / 'state.json').read_text()) if (ROOT / 'state.json').exists() else {
            'schema': 'product-pilot-results:v1', 'protocol_sha256': digest(PROTOCOL),
            'task_prompts_sha256': digest(TASKS), 'calls': [], 'cases': [], 'checks': [], 'phases': {},
            'resources': [], 'prior_campaign_sends': PROTOCOL['physical_sends_before_this_cohort'], 'causal_learning_gain_measured': False}
        self.sid = uuid4()
        self.current = None
        self.manager = None
        self.account_route = ContextVar('campaign_account_route', default=None)
        self.before = source_snapshot()
        self.state['harness_revision'] = 4
        self.state['requested_model'] = MODEL

    def save(self):
        temp = ROOT / 'state.tmp'
        temp.write_text(json.dumps(self.state, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
        temp.replace(ROOT / 'state.json')

    def check(self, name, passed, **details):
        row = {'check': name, 'passed': bool(passed), **details}
        self.state['checks'].append(row)
        self.save()
        print('CHECK ' + json.dumps(row), flush=True)
        assert passed, name

    async def request(self, method, path, **kwargs):
        response = await self.client.request(method, '/api/v1' + path, **kwargs)
        if response.status_code >= 400:
            raise RuntimeError(f'API_{response.status_code}:{method}:{path}')
        return response.json()

    async def preflight(self):
        from sqlalchemy import select, func, text
        from app.db.models import Document, AgentRun, Job
        from app.db.session import AsyncSessionLocal
        from app.core.config import settings
        eligible = [account for account in self.manager._accounts_for_request()
                    if account.is_available and account.has_quota_for_model(MODEL)]
        self.state['account_preflight'] = {
            'observed_at_utc': datetime.now(timezone.utc).isoformat(),
            'model': MODEL,
            'eligible_by_metadata': len(eligible),
            'account_hashes': [hashlib.sha256(account.id.encode()).hexdigest()[:12]
                               for account in eligible],
            'generation_success_guaranteed': False,
        }
        self.check('authorized_model_account_available', bool(eligible))
        async with AsyncSessionLocal() as db:
            await db.execute(text('SET TRANSACTION READ ONLY'))
            documents = list(await db.scalars(select(Document).where(Document.workspace_id == WORKSPACE)))
            selected = []
            for title in PROTOCOL['sources']:
                rows = [row for row in documents if row.title == title and str(row.status).startswith('READY')]
                self.check('ready_source:' + title, len(rows) == 1)
                row = rows[0]
                selected.append({'id': str(row.id), 'title': row.title, 'status': str(row.status),
                    'checksum': row.content_checksum_sha256, 'updated_at': str(row.updated_at)})
            self.state['sources'] = selected
            self.state['active_runs_before'] = await db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.status.in_(['running', 'resume_queued'])))
            self.state['active_jobs_before'] = dict((await db.execute(select(Job.status, func.count()).where(Job.status.in_(['RUNNING', 'PROCESSING', 'QUEUED'])).group_by(Job.status))).all())
            self.state['runtime_limits'] = {key: getattr(settings, key) for key in (
                'AGENTIC_MAX_STEPS', 'AGENTIC_MAX_TOOL_CALLS', 'AGENTIC_MAX_INPUT_TOKENS',
                'AGENTIC_MAX_OUTPUT_TOKENS', 'AGENTIC_TIMEOUT_SECONDS')}
            await db.rollback()
        configs = {}
        for role, identifier in PROTOCOL['agent_ids'].items():
            agent = await self.request('GET', '/agents/' + identifier, params={'workspace_id': str(WORKSPACE)})
            self.check('enabled_agent:' + role, agent['status'] == 'enabled')
            self.check('bound_sources:' + role, set(agent['config']['document_ids']) <= {row['id'] for row in selected})
            configs[role] = {'id': identifier, 'revision': agent['current_revision'],
                'name': agent['name'], 'config_hash': digest(agent['config']), 'model': agent['config'].get('model'),
                'tool_ids': agent['config']['tool_ids'], 'skill_ids': agent['config']['skill_ids']}
        self.state['actors'] = configs
        groups = await self.request('GET', '/agents/groups', params={'workspace_id': str(WORKSPACE), 'limit': 100})
        candidates = [row for row in groups['items'] if row['config']['coordinator_id'] == PROTOCOL['agent_ids']['lead']]
        self.check('original_team_template_available', bool(candidates))
        template = candidates[0]
        members = await self.request('GET', '/agents/conversations/' + template['conversation_id'] + '/members', params={'workspace_id': str(WORKSPACE), 'limit': 100})
        self.check('four_original_team_members', {row['agent_id'] for row in members['items']} == set(PROTOCOL['agent_ids'].values()))
        self.state['team_template'] = template
        self.state['preflight_complete'] = True
        self.state['production_source_sha256'] = self.before
        self.save()
        print('PREFLIGHT ' + json.dumps({'sources': len(selected), 'actors': len(configs),
            'limits': self.state['runtime_limits'], 'generation_calls': len(self.state['calls'])}), flush=True)

    async def verify_configuration(self):
        from sqlalchemy import select
        from app.db.models import Document
        from app.db.session import AsyncSessionLocal
        assert self.state['preflight_complete']
        assert self.before == self.state['production_source_sha256'], 'SOURCE_CHANGED_SINCE_PREFLIGHT'
        for role, old in self.state['actors'].items():
            row = await self.request('GET', '/agents/' + old['id'], params={'workspace_id': str(WORKSPACE)})
            assert row['current_revision'] == old['revision'] and digest(row['config']) == old['config_hash'], 'ACTOR_CHANGED:' + role
        async with AsyncSessionLocal() as db:
            for old in self.state['sources']:
                row = await db.get(Document, UUID(old['id']))
                assert row and row.workspace_id == WORKSPACE and row.content_checksum_sha256 == old['checksum'] and str(row.updated_at) == old['updated_at'], 'DOCUMENT_CHANGED'
            await db.rollback()

    async def new_room(self, task_id, method):
        title = 'EXP01 PILOT ' + task_id + ' ' + method
        if method in ('team', 'team_nopeer'):
            config = self.state['team_template']['config']
            payload = {key: config[key] for key in ('description', 'appearance', 'skill_ids', 'member_instructions', 'max_rounds')}
            payload.update(name=title, enabled=True, coordinator_id=PROTOCOL['agent_ids']['lead'],
                member_ids=list(PROTOCOL['agent_ids'].values()), document_ids=[row['id'] for row in self.state['sources']],
                memory=[], whiteboard=[])
            room = await self.request('POST', '/agents/groups', params={'workspace_id': str(WORKSPACE)}, json=payload)
            identifier = room['conversation_id']
        else:
            room = await self.request('POST', f'/chat/workspaces/{WORKSPACE}/conversations', json={'title': title})
            identifier = room['id']
            if method == 'agent':
                await self.request('POST', f'/agents/conversations/{identifier}/members',
                    params={'workspace_id': str(WORKSPACE)}, json={'agent_id': PROTOCOL['agent_ids']['lead']})
        self.state['resources'].append({'type': 'conversation', 'id': identifier, 'task_id': task_id, 'method': method})
        self.save()
        return identifier

    async def run_case(self, task_id, method):
        from sqlalchemy import select
        from app.db.models import AgentRun
        from app.db.session import AsyncSessionLocal
        from app.db.team_task_models import AgentTeamTask, AgentTeamTaskAttempt
        assert self.phase == 'diagnose' or not self.state.get('circuit_open'), 'CIRCUIT_OPEN'
        key = task_id + ':' + method
        assert not any(row['key'] == key for row in self.state['cases']), 'PAIR_REPLAY_FORBIDDEN'
        task = next(row for row in TASKS['tasks'] if row['id'] == task_id)
        room = await self.new_room(task_id, method)
        row = {'key': key, 'task_id': task_id, 'method': method, 'conversation_id': room,
            'status': 'started', 'answer_quality': 'not_scored', 'started_at_utc': datetime.now(timezone.utc).isoformat(),
            'calls_start': len(self.state['calls']), 'events': []}
        self.state['cases'].append(row)
        self.current = row
        self.deadline = time.monotonic() + 240
        self.pending_input = self.pending_output = 0
        self.used_input = self.used_output = 0
        self.hashes = set()
        self.save()
        body = {'workspace_id': str(WORKSPACE), 'conversation_id': room, 'question': task['prompt'],
            'model': MODEL, 'document_ids': [source['id'] for source in self.state['sources']],
            'top_k': 5, 'execution_mode': 'rag' if method == 'rag' else 'auto',
            'max_agent_steps': PROTOCOL['max_agent_steps'], 'max_replans': PROTOCOL['max_replans'],
            'idempotency_key': 'product-pilot-20261201-' + key}
        if method == 'agent':
            body.update(agent_id=PROTOCOL['agent_ids']['lead'], agent_revision=self.state['actors']['lead']['revision'])
        started = time.monotonic()
        try:
            response = await asyncio.wait_for(self.client.post('/api/v1/chat/stream', json=body), timeout=250)
            row['http_status'] = response.status_code
            for block in response.text.replace('\r\n', '\n').split('\n\n'):
                kind = None
                fragments = []
                for line in block.splitlines():
                    if line.startswith('event:'):
                        kind = line[6:].strip()
                    elif line.startswith('data:'):
                        fragments.append(line[5:].strip())
                if kind and fragments:
                    row['events'].append({'type': kind, 'data': json.loads('\n'.join(fragments))})
            history = await self.request('GET', f'/chat/conversations/{room}/messages')
            messages = history.get('items', history.get('messages', [])) if isinstance(history, dict) else history
            row['saved_messages'] = messages
            row['assistant_messages'] = [item for item in messages if str(item.get('role', '')).lower() == 'assistant']
            errors = [item for item in row['events'] if item['type'] in ('error', 'failed')]
            row['terminal_errors'] = errors
            row['status'] = answer_outcome(row['assistant_messages'], errors)
            async with AsyncSessionLocal() as db:
                runs = list(await db.scalars(select(AgentRun).where(AgentRun.conversation_id == UUID(room), AgentRun.user_id == self.user.id)))
                row['runs'] = [{'id': str(run.id), 'status': run.status, 'budget': run.budget_json,
                    'provenance': run.provenance_json} for run in runs]
                tasks = list(await db.scalars(select(AgentTeamTask).where(AgentTeamTask.root_run_id.in_([run.id for run in runs])))) if runs else []
                row['team_tasks'] = [{column.name: getattr(item, column.name) for column in AgentTeamTask.__table__.columns} for item in tasks]
                attempts = list(await db.scalars(select(AgentTeamTaskAttempt).where(AgentTeamTaskAttempt.task_id.in_([item.id for item in tasks])))) if tasks else []
                row['task_attempts'] = [{column.name: getattr(item, column.name) for column in AgentTeamTaskAttempt.__table__.columns if column.name != 'lease_token'} for item in attempts]
                await db.rollback()
        except BaseException as exc:
            row['status'] = 'execution_error'
            row['error_type'] = type(exc).__name__
            row['stack'] = traceback.format_exc()[-1600:]
            raise
        finally:
            row['wall_ms'] = round((time.monotonic() - started) * 1000)
            row['calls_end'] = len(self.state['calls'])
            row['observed_input_tokens'] = self.used_input
            row['observed_output_tokens'] = self.used_output
            self.current = None
            self.save()
            print('CASE ' + json.dumps({name: row.get(name) for name in ('key', 'status', 'wall_ms', 'calls_start', 'calls_end')}), flush=True)

    async def pilot(self):
        await self.verify_configuration()
        for task_id, method in PROTOCOL['pilot_order']:
            if self.state.get('circuit_open'):
                raise RuntimeError('PROVIDER_CIRCUIT_OPEN')
            await self.run_case(task_id, method)
            if self.state['cases'][-1]['status'] != 'published' and PROTOCOL.get('stop_on_incomplete_case'):
                self.state['pilot_stopped_after_incomplete_case'] = self.state['cases'][-1]['key']
                self.save()
                break
            if self.state['cases'][-1]['status'] != 'published' and self.state['cases'][-1]['calls_start'] == self.state['cases'][-1]['calls_end']:
                raise RuntimeError('ZERO_SEND_EXECUTION_FAILURE_INSPECT_BEFORE_CONTINUING')
        await self.verify_configuration()

    async def preflight_pilot(self):
        await self.preflight()
        await self.pilot()

    async def diagnose(self):
        await self.verify_configuration()
        prior = self.state['cases'][0]
        text = ''.join(item['data'].get('content', '') for item in prior['events'] if item['type'] == 'token')
        if not text.strip():
            text = 'Điều kiện mượn cần được kiểm tra trước khi lập phiếu [1].'
            self.state['diagnostic_fixture_origin'] = 'Explicit synthetic text; live buffered draft was never published'
        original = next(item for item in TASKS['tasks'] if item['id'] == 'PV30-03')
        TASKS['tasks'].append({**original, 'id': 'PV30-DIAG'})
        from app.services.infrastructure.ai_providers.manager import AIProviderManager

        async def fixture_stream(manager, *args, **kwargs):
            yield text

        async def fixture_completion(manager, *args, **kwargs):
            raise asyncio.TimeoutError('offline replay of review deadline')

        calls_before = len(self.state['calls'])
        with patch.object(AIProviderManager, 'stream_chat_completion', fixture_stream), patch.object(AIProviderManager, 'generate_completion', fixture_completion):
            await self.run_case('PV30-DIAG', 'rag')
        result = self.state['cases'].pop()
        result['scope'] = 'Offline provider-output fixture and forced review timeout; NOT live quality evidence'
        self.state.setdefault('diagnostic_cases', []).append(result)
        assert len(self.state['calls']) == calls_before, 'DIAGNOSTIC_SENT_PROVIDER_REQUEST'
        self.save()

    async def run(self):
        import httpx
        from fastapi import FastAPI
        from sqlalchemy import select, update
        from app.api.v1.chat import router as chat_router
        from app.api.v1.agents import router as agents_router
        from app.core.security import create_access_token
        from app.db.models import User, WorkspaceUser, RefreshToken
        from app.db.session import AsyncSessionLocal, async_engine
        from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
        from app.services.infrastructure.ai_providers.manager import AIProviderManager
        from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope
        from app.services.core.tokenizer_cache import load_encoding
        from app.services.agentic import actor_execution

        original_send = httpx.AsyncClient.send
        original_error = logging.Logger.error
        original_generate = cc.CloudCodeProviderManager.generate
        original_completion = AIProviderManager.generate_completion
        original_stream = AIProviderManager.stream_chat_completion
        original_parse_action = actor_execution.parse_action
        original_best_account = cc.CloudCodeProviderManager._get_best_account
        original_actor_messages = actor_execution.AgentActor.messages
        original_mailbox = actor_execution.IndependentAgentExecution.mailbox
        original_team_send = actor_execution.IndependentAgentExecution.send_team_message

        def is_ablated():
            return bool(self.current and self.current['method'] == 'team_nopeer')

        def isolated_messages(actor):
            messages = original_actor_messages(actor)
            if not is_ablated():
                return messages
            messages, receipt = isolate_worker_messages(messages)
            self.state.setdefault('ablation_receipts', []).append({'pair': self.current['key'], **receipt})
            self.save()
            return messages

        def isolated_mailbox(runtime, agent_id):
            return [] if is_ablated() else original_mailbox(runtime, agent_id)

        async def isolated_send(runtime, actor, action):
            if is_ablated():
                self.state.setdefault('blocked_ablation_messages', []).append({'pair': self.current['key']})
                self.save()
                return {'success': False, 'error_code': 'EVALUATION_PEER_COMMUNICATION_DISABLED'}
            return await original_team_send(runtime, actor, action)

        encoding = load_encoding('cl100k_base')

        def capture_error(logger, message, *args, **kwargs):
            exc = sys.exc_info()[1]
            if exc is not None:
                self.state.setdefault('caught_exceptions', []).append({'logger': logger.name,
                    'phase': self.phase, 'type': type(exc).__name__,
                    'frames': [{'file': Path(frame.filename).name, 'line': frame.lineno, 'function': frame.name}
                               for frame in traceback.extract_tb(exc.__traceback__)[-8:]]})
                self.save()
            return original_error(logger, message, *args, **kwargs)

        def inspect_action(raw):
            try:
                return original_parse_action(raw)
            except ValueError as exc:
                row = {'pair': self.current['key'] if self.current else None,
                    'type': type(exc).__name__, 'chars': len(raw) if isinstance(raw, str) else None,
                    'code': str(exc) if str(exc).startswith('AGENT_') else 'TYPED_VALIDATION_ERROR',
                    'errors': [{'type': item['type'], 'loc': item['loc']}
                        for item in exc.errors(include_input=False)] if hasattr(exc, 'errors') else []}
                if isinstance(exc, json.JSONDecodeError):
                    row['syntax'] = {'message': exc.msg, 'line': exc.lineno,
                        'column': exc.colno, 'position': exc.pos}
                if isinstance(raw, str):
                    value = raw.strip()
                    row['shape'] = {'starts_object': value.startswith('{'),
                        'ends_object': value.endswith('}'),
                        'starts_fence': value.startswith('```'),
                        'ends_fence': value.endswith('```')}
                    first = value.find('{')
                    row['shape']['first_character_codepoint'] = ord(value[0]) if value else None
                    row['shape']['leading_characters_before_object'] = first
                    if first >= 0:
                        prefix = value[:first].strip().lower()
                        row['shape']['prefix_category'] = (
                            'json_language_label' if prefix in ('json', 'json:', 'application/json') else
                            'xml_tag' if prefix.startswith('<') else
                            'markdown' if prefix.startswith(('#', '`', '*')) else
                            'other_text')
                        try:
                            candidate = json.loads(value[first:])
                            parsed = original_parse_action(value[first:])
                            row['shape']['suffix_is_valid_typed_action'] = True
                            row['shape']['suffix_action'] = parsed.action
                        except (TypeError, ValueError):
                            row['shape']['suffix_is_valid_typed_action'] = False
                try:
                    value = json.loads(raw)
                    if isinstance(value, dict):
                        row['object_keys'] = sorted(value)
                        row['field_types'] = {key: type(item).__name__ for key, item in value.items()}
                        known = {'tool', 'finish', 'wait', 'create_tasks', 'assign_tasks', 'send_message', 'read_skill', 'wait_for_tasks', 'call_agent', 'request_approval'}
                        row['action'] = value.get('action') if value.get('action') in known else 'unrecognized'
                except (TypeError, ValueError):
                    row['json_decodable'] = False
                self.state.setdefault('action_parse_failures', []).append(row)
                self.save()
                raise

        async def best_account(manager, *args, **kwargs):
            account, actual_model = await original_best_account(manager, *args, **kwargs)
            self.account_route.set({'account_hash': hashlib.sha256(account.id.encode()).hexdigest()[:12],
                'model': actual_model})
            return account, actual_model

        async def completion(manager, messages, model=None, user_id=None, **kwargs):
            try:
                return await original_completion(manager, messages, model=MODEL, user_id=user_id, **kwargs)
            except BaseException as exc:
                self.state.setdefault('routing_errors', []).append({'stage': 'completion', 'type': type(exc).__name__,
                    'frames': [{'file': Path(frame.filename).name, 'line': frame.lineno} for frame in traceback.extract_tb(exc.__traceback__)[-4:]]})
                self.save()
                raise

        async def stream(manager, messages, model=None, user_id=None, **kwargs):
            try:
                async for token in original_stream(manager, messages, model=MODEL, user_id=user_id, **kwargs):
                    yield token
            except BaseException as exc:
                self.state.setdefault('routing_errors', []).append({'stage': 'stream', 'type': type(exc).__name__,
                    'frames': [{'file': Path(frame.filename).name, 'line': frame.lineno} for frame in traceback.extract_tb(exc.__traceback__)[-4:]]})
                self.save()
                raise

        async def generate(manager, *args, **kwargs):
            assert kwargs.get('model') == MODEL, 'STRICT_MODEL_MISMATCH'
            kwargs.update(max_retries=1, auto_fallback=False)
            return await original_generate(manager, *args, **kwargs)

        original_stream_generate = cc.CloudCodeProviderManager.stream_generate

        async def stream_generate(manager, *args, **kwargs):
            assert kwargs.get('model') == MODEL, 'STRICT_STREAM_MODEL_MISMATCH'
            kwargs.update(max_retries=1, auto_fallback=False)
            async for token in original_stream_generate(manager, *args, **kwargs):
                yield token

        async def guarded(client, request, **kwargs):
            if request.url.host == 'product.test':
                return await original_send(client, request, **kwargs)
            is_generation = 'generatecontent' in request.url.path.lower()
            if not is_generation:
                if request.url.host not in ('daily-cloudcode-pa.googleapis.com', 'cloudcode-pa.googleapis.com', 'oauth2.googleapis.com', 'accounts.google.com'):
                    raise RuntimeError('NON_CLOUDCODE_HTTP_FORBIDDEN')
                return await original_send(client, request, **kwargs)
            if self.phase not in ('pilot', 'preflight_pilot') or self.current is None or self.state.get('circuit_open'):
                raise RuntimeError('GENERATION_NOT_ADMITTED')
            if self.state['prior_campaign_sends'] + len(self.state['calls']) >= 300 or len(self.state['calls']) >= PROTOCOL['pilot_send_cap']:
                self.state['circuit_open'] = 'PHYSICAL_SEND_CAP'
                self.save()
                raise RuntimeError('PHYSICAL_SEND_CAP')
            body = json.loads(request.content)
            if body.get('model') != MODEL or request.url.host != 'daily-cloudcode-pa.googleapis.com':
                self.state['circuit_open'] = 'MODEL_ENDPOINT_MISMATCH'
                self.save()
                raise RuntimeError('MODEL_ENDPOINT_MISMATCH')
            semantic = body.get('request', {})
            fingerprint = digest({key: value for key, value in semantic.items() if key not in ('sessionId', 'requestId')})
            if fingerprint in self.hashes:
                raise RuntimeError('IDENTICAL_PROVIDER_RETRY_FORBIDDEN')
            estimated, image_count = input_estimate(semantic, encoding)
            output = int(semantic.get('generationConfig', {}).get('maxOutputTokens') or 3200)
            if self.used_input + self.pending_input + estimated > 64000 or self.used_output + self.pending_output + output > 10000 or time.monotonic() >= self.deadline:
                raise RuntimeError('ROOT_BUDGET_PREFLIGHT_STOP')
            self.hashes.add(fingerprint)
            self.pending_input += estimated
            self.pending_output += output
            row = {'number': self.state['prior_campaign_sends'] + 1 + len(self.state['calls']), 'pair': self.current['key'],
                'model': MODEL, 'estimated_input_tokens': estimated, 'requested_output_tokens': output,
                'image_count': image_count, 'image_allowance_tokens_each': 4096,
                'request_sha256': fingerprint, 'started_at_utc': datetime.now(timezone.utc).isoformat()}
            row['account_route'] = self.account_route.get()
            row['request_structure'] = {'system_instruction_present': bool(semantic.get('systemInstruction')),
                'content_roles': [item.get('role') for item in semantic.get('contents', [])],
                'system_instruction_parts': len(semantic.get('systemInstruction', {}).get('parts', []))}
            row['egress_contract'] = {
                'hub_233_baseline': request.headers.get('user-agent') == cc.CLOUDCODE_USER_AGENT
                    and request.headers.get('user-agent', '').startswith('antigravity/hub/2.33.0 '),
                'header_body_user_agent_matches': request.headers.get('user-agent') == body.get('userAgent'),
                'claude_beta_present': request.headers.get('anthropic-beta') == 'claude-code-20250219',
                'consumer_has_no_billing_header': 'x-goog-user-project' not in request.headers
                    if body.get('project') == 'aicode-consumers' else None,
                'request_type': body.get('requestType'),
            }
            self.state['calls'].append(row)
            self.save()
            started = time.monotonic()
            observed_input, observed_output = estimated, output
            finalized = handed_off = False

            def finalize():
                nonlocal finalized
                if finalized:
                    return
                finalized = True
                self.pending_input -= estimated
                self.pending_output -= output
                self.used_input += observed_input
                self.used_output += observed_output
                row['wall_ms'] = round((time.monotonic() - started) * 1000)
                self.save()

            def record_usage(usage):
                nonlocal observed_input, observed_output
                if usage.get('promptTokenCount') is not None:
                    observed_input = usage['promptTokenCount']
                    row['input_tokens'] = observed_input
                if usage.get('candidatesTokenCount') is not None:
                    observed_output = usage['candidatesTokenCount']
                    row['output_tokens'] = observed_output
                if usage.get('thoughtsTokenCount') is not None:
                    row['thinking_tokens_separate'] = usage['thoughtsTokenCount']
                row['usage_source'] = 'provider' if 'input_tokens' in row else 'reserved_estimate'

            class TrackedStream(httpx.AsyncByteStream):
                def __init__(stream_self, underlying):
                    stream_self.underlying = underlying
                    stream_self.pending_line = b''

                async def __aiter__(stream_self):
                    try:
                        async for chunk in stream_self.underlying:
                            stream_self.pending_line += chunk
                            while b'\n' in stream_self.pending_line:
                                line, stream_self.pending_line = stream_self.pending_line.split(b'\n', 1)
                                if line.startswith(b'data:'):
                                    try:
                                        item = json.loads(line[5:].strip())
                                        payload = item.get('response', item) if isinstance(item, dict) else {}
                                        usage = payload.get('usageMetadata', {})
                                        if isinstance(usage, dict) and usage:
                                            record_usage(usage)
                                    except ValueError:
                                        pass
                            # Observe without buffering or delaying the product's first token.
                            yield chunk
                    except asyncio.CancelledError:
                        row['interruption'] = 'caller_deadline_or_cancellation'
                        self.state['circuit_open'] = 'CALLER_CANCELLED_INSPECT_BEFORE_CONTINUING'
                        raise
                    except BaseException as exc:
                        row['transport_error'] = type(exc).__name__
                        self.state['circuit_open'] = 'TRANSPORT_' + type(exc).__name__
                        raise
                    finally:
                        finalize()

                async def aclose(stream_self):
                    try:
                        await stream_self.underlying.aclose()
                    finally:
                        finalize()
            try:
                response = await original_send(client, request, **kwargs)
                row['http_status'] = response.status_code
                if response.status_code >= 400:
                    self.state['circuit_open'] = 'HTTP_' + str(response.status_code)
                if not response.is_stream_consumed:
                    response.stream = TrackedStream(response.stream)
                    handed_off = True
                    return response
                try:
                    usage = response_usage(response)
                    record_usage(usage)
                except (ValueError, AttributeError):
                    row['usage_source'] = 'reserved_estimate'
                return response
            except asyncio.CancelledError:
                row['interruption'] = 'caller_deadline_or_cancellation'
                self.state['circuit_open'] = 'CALLER_CANCELLED_INSPECT_BEFORE_CONTINUING'
                raise
            except BaseException as exc:
                row['transport_error'] = type(exc).__name__
                self.state['circuit_open'] = 'TRANSPORT_' + type(exc).__name__
                raise
            finally:
                if not handed_off:
                    finalize()

        started = time.monotonic()
        try:
            async with AsyncSessionLocal() as db:
                self.user = await db.scalar(select(User).where(User.email == '52300065@student.tdtu.edu.vn'))
                membership = await db.scalar(select(WorkspaceUser).where(WorkspaceUser.user_id == self.user.id, WorkspaceUser.workspace_id == WORKSPACE)) if self.user else None
                assert self.user and self.user.is_active and membership, 'AUTHORIZED_OWNER_REQUIRED'
                db.add(RefreshToken(id=self.sid, user_id=self.user.id, token_hash=hashlib.sha256(secrets.token_bytes(32)).hexdigest(),
                    expires_at=datetime.now(timezone.utc) + timedelta(hours=1), ip_address='127.0.0.1'))
                await db.commit()
            app = FastAPI()
            app.include_router(chat_router, prefix='/api/v1')
            app.include_router(agents_router, prefix='/api/v1')
            token = create_access_token(str(self.user.id), self.user.role_global, str(self.sid))
            with ExitStack() as stack:
                stack.enter_context(patch.object(httpx.AsyncClient, 'send', guarded))
                stack.enter_context(patch.object(logging.Logger, 'error', capture_error))
                stack.enter_context(patch.object(actor_execution, 'parse_action', inspect_action))
                stack.enter_context(patch.object(actor_execution.AgentActor, 'messages', isolated_messages))
                stack.enter_context(patch.object(actor_execution.IndependentAgentExecution, 'mailbox', isolated_mailbox))
                stack.enter_context(patch.object(actor_execution.IndependentAgentExecution, 'send_team_message', isolated_send))
                stack.enter_context(patch.object(cc.CloudCodeProviderManager, '_get_best_account', best_account))
                stack.enter_context(patch.object(AIProviderManager, 'generate_completion', completion))
                stack.enter_context(patch.object(AIProviderManager, 'stream_chat_completion', stream))
                stack.enter_context(patch.object(cc.CloudCodeProviderManager, 'generate', generate))
                stack.enter_context(patch.object(cc.CloudCodeProviderManager, 'stream_generate', stream_generate))
                stack.enter_context(patch.object(cc, 'CLOUDCODE_FALLBACK_URLS', cc.CLOUDCODE_FALLBACK_URLS[:1]))
                await cc.init_cloudcode_manager()
                self.manager = cc.get_cloudcode_manager()
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://product.test',
                    headers={'Authorization': 'Bearer ' + token}, timeout=260) as client:
                    self.client = client
                    if self.phase in ('pilot', 'preflight_pilot'):
                        async with AsyncSessionLocal() as db:
                            async with user_ai_provider_scope(db, self.user):
                                for account in self.manager._accounts_for_request():
                                    if not account.is_forbidden:
                                        await asyncio.wait_for(self.manager.refresh_account_quota(account.id), timeout=45)
                            await db.rollback()
                    await getattr(self, self.phase)()
            self.state['phases'][self.phase] = {'status': 'completed', 'wall_seconds': round(time.monotonic() - started, 3)}
        except BaseException as exc:
            self.state['phases'][self.phase] = {'status': 'failed', 'error_type': type(exc).__name__,
                'error': str(exc)[:200], 'stack': traceback.format_exc()[-1800:]}
        finally:
            async with AsyncSessionLocal() as db:
                await db.execute(update(RefreshToken).where(RefreshToken.id == self.sid).values(revoked_at=datetime.now(timezone.utc)))
                await db.commit()
            if self.manager:
                await self.manager.close()
            self.state['source_unchanged_during_phase'] = self.before == source_snapshot()
            self.state['generation_calls_total'] = self.state['prior_campaign_sends'] + len(self.state['calls'])
            self.save()
            await async_engine.dispose()
            print('FINAL_REPORT ' + json.dumps(self.state, ensure_ascii=False, default=str), flush=True)


asyncio.run(Campaign().run())
