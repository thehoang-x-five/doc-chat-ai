import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const manifest = JSON.parse(await readFile(path.join(root, 'fe/scripts/legacy-frontend-baseline.json'), 'utf8'));
const relocations = {
  'frontend/src/routes/Dashboard.tsx': ['fe/src/routes/Learning.tsx'],
  'frontend/src/routes/MemoryManagement.tsx': ['fe/src/components/memori/MemorySidebar.tsx', 'fe/src/components/notebook/NotebookNotes.tsx'],
  'frontend/src/hooks/useMemori.ts': ['fe/src/components/memori/MemorySidebar.tsx', 'fe/src/components/notebook/NotebookNotes.tsx'],
  'frontend/src/components/memori/FactManagementPanel.tsx': ['fe/src/components/memori/MemorySidebar.tsx', 'fe/src/components/notebook/NotebookNotes.tsx'],
  'frontend/src/components/memori/KnowledgeGraphView.tsx': ['fe/src/components/memori/MemoryGraph.tsx'],
  'frontend/Dockerfile': ['fe/Dockerfile.production'],
};
const hash = data => createHash('sha256').update(data).digest('hex');
const rows = [];
for (const entry of manifest.files) {
  assert(entry.path.startsWith('frontend/') && !entry.path.includes('..') && !/\/\.env(?:\.|$)/.test(entry.path));
  const original = execFileSync('git', ['show', `${manifest.commit}:${entry.path}`], { cwd: root, maxBuffer: 16 * 1024 * 1024 });
  assert.equal(hash(original), entry.sha256, `Pinned baseline changed: ${entry.path}`);
  const destinations = relocations[entry.path] || [entry.path.replace(/^frontend\//, 'fe/')];
  const replacements = [];
  for (const destination of destinations) {
    const content = await readFile(path.join(root, destination));
    replacements.push({ path: destination, sha256: hash(content), identical_normalized: content.toString().replaceAll('\r\n', '\n') === original.toString().replaceAll('\r\n', '\n') });
  }
  rows.push({ path: entry.path, baseline_sha256: entry.sha256, replacements });
}
// Reject untracked source/assets rather than deleting somebody's new work.
const pinned = new Set(manifest.files.map(entry => entry.path));
async function verifyTracked(directory) {
  for (const item of await readdir(path.join(root, directory), { withFileTypes: true })) {
    const file = directory + '/' + item.name;
    assert(!item.isSymbolicLink(), `Unexpected link: ${file}`);
    if (item.isDirectory()) await verifyTracked(file);
    else assert(pinned.has(file), `Unpinned legacy file: ${file}`);
  }
}
for (const directory of ['frontend/src', 'frontend/public']) {
  try { await verifyTracked(directory); } catch (error) { if (error.code !== 'ENOENT') throw error; }
}
const output = path.join(root, 'fe/test-results', `legacy-retirement-${new Date().toISOString().replaceAll(':', '-')}.json`);
await mkdir(path.dirname(output), { recursive: true });
await writeFile(output, JSON.stringify({ scope: 'Per-file baseline checksums and replacement locations only; structural parity and browser receipts are separate, not semantic equivalence of every line.', commit: manifest.commit, files: rows }, null, 2) + '\n');
console.log(JSON.stringify({ status: 'PASS', mapped_files: rows.length, output }));
