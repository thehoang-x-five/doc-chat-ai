// Keep this UI campaign separate from the already-frozen model/file evidence.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cp, lstat, mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const evidenceRoot = path.join(root, 'docs/research/reference-repo-reviews/evidence/2026-11-22');
const destination = path.join(evidenceRoot, 'file-library-ui');
try { await lstat(destination); throw new Error('Evidence already exists; never overwrite'); }
catch (error) { if (error.code !== 'ENOENT') throw error; }
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const json = async name => JSON.parse((await readFile(path.join(root, name), 'utf8')).replace(/^\uFEFF/, ''));
const legacy = [];
for (const name of ['agent-panel-recall', 'document-files', 'chat-file-live']) {
  const folder = path.join(evidenceRoot, name);
  const bytes = await readFile(path.join(folder, 'manifest.json'));
  const manifest = JSON.parse(bytes.toString('utf8').replace(/^\uFEFF/, ''));
  const files = Array.isArray(manifest) ? manifest : manifest.files;
  for (const file of files) assert.equal(digest(await readFile(path.join(folder, file.path))), file.sha256);
  legacy.push({ name, files: files.length, manifest_sha256: digest(bytes), verified: true });
}
const browser = 'workspace-2026-11-22T17-12-06.530Z';
const notebook = 'notebook-assistant-2026-11-22T16-53-52.667Z';
const serving = 'file-library-serving-1795367594563';
const smoke = 'deployment-2026-11-22T17-13-27.555Z.json';
for (const [name, count] of [[`${browser}/result.json`, 36], [`${notebook}/result.json`, 52],
  [`${serving}/result.json`, 22], [smoke, 15]]) {
  const result = await json(`fe/test-results/${name}`);
  assert.equal(result.checks.length, count);
  assert.ok(result.checks.every(check => check.passed));
}
const ui = await json(`fe/test-results/${browser}/result.json`);
assert.deepEqual(ui.source_before, ui.source_after);
for (const [name, hash] of Object.entries(ui.source_after)) {
  assert.equal(digest(await readFile(path.join(root, 'fe', name))), hash, `UI source mismatch: ${name}`);
}
const live = await json(`fe/test-results/${serving}/result.json`);
assert.ok(live.passed && live.evaluation_session_revoked && live.writes.length === 0);
assert.deepEqual(live.protected_before, live.protected_after);
const idle = await json('server/evaluation/results/context-idle-20261122-file-library-final.json');
assert.ok(idle.idle);
const packaged = await json('server/evaluation/results/local-fe-package-20261122-file-library-v3.json');
assert.ok(packaged.passed);
const inspect = JSON.parse(execFileSync('docker', ['inspect', 'thedocai-frontend'], { encoding: 'utf8' }))[0];
assert.equal(inspect.Image, packaged.image_id);
assert.equal(inspect.Config.Labels['org.thedocai.fe.source-sha256'], packaged.source_sha256);
assert.equal(inspect.Config.Labels['org.thedocai.fe.bundle-sha256'], packaged.bundle_sha256);
assert.equal((await json(`fe/test-results/${smoke}`)).image_id, packaged.image_id);

const source = [
  'server/app/api/v1/study.py', 'server/app/api/v1/chat.py',
  'server/app/services/study/document_file_repository.py', 'server/app/services/study/document_files.py',
  'server/app/services/agentic/adapters/actor_workspace.py',
  'server/tests/agentic/test_document_files.py', 'server/tests/agentic/test_document_answer_repair.py',
  'server/tests/agentic/test_agent_definitions.py', 'server/tests/agentic/test_evidence_policy.py',
  'server/tests/agentic/test_actor_workspace.py',
  'fe/src/lib/generatedFiles.ts', 'fe/src/lib/generatedFiles.test.ts',
  'fe/src/components/chat/GeneratedFilesPanel.tsx', 'fe/src/components/chat/DocumentExportMenu.tsx',
  'fe/src/components/chat/CompletedAnswerActions.tsx', 'fe/src/components/chat/FloatingChatBubble.tsx',
  'fe/src/components/notebook/NoteCompanion.tsx', 'fe/src/components/agents/AgentFileDownload.tsx',
  'fe/src/components/agents/AgentGroupPanel.tsx', 'fe/src/components/agents/AgentManager.tsx',
  'fe/src/components/agents/AgentMultiSelect.tsx', 'fe/src/routes/Chat.tsx',
  'fe/src/routes/Agents.tsx', 'fe/src/routes/agents.css',
  'fe/scripts/workspace-browser.mjs', 'fe/scripts/notebook-assistant-browser.mjs',
  'fe/scripts/file-library-serving-browser.mjs', 'fe/scripts/deployment-smoke.mjs',
  'scripts/freeze_file_library_ui_evidence.mjs', 'scripts/package_local_fe_bundle.mjs',
  'scripts/context_idle_guard.mjs', 'scripts/generate_codebase_inventory.py',
  'AGENTS.md', 'fe/AGENTS.md', 'docs/READ_FIRST_CURRENT_WORK.md',
  'docs/IMPLEMENTATION_PLAN.md', 'docs/API_REFERENCE.md', 'docs/chat_modes_matrix.md',
  'docs/CODEBASE_INVENTORY.md', 'docs/agent-build-2026-11-13/README.md',
  'docs/agent-build-2026-11-13/FILE_LIBRARY_UI_2026_11_22.md',
  'docs/reports/weekly/WEEK_10_RESEARCH_PROGRESS_REPORT.md',
  'docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md',
  'docs/uml/06_chat_full_flow.puml', 'docs/uml/chat_full_flow.svg', 'docs/uml/chat_full_flow.png',
];
const receipts = [
  ...[1, 2].map(version => `server/evaluation/results/file-library-regression-20261122-v${version}.xml`),
  ...[1, 2, 3].map(version => `server/evaluation/results/local-fe-package-20261122-file-library-v${version}.json`),
  ...['predeploy', 'v2-predeploy', 'final'].map(label => `server/evaluation/results/context-idle-20261122-file-library-${label}.json`),
  `fe/test-results/${browser}`, `fe/test-results/${notebook}`, `fe/test-results/${serving}`,
  `fe/test-results/${smoke}`, 'fe/test-results/file-library-unit-20261122-v2.log',
  'fe/test-results/file-library-lint-20261122-v3.log', 'fe/test-results/file-library-typecheck-20261122-v3.log',
  ...['2026-11-22T08-10-11.106Z', '2026-11-22T08-11-05.755Z', '2026-11-22T08-12-26.661Z',
    '2026-11-22T16-48-56.362Z', '2026-11-22T16-49-40.604Z', '2026-11-22T16-51-34.836Z',
    '2026-11-22T16-53-02.004Z', '2026-11-22T16-56-25.468Z', '2026-11-22T16-59-36.503Z']
    .map(id => `fe/test-results/workspace-${id}`),
  ...['1795366661234', '1795366721302', '1795366794370', '1795366965926']
    .map(id => `fe/test-results/file-library-serving-${id}`),
];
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
      const bytes = await readFile(filename);
      files.push({ path: path.relative(destination, filename).replaceAll('\\', '/'), bytes: bytes.length, sha256: digest(bytes) });
    }
  }
}
await walk(destination);
const manifest = { version: 'file-library-ui-evidence:v1', created_at: new Date().toISOString(),
  scope: 'Technical UI/file access checks, not live-model Word or scientific parity. Raw failures retained.',
  group_input_cap: 32000, legacy, source_sha256: packaged.source_sha256, image_id: packaged.image_id,
  serving, protected_data_unchanged: true, files: files.sort((a, b) => a.path.localeCompare(b.path)) };
await writeFile(path.join(destination, 'manifest.json'), JSON.stringify(manifest, null, 2), { flag: 'wx' });
for (const file of files) assert.equal(digest(await readFile(path.join(destination, file.path))), file.sha256);
console.log(JSON.stringify({ destination, files: files.length, verified: true, legacy }));
