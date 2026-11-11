import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const siblings = path.dirname(project);
const baselines = {
  DeepTutor: 'f7aed0744c36c5afef16a4261c31ebee1208cac2',
  openagents: 'f947ebba5202b3cb58c69c56d2d3a42075c7697b',
  xiajiao: 'b0b391ddda5e81d3229840cd0f122a7ac5ce159e',
  OpenKB: 'ff54396e575ee6feb0113b631a34caa082b441cc',
  'Multimodal-Video-RAG': '80458103f508edf135d9c4c01783e80cb58d52d5',
};
const git = (cwd, ...args) => execFileSync('git', args, { cwd, encoding: 'utf8' }).trim();
const receipt = { client_date: '2026-11-10', timezone: 'Asia/Bangkok', measured_at_utc: new Date().toISOString(),
  scope: 'Local committed Git diff and selected source hashes only. Not an upstream or integrated runtime certification.', repositories: {}, source_hashes: {} };
for (const [name, baseline] of Object.entries(baselines)) {
  const repo = path.join(siblings, name);
  const head = git(repo, 'rev-parse', 'HEAD');
  receipt.repositories[name] = { baseline, head, commits: Number(git(repo, 'rev-list', '--count', `${baseline}..${head}`)),
    stat: git(repo, 'diff', '--shortstat', baseline, head),
    latest_reflog: git(repo, 'reflog', '-1', '--date=iso-strict', '--format=%h %gd %gs'),
    local_changes: git(repo, 'status', '--short').split('\n').filter(Boolean) };
}
for (const file of [
  'DeepTutor/deeptutor/capabilities/handoff/capability.py',
  'DeepTutor/deeptutor/services/partner_groups/models.py',
  'DeepTutor/deeptutor/services/partners/manager.py',
  'DeepTutor/deeptutor/learning/semantic_assessment.py',
  'DeepTutor/deeptutor/agents/loop/reasoning_recovery.py',
  'DeepTutor/web/features/chat/transport/TurnRuntimeClient.ts',
  'openagents/workspace/backend/app/services/completion_routing.py',
  'openagents/workspace/backend/app/services/permission_cache.py',
  'openagents/workspace/backend/app/services/workflow.py',
  'xiajiao/server/services/chat.js', 'xiajiao/server/services/tools/call-agent.js',
]) receipt.source_hashes[file] = createHash('sha256').update(await readFile(path.join(siblings, file))).digest('hex');
const target = path.join(project, 'docs/research/reference-repo-reviews/evidence/2026-11-10-reference-refresh.json');
await mkdir(path.dirname(target), { recursive: true });
await writeFile(target, JSON.stringify(receipt, null, 2) + '\n', { flag: 'wx' });
console.log(target);
