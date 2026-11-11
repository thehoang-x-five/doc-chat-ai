import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
assert(!existsSync(path.join(repo, 'fe/scripts/legacy-frontend-baseline.json')), 'Baseline is already pinned. Do not overwrite it after legacy retirement; verification reads the recorded Git commit.');
const git = args => execFileSync('git', args, { cwd: repo, maxBuffer: 16 * 1024 * 1024 });
const commit = git(['rev-parse', 'HEAD']).toString().trim();
const files = git(['ls-tree', '-r', '--name-only', commit, 'frontend']).toString().trim().split('\n')
  .filter(file => !/\/\.env(?:\.|$)/.test(file));
const digest = data => createHash('sha256').update(data).digest('hex');
const entries = [];
for (const file of files) {
  const original = git(['show', `${commit}:${file}`]);
  const working = await readFile(path.join(repo, file));
  assert.equal(digest(working.toString().replaceAll('\r\n', '\n')), digest(original.toString().replaceAll('\r\n', '\n')), `Uncommitted legacy edits: ${file}`);
  entries.push({ path: file, sha256: digest(original) });
}
const manifest = { schema: 'legacy-frontend-git-baseline:v1', commit, scope: 'Tracked legacy code/config/assets only; .env and .env.example excluded. No credentials or source copies.', files: entries };
await writeFile(path.join(repo, 'fe/scripts/legacy-frontend-baseline.json'), JSON.stringify(manifest, null, 2) + '\n');
console.log(JSON.stringify({ commit, files: entries.length, status: 'PINNED' }));
