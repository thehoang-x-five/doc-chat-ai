import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cp, lstat, mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const [serving, smoke] = process.argv.slice(2);
assert.match(serving || '', /^file-library-serving-\d+$/);
assert.match(smoke || '', /^deployment-[\dTZ.-]+\.json$/);
const destination = path.join(root, 'docs/research/reference-repo-reviews/evidence/2026-11-23/directory-files-ui');
try { await lstat(destination); throw new Error('Evidence exists; never overwrite'); }
catch (error) { if (error.code !== 'ENOENT') throw error; }
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const json = async name => JSON.parse((await readFile(path.join(root, name), 'utf8')).replace(/^\uFEFF/, ''));
const legacy = [];
for (const name of ['agent-panel-recall', 'document-files', 'chat-file-live', 'file-library-ui']) {
  const folder = path.join(root, 'docs/research/reference-repo-reviews/evidence/2026-11-22', name);
  const bytes = await readFile(path.join(folder, 'manifest.json'));
  const manifest = JSON.parse(bytes.toString('utf8').replace(/^\uFEFF/, ''));
  const entries = Array.isArray(manifest) ? manifest : manifest.files;
  for (const item of entries) assert.equal(digest(await readFile(path.join(folder, item.path))), item.sha256);
  legacy.push({ name, files: entries.length, manifest_sha256: digest(bytes), verified: true });
}
const suites = [
  ['workspace-2026-11-22T19-52-26.770Z', 48], ['workspace-2026-11-22T19-57-38.385Z', 54],
  ['workspace-2026-11-22T19-24-32.725Z', 35], ['workspace-2026-11-22T19-28-27.945Z', 29],
  ['notebook-assistant-2026-11-22T18-51-46.175Z', 52], [serving, 49],
];
for (const [name, count] of suites) {
  const result = await json(`fe/test-results/${name}/result.json`);
  assert.equal(result.checks.length, count); assert.ok(result.checks.every(check => check.passed));
}
const live = await json(`fe/test-results/${serving}/result.json`);
assert.ok(live.passed && live.evaluation_session_revoked && live.writes.length === 0);
assert.deepEqual(live.protected_before, live.protected_after);
const deployment = await json(`fe/test-results/${smoke}`);
assert.ok(deployment.checks.length === 15 && deployment.checks.every(check => check.passed));
const packaged = await json('server/evaluation/results/local-fe-package-20261123-group-file-origin-v11.json');
const inspect = JSON.parse(execFileSync('docker', ['inspect', 'thedocai-frontend'], { encoding: 'utf8' }))[0];
assert.ok(packaged.passed); assert.equal(inspect.Image, packaged.image_id); assert.equal(deployment.image_id, packaged.image_id);
assert.equal(inspect.Config.Labels['org.thedocai.fe.source-sha256'], packaged.source_sha256);
const sources = [
  'server/app/api/v1/study.py', 'server/app/api/v1/chat.py', 'server/app/services/study/document_file_repository.py',
  'server/tests/agentic/test_document_files.py', 'fe/src/components/agents/AgentActionsMenu.tsx',
  'fe/src/components/agents/AgentManager.tsx', 'fe/src/components/agents/AgentGroupPanel.tsx',
  'fe/src/components/agents/AgentMemoryPanel.tsx', 'fe/src/components/agents/AgentFileDownload.tsx',
  'fe/src/components/chat/GeneratedFilesPanel.tsx', 'fe/src/routes/Chat.tsx', 'fe/src/routes/AgentDetail.tsx',
  'fe/src/routes/Agents.tsx', 'fe/src/routes/agents.css', 'fe/src/lib/api.ts', 'fe/src/lib/generatedFiles.ts',
  'fe/scripts/workspace-browser.mjs', 'fe/scripts/file-library-serving-browser.mjs', 'fe/scripts/notebook-assistant-browser.mjs',
  'scripts/freeze_directory_files_ui_evidence.mjs', 'AGENTS.md', 'fe/AGENTS.md',
  'docs/IMPLEMENTATION_PLAN.md', 'docs/READ_FIRST_CURRENT_WORK.md', 'docs/API_REFERENCE.md', 'docs/CODEBASE_INVENTORY.md',
  'docs/agent-build-2026-11-13/AGENT_DIRECTORY_FILES_UI_2026_11_23.md',
  'docs/reports/weekly/WEEK_10_RESEARCH_PROGRESS_REPORT.md',
  'docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md',
];
const receipts = [
  ...suites.map(([name]) => `fe/test-results/${name}`), `fe/test-results/${smoke}`,
  'fe/test-results/group-file-origin-unit-20261123-final.log',
  'fe/test-results/group-file-origin-unit-20261123-v5.log',
  'fe/test-results/group-file-origin-unit-20261123-v6.log',
  'fe/test-results/group-file-origin-unit-20261123-v7.log',
  'fe/test-results/group-file-origin-unit-20261123-v8.log',
  ...[1, 2].map(version => `server/evaluation/results/group-file-origin-20261123-v${version}.xml`),
  ...Array.from({ length: 11 }, (_, index) => `server/evaluation/results/local-fe-package-20261123-group-file-origin-v${index + 1}.json`),
  'server/evaluation/results/context-idle-20261123-group-file-origin-predeploy.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-final.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-predeploy-v5.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-predeploy-v6.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-predeploy-v7.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-final-v7.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-predeploy-v8.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-final-v8.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-predeploy-v9.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-predeploy-v10.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-predeploy-v11.json',
  'server/evaluation/results/context-idle-20261123-group-file-origin-final-v11.json',
  ...['workspace-2026-11-22T18-42-18.165Z', 'workspace-2026-11-22T18-51-36.282Z',
    'notebook-assistant-2026-11-22T18-47-48.830Z', 'file-library-serving-1795373395755',
    'workspace-2026-11-22T19-14-23.946Z', 'workspace-2026-11-22T19-21-15.960Z',
    'workspace-2026-11-22T19-21-26.774Z', 'workspace-2026-11-22T19-24-04.828Z',
    'workspace-2026-11-22T19-26-42.957Z', 'file-library-serving-1795374225784',
    'file-library-serving-1795375865295', 'file-library-serving-1795375967099',
    'file-library-serving-1795376124261', 'file-library-serving-1795376542162',
    'workspace-2026-11-22T19-46-16.507Z', 'file-library-serving-1795377066908',
    'file-library-serving-1795376746267']
    .map(name => `fe/test-results/${name}`),
];
for (const [category, names] of [['source', sources], ['receipts', receipts]]) {
  for (const name of names) {
    const target = path.join(destination, category, name); await mkdir(path.dirname(target), { recursive: true });
    await cp(path.join(root, name), target, { recursive: true, force: false, errorOnExist: true });
  }
}
const files = [];
async function walk(folder) {
  for (const entry of await readdir(folder, { withFileTypes: true })) {
    assert.ok(!entry.isSymbolicLink()); const target = path.join(folder, entry.name);
    if (entry.isDirectory()) await walk(target);
    else { const data = await readFile(target); files.push({ path: path.relative(destination, target).replaceAll('\\', '/'), bytes: data.length, sha256: digest(data) }); }
  }
}
await walk(destination);
await writeFile(path.join(destination, 'manifest.json'), JSON.stringify({ version: 'directory-files-ui:v1',
  created_at: new Date().toISOString(), scope: 'UI and authorized file access only; not live-model quality acceptance.',
  legacy, source_sha256: packaged.source_sha256, image_id: packaged.image_id, serving,
  files: files.sort((a, b) => a.path.localeCompare(b.path)) }, null, 2), { flag: 'wx' });
for (const item of files) assert.equal(digest(await readFile(path.join(destination, item.path))), item.sha256);
console.log(JSON.stringify({ destination, files: files.length, verified: true, legacy }));
