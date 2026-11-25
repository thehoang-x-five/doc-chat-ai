// A separate immutable pack: retain model, checker, fixture and quota failures.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { cp, lstat, mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const evidenceRoot = path.join(root, 'docs/research/reference-repo-reviews/evidence/2026-11-22');
const destination = path.join(evidenceRoot, 'chat-file-live');
try { await lstat(destination); throw new Error('Evidence pack exists; never overwrite'); }
catch (error) { if (error.code !== 'ENOENT') throw error; }
const digest = data => createHash('sha256').update(data).digest('hex');
const legacy = [];
for (const name of ['agent-panel-recall', 'document-files']) {
  const folder = path.join(evidenceRoot, name);
  const bytes = await readFile(path.join(folder, 'manifest.json'));
  const manifest = JSON.parse(bytes.toString('utf8').replace(/^\uFEFF/, ''));
  const files = Array.isArray(manifest) ? manifest : manifest.files;
  for (const file of files) assert.equal(digest(await readFile(path.join(folder, file.path))), file.sha256);
  legacy.push({ name, files: files.length, manifest_sha256: digest(bytes), verified: true });
}
const source = [
  'server/app/services/conversation/chat_pipeline.py', 'server/app/services/conversation/evidence_policy.py',
  'server/app/services/conversation/document_answer_repair.py', 'server/app/services/conversation/evidence_review.py',
  'server/app/services/study/document_file_repository.py', 'server/app/services/study/document_files.py',
  'server/app/services/study/notebook_assistant_service.py', 'server/app/services/agentic/definitions.py',
  'server/app/schemas/agents.py', 'server/tests/agentic/test_evidence_policy.py',
  'server/tests/agentic/test_document_answer_repair.py', 'server/tests/agentic/test_document_files.py',
  'server/tests/agentic/test_agent_definitions.py', 'server/tests/notebook_assistant/test_sources.py',
  'server/evaluation/chat_file_serving_acceptance.py', 'fe/scripts/chat-file-live-browser.mjs',
  'scripts/freeze_chat_file_live_evidence.mjs', 'scripts/generate_codebase_inventory.py',
  'docs/agent-build-2026-11-13/CHAT_FILE_LIVE_2026_11_22.md', 'docs/agent-build-2026-11-13/README.md',
  'AGENTS.md', 'docs/IMPLEMENTATION_PLAN.md', 'docs/READ_FIRST_CURRENT_WORK.md',
  'docs/API_REFERENCE.md', 'docs/chat_modes_matrix.md',
  'docs/reports/weekly/WEEK_10_RESEARCH_PROGRESS_REPORT.md',
  'docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md',
  'docs/uml/06_chat_full_flow.puml', 'docs/uml/07_agent_full_flow.puml',
];
const receipts = [
  ...[1, 2, 3, 4].map(version => `server/evaluation/results/chat-file-live-regression-20261122-v${version}.xml`),
  ...[1, 2, 3].map(version => `server/evaluation/results/chat-file-live-notebook-20261122-v${version}.xml`),
  'server/evaluation/results/chat-file-live-serving-20261122-v1.json',
  'server/evaluation/results/local-fe-package-20261122-document-files-v2.json',
  'server/evaluation/results/context-idle-20261122-chat-file-final.json',
  'fe/test-results/deployment-2026-11-22T07-45-44.534Z.json',
  ...['1795331139966', '1795331245555', '1795331768760', '1795333041504'].map(id => `fe/test-results/chat-file-live-${id}`),
];
const serving = JSON.parse(await readFile(path.join(root, 'server/evaluation/results/chat-file-live-serving-20261122-v1.json'), 'utf8'));
assert.ok(serving.passed && serving.evaluation_session_revoked);
for (const [name, hash] of Object.entries(serving.source_sha256)) {
  assert.equal(digest(await readFile(path.join(root, 'server', name))), hash, `Serving/source mismatch: ${name}`);
}
for (const [category, names] of [['source', source], ['receipts', receipts]]) {
  for (const name of names) {
    const target = path.join(destination, category, name);
    await mkdir(path.dirname(target), { recursive: true });
    await cp(path.join(root, name), target, { recursive: true, errorOnExist: true, force: false });
  }
}
const files = [];
async function walk(directory) {
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    assert.ok(!entry.isSymbolicLink());
    const filename = path.join(directory, entry.name);
    if (entry.isDirectory()) await walk(filename);
    else {
      const data = await readFile(filename);
      files.push({ path: path.relative(destination, filename).replaceAll('\\', '/'), bytes: data.length, sha256: digest(data) });
    }
  }
}
await walk(destination);
const manifest = { version: 'chat-file-live-evidence:v1', created_at: new Date().toISOString(),
  scope: 'Technical repairs pass; full live-model Word acceptance remains unpassed due to quota. Raw failures retained.',
  group_input_cap: 32000, legacy, serving_source_verified: true,
  files: files.sort((a, b) => a.path.localeCompare(b.path)) };
await writeFile(path.join(destination, 'manifest.json'), JSON.stringify(manifest, null, 2));
for (const file of files) assert.equal(digest(await readFile(path.join(destination, file.path))), file.sha256);
console.log(JSON.stringify({ destination, files: files.length, verified: true, legacy }));
