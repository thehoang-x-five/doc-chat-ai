// Freeze only this campaign's public receipts, disposable fixtures and source snapshots.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { cp, lstat, mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const serving = process.argv[2];
assert.match(serving || '', /^huhuhu-workspace-\d+$/);
const destination = path.join(root, 'docs/research/reference-repo-reviews/evidence/2026-11-22/document-files');
try { await lstat(destination); throw new Error('Evidence already frozen; do not overwrite it'); }
catch (error) { if (error.code !== 'ENOENT') throw error; }
const sources = [
  'server/app/services/study/document_files.py', 'server/app/services/study/document_file_repository.py',
  'server/app/services/agentic/adapters/actor_files.py', 'server/app/services/agentic/actor_execution.py',
  'server/app/services/agentic/agent_registry.py', 'server/app/services/agentic/finalizer.py',
  'server/app/services/conversation/chat_pipeline.py', 'server/app/services/conversation/quality_contract.py',
  'server/app/services/conversation/surface_capabilities.py', 'server/app/services/study/notebook_assistant_service.py',
  'server/app/api/v1/study.py', 'server/app/schemas/document_files.py', 'server/app/schemas/study.py',
  'server/app/schemas/notebook_assistant.py', 'server/requirements.txt', 'server/Dockerfile',
  'server/tests/agentic/test_document_files.py', 'server/tests/agentic/test_independent_actors.py',
  'server/tests/notebook_assistant/test_sources.py', 'server/tests/notebook_assistant/test_summary_vision.py',
  'server/tests/notebook_assistant/test_scoped_migration.py',
  'fe/src/components/chat/DocumentExportMenu.tsx', 'fe/src/components/chat/CompletedAnswerActions.tsx',
  'fe/src/components/chat/FloatingChatBubble.tsx', 'fe/src/components/agents/AgentFileDownload.tsx',
  'fe/src/components/notebook/NoteCompanion.tsx', 'fe/src/routes/Chat.tsx',
  'fe/src/lib/api.ts', 'fe/src/lib/notebookAssistant.ts',
  'fe/scripts/workspace-browser.mjs', 'fe/scripts/huhuhu-workspace-browser.mjs',
  'scripts/freeze_document_files_evidence.mjs',
  'docs/agent-build-2026-11-13/DOCUMENT_FILES_2026_11_22.md',
  'docs/IMPLEMENTATION_PLAN.md', 'docs/API_REFERENCE.md', 'docs/chat_modes_matrix.md',
  'docs/reports/weekly/WEEK_10_RESEARCH_PROGRESS_REPORT.md',
  'docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md',
  'docs/uml/06_chat_full_flow.puml', 'docs/uml/07_agent_full_flow.puml',
];
const receipts = [
  ...['tests-20261122-v1', 'regression-20261122-v2', 'focused-20261122-v3', 'regression-20261122-v4',
    'final-focused-20261122-v5', 'regression-20261122-v6', 'chat-publication-20261122-v1', 'final-20261122-v7']
    .map(name => `server/evaluation/results/document-files-${name}.xml`),
  'server/evaluation/results/document-files-20261122-v7',
  'server/evaluation/results/document-files-serving-parsers-20261122-v2.json',
  'server/evaluation/results/local-fe-package-20261122-document-files-v2.json',
  'server/evaluation/results/context-idle-20261122-document-files-final.json',
  `fe/test-results/${serving}`, 'fe/test-results/workspace-2026-11-22T06-44-52.898Z',
  'fe/test-results/notebook-assistant-2026-11-22T06-36-40.830Z',
  'fe/test-results/deployment-2026-11-22T06-46-47.742Z.json',
  'fe/test-results/document-files-unit-20261122.log',
];
for (const [category, files] of [['source', sources], ['receipts', receipts]]) {
  for (const name of files) {
    const target = path.join(destination, category, name);
    await mkdir(path.dirname(target), { recursive: true });
    await cp(path.join(root, name), target, { recursive: true, errorOnExist: true, force: false });
  }
}
const files = [];
async function walk(directory) {
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    assert.ok(!entry.isSymbolicLink()); const filename = path.join(directory, entry.name);
    if (entry.isDirectory()) await walk(filename);
    else { const data = await readFile(filename); files.push({ path: path.relative(destination, filename).replaceAll('\\', '/'), bytes: data.length, sha256: createHash('sha256').update(data).digest('hex') }); }
  }
}
await walk(destination);
const manifest = { version: 'document-file-evidence:v1', created_at: new Date().toISOString(),
  scope: 'Native file technical acceptance, not live-model or scientific parity. Raw failed receipts retained.',
  group_input_cap: 32000, serving, files: files.sort((a, b) => a.path.localeCompare(b.path)) };
await writeFile(path.join(destination, 'manifest.json'), JSON.stringify(manifest, null, 2));
for (const item of files) assert.equal(createHash('sha256').update(await readFile(path.join(destination, item.path))).digest('hex'), item.sha256);
console.log(JSON.stringify({ destination, files: files.length, verified: true }));
