// Read-only reference inspection. This is not a backup or deletion tool.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const label = process.argv[2];
if (!label || !/^[a-z0-9_-]+$/.test(label)) throw new Error('Unique receipt label required');
const target = path.join(project, 'docs/research/reference-repo-reviews/evidence/2026-11-12', `agent-provenance-${label}.json`);
const hash = value => createHash('sha256').update(value).digest('hex');
const entries = [
  ['DeepTutor', 'Apache-2.0', [
    ['deeptutor/services/partners/runtime.py', 'server/app/services/agentic/actor_execution.py', 'Adapted pattern: independent recipient using existing provider infrastructure; ordinary Chat unification pending'],
    ['deeptutor/services/partner_groups/memory.py', 'server/app/services/agentic/group_whiteboard.py', 'Adapted pattern: curated public answer pins, owner/CAS/source-hash checks; not the upstream file store or tombstone log'],
    ['deeptutor/services/partner_groups/modes.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-02: explicit budgeted discussion modes'],
    ['deeptutor/tools/partner_memory.py', 'server/app/services/agentic/adapters/actor_memory.py', 'Adapted scope pattern: explicit read/search/propose grants, owner-reviewed SQL entries, no default filesystem writes'],
    ['deeptutor/services/memory/paths.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-03: trace, summary, profile with audit'],
    ['deeptutor/notes/proposals.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-04: block proposals with accept/reject and CAS'],
    ['deeptutor/learning/policy.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-05: learning stages, not engagement as mastery'],
    ['deeptutor/learning/assessment.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-05: question/rubric/attempt provenance'],
    ['deeptutor/services/session/context_builder.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-03: token-planned exact history and summaries'],
    ['deeptutor/app/service.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-01: durable submission and cancel acknowledgement'],
    ['deeptutor/runtime/registry/deferred_tools.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-07: deferred tool schemas, never extra grants'],
    ['deeptutor/agents/research/pipeline.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-06: clarification, outline approval, bounded report'],
  ]],
  ['openagents', 'Apache-2.0', [
    ['workspace/backend/app/services/thread_collaboration.py', 'server/app/services/agentic/groups.py', 'Adapted pattern: conversation-local recipient instructions, not private Agent config'],
    ['workspace/backend/app/services/completion_routing.py', 'server/app/services/agentic/actor_execution.py', 'Adapted pattern: addressed correlation/recipient validation; durable background routing pending'],
    ['workspace/backend/app/services/approvals.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-01: durable policy-checked approvals; exclude unmatched-default-allow'],
    ['workspace/backend/app/services/message_delivery.py', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-01: delivery fingerprint and deduplication'],
    ['workspace/backend/app/custom_skills.py', 'server/app/services/agentic/skill_repository.py', 'Adapted pattern: owner-private Markdown with revisions; ZIP/resource install pending'],
    ['packages/agent-connector/src/adapters/response-outbox.js', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-08: final-delivery outbox, not entire execution resumption'],
  ]],
  ['xiajiao', 'MIT', [
    ['server/services/llm.js', 'server/app/services/agentic/actor_execution.py', 'Adapted pattern: recipient-specific model, tools and history'],
    ['server/services/tools/call-agent.js', 'server/app/services/agentic/actor_execution.py', 'Adapted pattern: actual recipient call; shared budget and no ancestor cycle'],
    ['server/services/memory.js', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-03: hybrid memory recall; exclude blind similarity overwrite'],
    ['server/services/tools/memory-write.js', 'server/app/services/agentic/memory_repository.py', 'Adapted context-owned scope: private/group targets, exact dedup and human review rather than blind memory overwrite'],
    ['server/services/task-scheduler.js', 'docs/IMPLEMENTATION_PLAN.md', 'Proposed UAG-07: scheduled Agent/group execution; exclude RAM timer durability claims'],
  ]],
];
const receipt = { measured_at_utc: new Date().toISOString(), scope: 'Selected source hashes, original root licenses, local-change fingerprints and conceptual source-to-target mapping. Not complete source audit, recoverable archive, upstream test acceptance or permission to delete repos.', canonical_plan: 'docs/IMPLEMENTATION_PLAN.md revision 3.4', repositories: [] };
for (const [name, spdx, mapping] of entries) {
  const cwd = path.join(path.dirname(project), name);
  const git = (...args) => execFileSync('git', args, { cwd });
  const license = await readFile(path.join(cwd, 'LICENSE'));
  const sources = [];
  for (const [source, destination, status] of mapping) sources.push({ source, sha256: hash(await readFile(path.join(cwd, source))), destination, status });
  receipt.repositories.push({ name, head: git('rev-parse', 'HEAD').toString('utf8').trim(), local_changes: git('status', '--short').toString('utf8').trim().split('\n').filter(Boolean),
    unstaged_diff_sha256: hash(git('diff', '--binary')), staged_diff_sha256: hash(git('diff', '--cached', '--binary')),
    license: { spdx, file: 'LICENSE', sha256: hash(license), original_text: license.toString('utf8') }, sources });
}
await mkdir(path.dirname(target), { recursive: true });
await writeFile(target, JSON.stringify(receipt, null, 2) + '\n', { flag: 'wx' });
console.log(JSON.stringify({ output: target, repositories: receipt.repositories.length, source_files: receipt.repositories.reduce((total, repo) => total + repo.sources.length, 0), deleted: false }));
