"""Run actual learner services with rollback-isolated scripted fixtures."""
import asyncio
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
from pathlib import Path
import secrets
import sys
import time
from unittest.mock import patch
from uuid import UUID, uuid4

sys.path.insert(0, '/app')
logging.disable(logging.CRITICAL)
PROTOCOL = __PROTOCOL__
TEMPLATE_IDS = [UUID(value) for value in (
    'b2a2b4ab-9706-4391-b68c-144c9e719d58',
    'e2e8d832-c019-4fb6-b314-058b19727a2c',
    'a6a46255-c5f2-4b4b-919a-5a4847f24209',
    '43b72776-4c60-468a-90ef-f2c72f566531')]
TEMPLATE_WORKSPACE = UUID('339db128-9caf-4ae7-a29a-0ba40631cdc0')


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()


class Experiment:
    def __init__(self):
        self.workspace_id = None
        self.quiz_ids = []
        self.session_id = uuid4()
        self.state = {
            'schema': 'learner-automatic-check-results:v1',
            'evaluation_type': PROTOCOL['evaluation_type'],
            'data_origin': PROTOCOL['data_origin'],
            'human_participants': 0,
            'learning_gain_measured': False,
            'provider_calls': 0,
            'blocked_external_http_attempts': 0,
            'protocol_sha256': digest(PROTOCOL),
            'checks': [], 'stages': [], 'scored_quizzes': [],
            'started_at_utc': datetime.now(timezone.utc).isoformat(),
        }

    def check(self, name, passed, **details):
        self.state['checks'].append({'name': name, 'passed': bool(passed), **details})
        if not passed:
            raise AssertionError(name)

    async def request(self, method, path, expected=200, **kwargs):
        response = await self.client.request(method, '/api/v1' + path, **kwargs)
        self.check('http:' + method + ':' + path.split('/')[1], response.status_code == expected,
                   expected=expected, actual=response.status_code)
        return response.json() if response.content else None

    def session(self):
        from sqlalchemy.ext.asyncio import AsyncSession
        return AsyncSession(bind=self.connection, expire_on_commit=False,
                            join_transaction_mode='create_savepoint')

    async def profile(self):
        return await self.request('GET', '/study/learner-profile',
                                  params={'workspace_id': str(self.workspace_id)})

    async def decision(self, name, goal, action, title=None, max_minutes=20, approval=False):
        from app.services.agentic.adapters.learner_tools import register_learner_tools
        from app.services.agentic.budget import BudgetTracker
        from app.services.agentic.contracts import ExecutionContext, RunBudget
        from app.services.agentic.tool_registry import ToolRegistry
        from app.services.agents.learning_decision_agent import LearningDecisionAgent
        from app.services.learner.profile_service import concept_key
        async with self.session() as db:
            registry = ToolRegistry()
            register_learner_tools(registry, db)
            started = time.monotonic()
            result, profile, tools, evidence = await LearningDecisionAgent(
                registry, BudgetTracker(RunBudget(max_tool_calls=4, timeout_seconds=30))).decide(
                    context=ExecutionContext(user_id=self.owner_id, workspace_id=self.workspace_id,
                                             model_requested='auto'),
                    step_key='automatic_learner_check', goal=goal)
            primary = result.primary_action
            self.check(name + ':action', primary.action_type.value == action)
            self.check(name + ':minutes', 0 < primary.estimated_minutes <= max_minutes)
            if title is not None:
                self.check(name + ':topic', primary.concept_key == concept_key(title))
            if approval:
                self.check(name + ':approval', result.approval_required and primary.approval_required)
            scope = f'workspace:{self.workspace_id}:user:{self.owner_id}'
            self.check(name + ':evidence_scope', all(item.access_scope == scope for item in evidence))
            self.check(name + ':evidence_membership', set(primary.evidence_ids).issubset({item.id for item in evidence}))
            snapshot = {
                'stage': name, 'action': primary.action_type.value,
                'concept_key': primary.concept_key, 'estimated_minutes': primary.estimated_minutes,
                'approval_required': result.approval_required,
                'profile_confidence': profile.profile_confidence,
                'concepts': [{'key': item.concept_key, 'mastery': item.mastery,
                              'confidence': item.confidence, 'observations': item.attempts}
                             for item in profile.concepts],
                'tools': [row[0] for row in tools],
                'latency_ms': round((time.monotonic() - started) * 1000),
                'algorithm_version': result.algorithm_version,
            }
            self.state['stages'].append(snapshot)
            return snapshot

    async def clone(self, template):
        from app.db.models import StudyQuizSet
        async with self.session() as db:
            item = StudyQuizSet(
                id=uuid4(), workspace_id=self.workspace_id, created_by=self.owner_id,
                title=template.title, source_mode='manual', document_ids=[],
                questions_json=deepcopy(template.questions_json), source_chunks_json=[],
                meta_json={'evaluation_type': 'automated_integration_check',
                           'data_origin': 'scripted_answer_fixtures',
                           'template_quiz_id': str(template.id)})
            db.add(item)
            await db.commit()
            self.quiz_ids.append(item.id)
            return item

    async def attempt(self, template, correct, label):
        quiz = await self.clone(template)
        questions = quiz.questions_json
        answers = [q['correct_index'] if correct else (q['correct_index'] + 1) % len(q['options'])
                   for q in questions]
        path = f'/study/quizzes/{quiz.id}/attempt'
        payload = {'answers': answers, 'idempotency_key': 'auto-' + label,
                   'score': 5, 'total': 5, 'duration_seconds': 60}
        response = await self.request('PATCH', path, json=payload)
        expected = len(questions) if correct else 0
        self.check(label + ':server_grading', response['last_score'] == expected
                   and response['last_total'] == len(questions))
        before = await self.profile()
        await self.request('PATCH', path, json=payload)
        after = await self.profile()
        self.check(label + ':replay_no_new_observation',
                   len(before['signals']) == len(after['signals']))
        conflict = {**payload, 'answers': [(answers[0] + 1) % len(questions[0]['options']), *answers[1:]]}
        await self.request('PATCH', path, expected=422, json=conflict)
        invalid = {**payload, 'idempotency_key': 'invalid-' + label, 'answers': [99] * len(questions)}
        await self.request('PATCH', path, expected=422, json=invalid)
        final = await self.profile()
        self.check(label + ':rejected_requests_no_new_observation',
                   len(final['signals']) == len(before['signals']))
        self.state['scored_quizzes'].append({'label': label, 'topic': template.title,
                                            'score': response['last_score'],
                                            'total': response['last_total'],
                                            'answer_source': 'scripted_fixture'})

    async def exercise(self, templates):
        initial = await self.profile()
        self.check('empty_profile', not initial['concepts'] and not initial['signals'])
        await self.decision('cold_start', 'Tôi có 20 phút, tôi nên học gì tiếp?', 'diagnostic_quiz')
        await self.attempt(templates[0], False, 'low_1')
        await self.decision('one_observation', 'Tôi có 20 phút, tôi nên học gì tiếp?',
                            'diagnostic_quiz', templates[0].title)
        await self.attempt(templates[1], False, 'low_2')
        await self.decision('two_low_observations', 'Tôi có 20 phút, tôi nên học gì tiếp?',
                            'review_concept', templates[0].title)
        await self.attempt(templates[2], True, 'high_1')
        await self.attempt(templates[3], True, 'high_2')
        profile = await self.profile()
        self.check('quiz_not_item_unit', len(profile['signals']) == 4
                   and sum(item['attempts'] for item in profile['concepts']) == 4)
        expected = {templates[0].title: 0.25, templates[2].title: 0.75}
        self.check('beta_smoothing', all(abs(item['mastery'] - expected[item['title']]) < 1e-8
                   and item['attempts'] == 2 and item['confidence'] == 0.4 for item in profile['concepts']))
        await self.decision('warm_general', 'Tôi có 20 phút, tôi nên học gì tiếp?',
                            'review_concept', templates[0].title)
        await self.decision('explicit_strong_topic', 'Tôi muốn học về Khóa ngoại trong 20 phút',
                            'practice_quiz', templates[2].title)
        unknown = await self.decision('unobserved_topic', 'Tôi muốn học về mạng máy tính trong 7 phút',
                                      'diagnostic_quiz', max_minutes=7)
        self.check('unobserved_topic_no_borrowed_mastery', unknown['concept_key'] is None)
        await self.decision('short_session', 'Tôi muốn học về Phân quyền truy cập trong 7 phút',
                            'review_concept', templates[0].title, max_minutes=7)
        await self.decision('study_plan', 'Tạo kế hoạch học trong 20 phút cho tôi',
                            'create_study_plan', templates[0].title, approval=True)
        for index in range(4):
            await self.attempt(templates[index % 2], True, f'updated_{index + 1}')
        updated = await self.decision('updated_observations',
                                     'Tôi muốn học về Phân quyền truy cập trong 20 phút',
                                     'practice_quiz', templates[0].title)
        from app.services.learner.profile_service import concept_key
        target = next(item for item in updated['concepts'] if item['key'] == concept_key(templates[0].title))
        self.check('updated_profile_expected_value', target['observations'] == 6
                   and abs(target['mastery'] - 0.625) < 1e-8)
        self.check('updated_response_not_learning_claim',
                   self.state['stages'][2]['action'] != updated['action'])

    async def run(self):
        import httpx
        from fastapi import FastAPI
        from sqlalchemy import select, func
        from app.api.deps import get_db
        from app.api.v1.study import router as study_router
        from app.api.v1.workspaces import router as workspace_router
        from app.core.security import create_access_token
        from app.db.models import User, Workspace, RefreshToken, StudyQuizSet, LearningObservation
        from app.db.session import async_engine
        started = time.monotonic()
        self.state['source_sha256'] = {
            name: hashlib.sha256((Path('/app') / name).read_bytes()).hexdigest() for name in (
                'app/services/study/study_practice_service.py',
                'app/services/learner/profile_service.py',
                'app/services/learner/decision_engine.py',
                'app/services/agents/learning_decision_agent.py')}
        real_send = httpx.AsyncClient.send

        async def local_only(client, request, **kwargs):
            if request.url.host != 'product.test':
                self.state['blocked_external_http_attempts'] += 1
                raise RuntimeError('EXTERNAL_HTTP_FORBIDDEN')
            return await real_send(client, request, **kwargs)

        templates_before = None
        try:
            async with async_engine.connect() as connection:
                self.connection = connection
                transaction = await connection.begin()
                try:
                    async with self.session() as db:
                        by_id = {item.id: item for item in (await db.scalars(
                            select(StudyQuizSet).where(StudyQuizSet.id.in_(TEMPLATE_IDS)))).all()}
                        templates = [by_id[key] for key in TEMPLATE_IDS]
                        self.check('template_workspace_is_test_scope',
                                   all(item.workspace_id == TEMPLATE_WORKSPACE for item in templates))
                        self.owner_id = templates[0].created_by
                        user = await db.scalar(select(User).where(User.id == self.owner_id))
                        self.check('template_owner_active', user is not None and user.is_active
                                   and all(item.created_by == self.owner_id for item in templates))
                        templates_before = digest([{
                            'id': str(item.id), 'meta': item.meta_json,
                            'last': item.last_score, 'best': item.best_score,
                            'questions': item.questions_json} for item in templates])
                        db.add(RefreshToken(id=self.session_id, user_id=self.owner_id,
                            token_hash=hashlib.sha256(secrets.token_bytes(32)).hexdigest(),
                            expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
                            ip_address='127.0.0.1'))
                        await db.commit()
                        token = create_access_token(str(user.id), user.role_global, str(self.session_id))

                    async def isolated_db():
                        async with self.session() as db:
                            try:
                                yield db
                                await db.commit()
                            except BaseException:
                                await db.rollback()
                                raise

                    app = FastAPI()
                    app.include_router(study_router, prefix='/api/v1')
                    app.include_router(workspace_router, prefix='/api/v1')
                    app.dependency_overrides[get_db] = isolated_db
                    with patch.object(httpx.AsyncClient, 'send', local_only):
                        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                            base_url='http://product.test', headers={'Authorization': 'Bearer ' + token},
                            timeout=60) as client:
                            self.client = client
                            workspace = await self.request('POST', '/workspaces', expected=201,
                                json={'name': 'QA-AUTO-PERSONALIZATION-20261201-' + uuid4().hex[:8]})
                            self.workspace_id = UUID(workspace['id'])
                            await self.exercise(templates)
                            unauthenticated = await client.get('/api/v1/study/learner-profile',
                                params={'workspace_id': str(self.workspace_id)}, headers={'Authorization': ''})
                            self.check('unauthenticated_request_rejected', unauthenticated.status_code in (401, 403))
                    self.state['status'] = 'completed'
                finally:
                    await transaction.rollback()

            from app.db.session import AsyncSessionLocal
            async with AsyncSessionLocal() as db:
                if self.workspace_id is not None:
                    self.check('fixture_workspace_rolled_back', await db.scalar(
                        select(Workspace.id).where(Workspace.id == self.workspace_id)) is None)
                    self.check('fixture_observations_rolled_back', await db.scalar(
                        select(func.count()).select_from(LearningObservation).where(
                            LearningObservation.workspace_id == self.workspace_id)) == 0)
                    self.check('fixture_quizzes_rolled_back', await db.scalar(
                        select(func.count()).select_from(StudyQuizSet).where(
                            StudyQuizSet.workspace_id == self.workspace_id)) == 0)
                self.check('temporary_auth_session_rolled_back', await db.scalar(
                    select(RefreshToken.id).where(RefreshToken.id == self.session_id)) is None)
                if templates_before:
                    by_id = {item.id: item for item in (await db.scalars(select(StudyQuizSet).where(
                        StudyQuizSet.id.in_(TEMPLATE_IDS)))).all()}
                    after = digest([{'id': str(item.id), 'meta': item.meta_json,
                        'last': item.last_score, 'best': item.best_score, 'questions': item.questions_json}
                        for item in [by_id[key] for key in TEMPLATE_IDS]])
                    self.check('original_quizzes_unchanged', after == templates_before)
                await db.rollback()
            self.check('no_external_http', self.state['blocked_external_http_attempts'] == 0)
        except BaseException as exc:
            self.state.update(status='failed', error_type=type(exc).__name__, error=str(exc)[:200])
        finally:
            await async_engine.dispose()
            self.state['wall_seconds'] = round(time.monotonic() - started, 3)
            self.state['checks_passed'] = sum(row['passed'] for row in self.state['checks'])
            self.state['checks_total'] = len(self.state['checks'])
            self.state['methods'] = PROTOCOL
            print('RESULT_JSON ' + json.dumps(self.state, ensure_ascii=False), flush=True)


asyncio.run(Experiment().run())
