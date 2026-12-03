"""External boundary adapters around the existing product workflow, not a new agent loop."""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

import public_qa_final as qa


class DenyDatabase:
    """Public QA cannot read or write live workspace/document/learner rows."""
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def rollback(self):
        pass

    def expire_all(self):
        pass

    def __getattr__(self, name):
        raise qa.HarnessError('LIVE_DATABASE_FORBIDDEN:' + name)


class MemoryRepository:
    """Only persistence is replaced; actual planning/drafting/Critic branches run unchanged."""
    def __init__(self, session):
        self.sequence = 0
        self.run_id = None

    def event(self, event_type, **payload):
        from app.services.agentic.contracts import AgentEventEnvelope
        self.sequence += 1
        return AgentEventEnvelope(run_id=self.run_id, sequence=self.sequence,
                                  event_type=event_type, payload=payload)

    async def create_run(self, *, context, **kwargs):
        self.run_id = context.run_id
        return self.event('run_started')

    async def start_step(self, run_id, plan_item):
        step = SimpleNamespace(id=uuid4(), step_key=plan_item.step_key)
        return step, self.event('step_started', step_key=plan_item.step_key)

    async def acquire_step_lease(self, *args, **kwargs):
        return uuid4()

    async def heartbeat_step_lease(self, *args, **kwargs):
        return None

    async def complete_step(self, *args, **kwargs):
        return None

    async def merge_checkpoint(self, *args, **kwargs):
        return None

    async def record_tool_call(self, *args, **kwargs):
        return None

    async def persist_evidence(self, run_id, step_id, evidence):
        return self.event('evidence_found', count=len(evidence))

    async def record_verification(self, run_id, step_id, verification):
        return self.event('verification', action=verification.action.value)

    async def record_replan(self, *args, **kwargs):
        return self.event('replanned')

    async def complete_run(self, run_id, **kwargs):
        return self.event('completed', status=kwargs.get('status'))

    async def fail_run(self, run_id, error_code):
        self.run_id = run_id
        return self.event('failed', error_code=error_code)

    async def cancel_run(self, run_id, error_code):
        return await self.fail_run(run_id, error_code)


def evidence_objects(evidence, context):
    from app.services.agentic.contracts import Evidence, EvidenceLocator
    items = []
    for source in evidence:
        identity = source['modality'] + ':' + source['source_id']
        items.append(Evidence(id=uuid5(NAMESPACE_URL, 'mmqa:evidence:' + identity),
                     document_id=uuid5(NAMESPACE_URL, 'mmqa:document:' + identity),
                     source_type='document' if source['modality'] == 'text' else source['modality'],
                     modality=source['modality'], title=source['title'],
                     excerpt=source['text'] or ('Native image: ' + source['title']),
                     locator=EvidenceLocator(source_url=source['url'] or None),
                     # The old artifact has ranks, not calibrated scores. Do not fabricate confidence.
                     retrieval_score=0.0, content_hash=source['native_record_sha256'],
                     access_scope='workspace:' + str(context.workspace_id),
                     tool_name='search_multimodal_evidence', tool_version='v2',
                     provenance=[dict(dataset='MultiModalQA', native_source_id=source['source_id'],
                                      original_rank=source['source_index'],
                                      native_record_sha256=source['native_record_sha256'])]))
    return items


async def run_workflow(case, evidence, configuration, guard, plan):
    from app.services.agentic import workflow_engine as engine
    from app.services.agents import critic_agent
    from app.services.agentic.adapters.retrieval_tools import register_retrieval_tools
    from app.services.agentic.contracts import ExecutionContext, RunBudget, ToolResult, WorkflowVariant
    from app.services.agentic.tool_registry import ToolRegistry
    from app.services.infrastructure.ai_providers import manager as manager_module

    if configuration not in {'P0', 'P1', 'P3'}:
        raise qa.HarnessError('Product configuration is not supported')
    limits = plan['limits']
    context = ExecutionContext(user_id=uuid5(NAMESPACE_URL, 'public-mmqa-user'),
                               workspace_id=uuid5(NAMESPACE_URL, 'public-mmqa-workspace'),
                               chat_mode='hybrid', evidence_scope='selected_documents',
                               workflow_variant=WorkflowVariant(configuration.lower()),
                               model_requested=plan['model'])
    items = evidence_objects(evidence, context)
    context.document_ids = [x.document_id for x in items]
    tool_calls = []

    def register_frozen(registry, session):
        original_registry = ToolRegistry()
        register_retrieval_tools(original_registry, DenyDatabase())
        for name, definition in original_registry._tools.items():
            async def handler(ctx, tool_input, _name=name):
                if len(tool_calls) >= limits['max_tool_calls']:
                    raise qa.HarnessError('BUDGET_TOOL_CALLS')
                if not set(ctx.document_ids or []) <= set(context.document_ids):
                    raise qa.HarnessError('FROZEN_SCOPE_CHANGED')
                tool_calls.append(dict(tool=_name, query_sha256=qa.digest(tool_input.get('query')),
                                       returned_keys=case['retrieved_keys']))
                return ToolResult(success=True, evidence=[x.model_copy(deep=True) for x in items],
                                  data=dict(query=tool_input.get('query'), channels=tool_input.get('channels', []),
                                            retrieval_state='ok', diagnostics=dict(frozen_ranking=True,
                                            fresh_retrieval=False, scores_unavailable=True)))
            registry.register(replace(definition, handler=handler))

    async def pixels(self, actual_evidence):
        lookup = {s['source_id']: s for s in evidence}
        selected = []
        for index, item in enumerate(actual_evidence, 1):
            native_id = next((p.get('native_source_id') for p in item.provenance if p.get('native_source_id')), None)
            if native_id not in lookup:
                raise qa.HarnessError('VISUAL_EVIDENCE_OUT_OF_SCOPE')
            selected.append(dict(lookup[native_id], source_index=index))
        return qa.visual_parts(selected)

    budget = RunBudget(max_steps=limits['max_steps'], max_replans=limits['max_replans'],
                       max_tool_calls=limits['max_tool_calls'], max_input_tokens=limits['max_input_tokens'],
                       max_output_tokens=limits['max_output_tokens'],
                       timeout_seconds=limits['case_timeout_seconds'])
    execution = engine.AgenticWorkflowExecution(DenyDatabase(), context=context,
                 question=qa.question_for(case), budget=budget, top_k=5,
                 trace_id='public-mmqa:' + case['case_id'], session_factory=DenyDatabase)
    events = []
    with ExitStack() as stack:
        stack.enter_context(patch.object(engine, 'AgentRunRepository', MemoryRepository))
        stack.enter_context(patch.object(engine, 'register_retrieval_tools', register_frozen))
        stack.enter_context(patch.object(engine.AgenticWorkflowExecution, '_retrieved_visual_parts', pixels))
        stack.enter_context(patch.object(engine, 'get_ai_provider_manager', lambda: guard))
        stack.enter_context(patch.object(critic_agent, 'get_ai_provider_manager', lambda: guard))
        stack.enter_context(patch.object(manager_module, 'get_ai_provider_manager', lambda: guard))
        async for event in execution.stream():
            # Private prompts/claims are not serialized by this harness.
            events.append(dict(type=event.event_type, sequence=event.sequence))
    result = execution.result
    if result is None:
        raise qa.HarnessError('Actual workflow produced no result')
    metadata = dict(implementation='actual AgenticWorkflowExecution', variant=configuration,
                    status=result.status, error_code=result.error_code, events=events,
                    tools=tool_calls, models_used=result.models_used,
                    workflow_versions=dict(p0_p1=engine.P0_P1_WORKFLOW_VERSION,
                                           p3=engine.P3_WORKFLOW_VERSION),
                    persistence='isolated memory adapter; not transactional lifecycle coverage',
                    retrieval='fixed original top5; all follow-up queries replay same IDs',
                    retrieval_scores='unavailable in artifact; zero, not invented calibration',
                    question_format_adaptation='common explicit answer-list output contract',
                    not_agent_team_architecture=True)
    if result.status in {'failed', 'cancelled'}:
        raise qa.HarnessError('PRODUCT_WORKFLOW_FAILED:' + str(result.error_code))
    return result.answer, metadata


async def cloudcode_transport(setup):
    """Only called behind explicit plan-bound main approval; uses existing owner grants."""
    from sqlalchemy import select
    from app.db.models import User, WorkspaceUser
    from app.db.session import AsyncSessionLocal, async_engine
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        current_cloudcode_account_ids, get_cloudcode_manager, init_cloudcode_manager)
    from app.services.infrastructure.ai_providers.user_scope import visible_cloudcode_accounts

    if setup.get('model') != qa.MODEL:
        raise qa.HarnessError('Setup must explicitly pin the same Sonnet model')
    await init_cloudcode_manager()
    manager = get_cloudcode_manager()
    async with AsyncSessionLocal() as session:
        owner = await session.get(User, UUID(setup['owner_id']))
        if owner is None or not owner.is_active:
            raise qa.HarnessError('Active authorized owner is required')
        membership = await session.scalar(select(WorkspaceUser).where(
            WorkspaceUser.workspace_id == UUID(setup['workspace_id']), WorkspaceUser.user_id == owner.id))
        if membership is None:
            raise qa.HarnessError('Workspace membership is required')
        accounts, _, _ = await visible_cloudcode_accounts(manager.list_accounts(), owner, session)
        if not accounts:
            raise qa.HarnessError('No authorized account')
        allowed_ids = frozenset(a.id for a in accounts)

    class Transport:
        async def __call__(self, messages, model, max_tokens):
            token = current_cloudcode_account_ids.set(allowed_ids)
            try:
                with qa.one_http_generation() as attempts:
                    result = await manager.generate(messages=messages, model=model, max_tokens=max_tokens,
                                                    temperature=0.0, max_retries=1, auto_fallback=False)
                if not result.success:
                    raise qa.HarnessError(result.error or 'CloudCode generation failed')
                if attempts[0] != 1:
                    raise qa.HarnessError('GENERATION_HTTP_ACCOUNTING_INVALID')
                usage = dict(input_tokens=result.prompt_tokens, output_tokens=result.completion_tokens)
                return dict(content=result.content or '', model=result.model, usage=usage,
                            http_generation_attempts=attempts[0],
                            usage_source='provider' if all(v is not None for v in usage.values()) else 'unavailable')
            finally:
                current_cloudcode_account_ids.reset(token)

        async def close(self):
            await manager.close()
            await async_engine.dispose()
    return Transport()
