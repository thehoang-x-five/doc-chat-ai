'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const base = process.env.REFERENCE_REVIEW_WORK_DIR || path.join(os.tmpdir(), 'reference-repos-review-20261102');
const root = path.join(base, 'xiajiao');
if (fs.existsSync(path.join(root, '.git'))) throw new Error('Use the disposable source copy, not the original repository');
const store = require(path.join(root, 'server/services/storage'));
const registry = require(path.join(root, 'server/services/tool-registry'));
const engine = require(path.join(root, 'server/services/tool-engine'));
const workflow = require(path.join(root, 'server/services/workflow'));
const rag = require(path.join(root, 'server/services/rag'));

(async () => {
  const observations = [];
  const agent = store.localAgents[0];
  agent.tools = { allow: [], deny: ['review_denied'] };
  let invoked = 0;
  registry.registerTool('review_denied', {
    schema: { parameters: { type: 'object', properties: { count: { type: 'integer' } }, required: ['count'] } },
    meta: { risk: 'high', requireApproval: true },
    handler: async args => { invoked++; return { received: args.count }; },
  });
  assert.equal(registry.getToolsForAgent(agent.id).length, 0);
  const result = await engine.executeToolCalls(
    [{ id: 'synthetic-1', name: 'review_denied', args: { count: 'not-an-integer' } }],
    { channel: 'synthetic-review', agentId: agent.id, runId: 'synthetic-run' },
  );
  assert.equal(invoked, 1);
  assert.equal(result[0].result.received, 'not-an-integer');
  observations.push(
    { name: 'executor_does_not_recheck_agent_tool_deny', observed: true },
    { name: 'approval_metadata_not_enforced_by_executor', observed: true },
    { name: 'executor_does_not_validate_parameter_schema', observed: true },
  );
  const state = { input: '', outputs: {}, stepIndex: 0, steps: [], channel: 'synthetic-review' };
  const step = { conditionMode: 'llm', conditionExpr: 'Is the result verified?', agent: agent.id };
  workflow.setSendFn(async () => ({ ok: false, error: 'synthetic unavailable provider' }));
  assert.equal(await workflow.evaluateCondition(step, state), true);
  observations.push({ name: 'condition_provider_failure_defaults_true', observed: true });
  workflow.setSendFn(async () => ({ ok: true, text: 'No, this is not true.' }));
  assert.equal(await workflow.evaluateCondition(step, state), true);
  observations.push({ name: 'condition_substring_matches_negated_true', observed: true });
  assert.equal(rag.shouldIndex('lecture.png').reason, 'unsupported_image');
  assert.equal(rag.shouldIndex('lecture.xlsx').reason, 'unsupported_office');
  observations.push({ name: 'native_image_and_office_ingest_rejected', observed: true });
  const receipt = { scope: 'Provider-free helpers, copied source, synthetic handler; not a live exploit or AI E2E', observations };
  fs.writeFileSync(path.join(base, 'xiajiao-boundaries.json'), JSON.stringify(receipt, null, 2));
  console.log(JSON.stringify(receipt, null, 2));
  process.exit(0);
})().catch(error => { console.error(error); process.exit(1); });
