// Recoverable source snapshots only. Never deletes or writes to reference repos.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { lstat, mkdir, readdir, realpath, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const label = process.argv[2];
const destination = process.argv[3];
if (!label || !/^[a-z0-9_-]+$/.test(label) || !destination || !path.isAbsolute(destination)) {
  throw new Error('Usage: node scripts/archive_agent_reference_repos.mjs UNIQUE_LABEL ABSOLUTE_PRIVATE_DESTINATION');
}
const parent = path.dirname(project);
const output = path.resolve(destination, label);
const excluded = new Set(['node_modules', '.venv', '.next', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache']);
const hash = value => createHash('sha256').update(value).digest('hex');
const within = (child, root) => child === root || child.startsWith(root + path.sep);
if (within(output, parent) || within(output, project)) throw new Error('Private archives must be outside the GitHub/project tree');
async function plainDirectory(value) {
  if (!(await lstat(value)).isDirectory() || (await lstat(value)).isSymbolicLink() || path.resolve(await realpath(value)).toLowerCase() !== path.resolve(value).toLowerCase()) {
    throw new Error('Refusing linked or unexpected directory');
  }
}
async function fileHash(file) {
  const digest = createHash('sha256');
  for await (const chunk of createReadStream(file)) digest.update(chunk);
  return digest.digest('hex');
}
async function snapshot(root) {
  const files = [];
  async function walk(directory, relative = '') {
    for (const entry of (await readdir(directory, { withFileTypes: true })).sort((a, b) => a.name.localeCompare(b.name, 'en'))) {
      if (entry.isDirectory() && excluded.has(entry.name)) continue;
      const name = relative ? `${relative}/${entry.name}` : entry.name;
      const absolute = path.join(directory, entry.name);
      const stat = await lstat(absolute);
      if (stat.isSymbolicLink()) throw new Error(`Refusing link in snapshot: ${name}`);
      if (stat.isDirectory()) await walk(absolute, name);
      else if (stat.isFile()) files.push({ path: name, bytes: stat.size, sha256: await fileHash(absolute) });
      else throw new Error(`Unsupported file type: ${name}`);
    }
  }
  await walk(root);
  return files;
}
function git(root, ...args) {
  return execFileSync('git', ['-c', 'core.fsmonitor=false', '-C', root, ...args], {
    env: { ...process.env, GIT_OPTIONAL_LOCKS: '0' }, maxBuffer: 32 * 1024 * 1024,
  });
}
const receipt = { created_at: new Date().toISOString(), scope: 'Recoverable local source archives with .git, tracked changes and ignored data/config. Reinstallable dependencies/caches excluded. Not feature acceptance or permission to delete.', canonical_plan: 'docs/IMPLEMENTATION_PLAN.md revision 3.4', private_destination: output, deleted: false, repositories: [] };
await plainDirectory(parent);
await mkdir(destination, { recursive: true });
await plainDirectory(destination);
await mkdir(output); // Refuse to overwrite any previous run, including failed partial runs.
for (const name of ['xiajiao', 'openagents']) {
  const source = path.resolve(parent, name);
  if (path.basename(source) !== name || path.dirname(source) !== parent) throw new Error('Unexpected source path');
  await plainDirectory(source); await plainDirectory(path.join(source, '.git'));
  const tracked = git(source, 'ls-files', '-z').toString('utf8').split('\0').filter(Boolean);
  if (tracked.some(file => file.split('/').some(part => excluded.has(part)))) throw new Error('Exclusion would omit a tracked file');
  const head = git(source, 'rev-parse', 'HEAD').toString('utf8').trim();
  const status = git(source, 'status', '--porcelain=v1', '--untracked-files=all', '-z');
  const before = await snapshot(source);
  const archive = path.join(output, `${name}.tar.gz`);
  execFileSync('tar.exe', ['-czf', archive, ...[...excluded].map(value => `--exclude=${value}`), '-C', parent, name], { timeout: 600000, maxBuffer: 1024 * 1024 });
  const after = await snapshot(source);
  if (hash(JSON.stringify(before)) !== hash(JSON.stringify(after))) throw new Error(`${name} changed during archive; keep source and retry with a new label`);
  const restored = path.join(output, `verified-restore-${name}`);
  await mkdir(restored);
  execFileSync('tar.exe', ['-xzf', archive, '-C', restored], { timeout: 600000, maxBuffer: 1024 * 1024 });
  const restoredRoot = path.join(restored, name);
  await plainDirectory(restoredRoot);
  const restoredFiles = await snapshot(restoredRoot);
  if (hash(JSON.stringify(before)) !== hash(JSON.stringify(restoredFiles))) throw new Error(`${name} restored bytes differ`);
  if (git(restoredRoot, 'rev-parse', 'HEAD').toString('utf8').trim() !== head || !git(restoredRoot, 'status', '--porcelain=v1', '--untracked-files=all', '-z').equals(status)) {
    throw new Error(`${name} restored Git state differs`);
  }
  await writeFile(path.join(output, `${name}.files.private.json`), JSON.stringify({ head, status_sha256: hash(status), excluded: [...excluded], files: before }, null, 2), { flag: 'wx' });
  receipt.repositories.push({ name, head, files: before.length, bytes: before.reduce((sum, row) => sum + row.bytes, 0), archive_sha256: await fileHash(archive), status_sha256: hash(status), restored_byte_and_git_state_verified: true, source_unchanged: true, excluded_directories: [...excluded] });
  console.log(JSON.stringify({ name, files: before.length, restored_verified: true, deleted: false }));
}
await writeFile(path.join(output, 'receipt.json'), JSON.stringify(receipt, null, 2), { flag: 'wx' });
const publicReceipt = path.join(project, 'docs/research/reference-repo-reviews/evidence/2026-11-12', `agent-reference-archives-${label}.json`);
await mkdir(path.dirname(publicReceipt), { recursive: true });
await writeFile(publicReceipt, JSON.stringify(receipt, null, 2), { flag: 'wx' });
console.log(JSON.stringify({ receipt: publicReceipt, private_destination: output, deleted: false }));
