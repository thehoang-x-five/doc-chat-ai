// Read-only serving contract probe. Only owned temporary auth sessions are written/revoked.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash, randomUUID } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';

const label = process.argv[2];
assert.match(label || '', /^[a-z0-9-]+$/);
const origin = 'http://127.0.0.1:5173';
const result = { scope: 'Serving auth/metrics/correlation/task metadata only; no model, business-data writes, role or grant changes.', checks: [] };
result.execution_schema = 'turn-execution:v1';
result.source_sha256 = {};
for (const file of ['services/conversation/turn_observability.py', 'services/conversation/turn_runtime.py',
  'services/conversation/chat_pipeline.py', 'services/agentic/actor_execution.py',
  'services/agentic/tool_registry.py', 'services/study/notebook_assistant_service.py',
  'middleware/logging.py', 'api/v1/admin.py', 'api/v1/agent_runs.py', 'core/config.py',
  'services/conversation/execution_exporter.py', 'services/conversation/execution_store.py',
  'db/execution_models.py', 'api/v1/execution_diagnostics.py', 'queue/celery_app.py',
  'schemas/run_contract.py', 'schemas/chat.py', 'schemas/agentic.py', 'schemas/notebook_assistant.py',
  'services/agentic/approval_policy.py', 'services/agentic/persistence.py', 'services/agentic/finalizer.py',
  'services/agentic/contracts.py', 'services/conversation/action_policy.py']) {
  // Task persistence is backend-only; include its source in the serving receipt.
  result.source_sha256[file] = createHash('sha256').update(await readFile(`server/app/${file}`)).digest('hex');
}
for (const file of ['services/agentic/team_task_store.py', 'services/agentic/team_scheduler.py', 'services/agentic/dispatch.py', 'db/team_task_models.py',
  'services/agentic/actor_wait.py', 'services/agentic/actor_approval.py', 'services/agentic/adapters/actor_study.py',
  'services/agentic/lifecycle.py', 'queue/tasks/agentic.py', 'main.py']) {
  result.source_sha256[file] = createHash('sha256').update(await readFile(`server/app/${file}`)).digest('hex');
}
result.public_run_contract = 'public-run:v1';
result.approval_contract = 'action-approval:v1';
result.evaluation_sha256 = createHash('sha256').update(await readFile('server/evaluation/surface_regression.py')).digest('hex');
const check = (name, passed) => {
  result.checks.push({ name, passed: Boolean(passed) });
  console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`);
};
const py = code => execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', code],
  { encoding: 'utf8', maxBuffer: 1024 * 1024 });
let sessions;
try {
  sessions = JSON.parse(py(`import asyncio,json,logging
from sqlalchemy import select
from uuid import uuid4
from app.db.models import User,RefreshToken,AgentRun,Conversation,Workspace,WorkspaceUser
from app.db.session import AsyncSessionLocal,async_engine
from app.core.security import create_token_pair
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 async with AsyncSessionLocal() as db:
  before=await protected_snapshot(db); entries=[]
  preferred=await db.scalar(select(Workspace.owner_id).where(Workspace.name=='huhuhu').order_by(Workspace.id).limit(1))
  for role in ['ADMIN','USER']:
   user=await db.scalar(select(User).where(User.is_active.is_(True),User.role_global==role).order_by((User.id==preferred).desc(),User.id).limit(1))
   assert user is not None, 'An existing active principal of each role is required'
   sid=uuid4(); pair,digest,expiry=create_token_pair(str(user.id),user.role_global,str(sid))
   db.add(RefreshToken(id=sid,user_id=user.id,token_hash=digest,expires_at=expiry,ip_address='127.0.0.1'))
   run=await db.scalar(select(AgentRun).join(Conversation,Conversation.id==AgentRun.conversation_id).join(WorkspaceUser,WorkspaceUser.workspace_id==AgentRun.workspace_id).where(AgentRun.user_id==user.id,AgentRun.state_json['execution_context']['group_snapshot'].astext.is_not(None),Conversation.created_by==user.id,Conversation.deleted_at.is_(None),WorkspaceUser.user_id==user.id,AgentRun.workflow_version.in_(['independent-agents:v2','independent-agents:v3'])).order_by(AgentRun.created_at.desc()).limit(1))
   entries.append({'role':role,'session_id':str(sid),'access_token':pair.access_token,'run_id':str(run.id) if run else None,'room_id':str(run.conversation_id) if run else None})
  await db.commit()
 await async_engine.dispose(); return {'before':before,'entries':entries}
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`));
  const get = (token, correlation) => fetch(`${origin}/api/v1/admin/ai-execution/metrics`, {
    headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(correlation ? { 'X-Correlation-ID': correlation } : {}) }, signal: AbortSignal.timeout(15000) });
  const anonymous = await get();
  check('anonymous_metrics_denied_401', anonymous.status === 401);
  const user = sessions.entries.find(entry => entry.role === 'USER');
  const admin = sessions.entries.find(entry => entry.role === 'ADMIN');
  const denied = await get(user.access_token);
  check('non_admin_metrics_denied_403', denied.status === 403 && !denied.headers.has('x-ai-metrics-instance'));
  const correlation = randomUUID();
  const response = await get(admin.access_token, correlation);
  const body = await response.text();
  check('admin_metrics_available_200', response.status === 200);
  check('metrics_not_cached', response.headers.get('cache-control') === 'no-store');
  check('metrics_explicit_process_scope', response.headers.get('x-ai-metrics-scope') === 'process');
  check('metrics_instance_is_opaque_uuid', /^[a-f0-9]{32}$/.test(response.headers.get('x-ai-metrics-instance') || ''));
  check('prometheus_content_type', response.headers.get('content-type')?.startsWith('text/plain; version=0.0.4'));
  check('counter_gauge_histogram_declared', ['# TYPE thedocai_ai_executions_total counter',
    '# TYPE thedocai_ai_executions_active gauge', '# TYPE thedocai_ai_execution_seconds histogram'].every(type => body.includes(type)));
  check('no_principal_or_source_labels', !/user_id=|workspace_id=|conversation_id=|prompt=|content=|model=|trace_id=/.test(body));
  check('valid_correlation_header_preserved', response.headers.get('x-correlation-id') === correlation);
  const untrusted = 'untrusted-client-"probe';
  const invalid = await get(admin.access_token, untrusted);
  const safe = invalid.headers.get('x-correlation-id');
  check('untrusted_correlation_replaced', invalid.status === 200 && safe !== untrusted && /^[a-f0-9-]{36}$/.test(safe || ''));
  check('same_process_identity_across_scrapes', invalid.headers.get('x-ai-metrics-instance') === response.headers.get('x-ai-metrics-instance'));
  const central = (route, token) => fetch(origin + '/api/v1/admin/ai-execution/' + route, {
    headers: token ? { Authorization: 'Bearer ' + token } : {}, signal: AbortSignal.timeout(15000) });
  check('central_summary_anonymous_401', (await central('summary')).status === 401);
  check('central_summary_nonadmin_403', (await central('summary', user.access_token)).status === 403);
  check('central_spans_nonadmin_403', (await central('spans', user.access_token)).status === 403);
  const centralResponse = await central('summary', admin.access_token);
  const overview = await centralResponse.json();
  check('central_persistent_scope_enabled', centralResponse.status === 200 && overview.schema_version === 'execution-store:v1' && overview.scope === 'central' && overview.enabled);
  check('central_summary_no_store', centralResponse.headers.get('cache-control') === 'no-store');
  check('central_does_not_claim_quality_billing_or_lossless_delivery', overview.quality_score === null && overview.billing_cost === null && overview.delivery === 'bounded-best-effort');
  check('api_workers_export_distinct_live_instances', overview.instances?.filter(row => !row.stale).length >= 7);
  check('retention_and_alert_policy_available', overview.retention_days === 30 && overview.thresholds?.window_seconds === 300 && overview.thresholds.minimum_samples >= 2 && overview.retention?.updated_at);
  const spanResponse = await central('spans?limit=1', admin.access_token);
  const spanPage = await spanResponse.json();
  check('central_spans_paginated_no_store', spanResponse.ok && spanResponse.headers.get('cache-control') === 'no-store' && Array.isArray(spanPage.items) && spanPage.items.length <= 1);
  check('diagnostics_never_expose_private_fields', !/private_prompt|tool_input|system_prompt|content|user_id|workspace_id|conversation_id|api_key|password/.test(JSON.stringify({ overview, spanPage })));
  check('central_trace_nonadmin_denied', (await central('traces/' + randomUUID(), user.access_token)).status === 403);
  check('unknown_central_trace_not_found', (await central('traces/' + randomUUID(), admin.access_token)).status === 404);
  check('invalid_central_labels_rejected', (await central('summary?surface=private', admin.access_token)).status === 422);
  result.central_execution_contract = 'execution-store:v1';
  result.central_instances = overview.instances?.length;
  result.central_store_enabled = overview.enabled;
  const sample = sessions.entries.find(entry => entry.run_id);
  check('existing_owned_root_available_for_read_only_probe', Boolean(sample));
  if (sample) {
    const api = (route, principal = sample) => fetch(`${origin}/api/v1${route}`, {
      headers: { Authorization: `Bearer ${principal.access_token}` }, signal: AbortSignal.timeout(15000) });
    const contractResponse = await api(`/agent-runs/${sample.run_id}/contract`);
    const contract = await contractResponse.json();
    check('owned_root_has_public_contract', contractResponse.status === 200 && contract.schema_version === 'public-run:v1' && contract.run_id === sample.run_id);
    check('public_contract_no_store_no_private_state', contractResponse.headers.get('cache-control') === 'no-store' && !['state', 'execution_context', 'goal', 'budget', 'approval_bindings'].some(key => key in contract));
    check('public_contract_does_not_auto_retry_or_claim_durable_actor_resume', contract.automatic_retry === false && contract.continuation !== 'p3_recovery');
    const other = sessions.entries.find(entry => entry !== sample);
    check('another_principal_cannot_inspect_owned_contract', (await api(`/agent-runs/${sample.run_id}/contract`, other)).status === 404);
    const taskPath = `/agent-runs/${sample.run_id}/tasks`;
    const taskResponse = await api(taskPath);
    const taskBody = await taskResponse.json();
    check('team_tasks_owner_read_no_store', taskResponse.ok && taskResponse.headers.get('cache-control') === 'no-store');
    check('team_tasks_finite_contract_not_durable_resume', taskBody.version === 'team-task-store:v1' &&
      taskBody.automatic_replay === false && taskBody.durable_execution === false && Array.isArray(taskBody.items));
    check('team_tasks_no_private_content_or_lease_secrets', !/lease_token|PRIVATE-|execution_context|tool_input|history|expected_output|goal/.test(JSON.stringify(taskBody)));
    check('team_tasks_other_principal_denied', (await api(taskPath, other)).status === 404);
    check('team_tasks_anonymous_denied', (await fetch(origin + '/api/v1' + taskPath, { signal: AbortSignal.timeout(15000) })).status === 401);
    check('team_tasks_invalid_page_rejected', (await api(taskPath + '?limit=65')).status === 422);
    check('team_tasks_unknown_root_hidden', (await api('/agent-runs/' + randomUUID() + '/tasks')).status === 404);
    result.team_task_contract = taskBody.version;
    result.team_task_storage = taskBody.storage;
    const waitPath = `/agent-runs/${sample.run_id}/wait/${randomUUID()}`;
    const waitRequest = (path, token, method = 'GET', body) => fetch(origin + '/api/v1' + path, {
      method, headers: { ...(token ? { Authorization: 'Bearer ' + token } : {}),
        ...(body ? { 'Content-Type': 'application/json' } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(15000) });
    check('actor_wait_anonymous_denied', (await waitRequest(waitPath)).status === 401);
    check('actor_wait_legacy_root_has_no_implicit_checkpoint', (await waitRequest(waitPath, sample.access_token)).status === 404);
    check('actor_wait_other_principal_denied', (await waitRequest(waitPath, other.access_token)).status === 404);
    check('actor_reply_anonymous_denied', (await waitRequest(waitPath + '/reply', null, 'POST', {
      content: 'probe', expected_revision: 1, idempotency_key: randomUUID() })).status === 401);
    check('actor_reply_invalid_contract_rejected', (await waitRequest(waitPath + '/reply', sample.access_token, 'POST', {
      content: 'probe', expected_revision: true, idempotency_key: randomUUID(), checkpoint: {} })).status === 422);
    check('actor_reply_missing_checkpoint_never_enqueues', (await waitRequest(waitPath + '/reply', sample.access_token, 'POST', {
      content: 'probe', expected_revision: 1, idempotency_key: randomUUID() })).status === 409);
    result.actor_wait_contract = 'actor-wait:v1';
    const decision = { decision: 'approve', expected_revision: 1, expected_action_hash: 'a'.repeat(64), idempotency_key: randomUUID() };
    check('actor_decision_anonymous_denied', (await waitRequest(waitPath + '/decision', null, 'POST', decision)).status === 401);
    check('actor_decision_replacement_payload_rejected', (await waitRequest(waitPath + '/decision', sample.access_token, 'POST',
      { ...decision, arguments: {} })).status === 422);
    check('actor_decision_missing_wait_never_enqueues', (await waitRequest(waitPath + '/decision', sample.access_token, 'POST', decision)).status === 409);
    check('actor_decision_other_principal_denied', (await waitRequest(waitPath + '/decision', other.access_token, 'POST', decision)).status === 404);
    result.actor_approval_contract = 'actor-action-approval:v1';
    result.actor_wait_scope = 'Read-only serving authorization/validation. Resume proved by isolated DB/subprocess doubles, not live AI.';
    const historyResponse = await api(`/chat/conversations/${sample.room_id}/messages`);
    const history = await historyResponse.json();
    const answers = history.items?.filter(item => item.role === 'assistant') || [];
    check('history_answers_use_same_contract', historyResponse.ok && answers.length > 0 && answers.every(item => item.run_contract?.schema_version === 'public-run:v1' && item.run_contract.message_id === item.id));
    check('history_and_metadata_contracts_agree_after_commit', answers.length > 0 && answers.every(item => JSON.stringify(item.run_contract) === JSON.stringify(item.message_metadata?.run_contract)));
    check('user_messages_do_not_acquire_runtime_authority', (history.items || []).filter(item => item.role === 'user').every(item => item.run_contract === null));
    const approvals = await api(`/agent-runs/${sample.run_id}/approvals`);
    check('approval_read_remains_authorized_without_executing', approvals.ok && Array.isArray(await approvals.json()));
  }
} catch (error) {
  result.error = error.message;
  process.exitCode = 1;
} finally {
  if (sessions) {
    const ids = sessions.entries.map(entry => entry.session_id);
    const cleanup = JSON.parse(py(`import asyncio,json,logging
from uuid import UUID
from datetime import datetime,timezone
from sqlalchemy import select,update
from app.db.models import RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 ids=[UUID(value) for value in ${JSON.stringify(ids)}]
 async with AsyncSessionLocal() as db:
  await db.execute(update(RefreshToken).where(RefreshToken.id.in_(ids)).values(revoked_at=datetime.now(timezone.utc))); await db.commit()
  rows=list(await db.scalars(select(RefreshToken).where(RefreshToken.id.in_(ids))))
  result={'after':await protected_snapshot(db),'revoked':len(rows)==len(ids) and all(row.revoked_at is not None for row in rows)}
 await async_engine.dispose(); return result
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`));
    check('temporary_sessions_revoked', cleanup.revoked);
    check('protected_data_unchanged', JSON.stringify(sessions.before) === JSON.stringify(cleanup.after));
    result.protected_unchanged = JSON.stringify(sessions.before) === JSON.stringify(cleanup.after);
  }
  result.passed = !result.error && result.checks.every(item => item.passed);
  if (!result.passed) process.exitCode = 1;
  await writeFile(`server/evaluation/results/ai-execution-serving-${label}.json`, JSON.stringify(result, null, 2), { flag: 'wx' });
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error: result.error }));
}
