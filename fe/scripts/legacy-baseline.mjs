import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const directory = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(directory, '../..');
const manifest = JSON.parse(readFileSync(path.join(directory, 'legacy-frontend-baseline.json'), 'utf8'));
assert.equal(manifest.schema, 'legacy-frontend-git-baseline:v1');
assert.match(manifest.commit, /^[0-9a-f]{40}$/);
const hashes = new Map(manifest.files.map(file => [file.path, file.sha256]));
const cache = new Map();
export function legacyFiles() { return [...hashes.keys()].filter(file => file.startsWith('frontend/src/')).map(file => file.slice('frontend/src/'.length)); }
export async function readLegacy(relative) {
  const file = `frontend/src/${relative}`;
  assert(hashes.has(file), `Unpinned legacy path: ${file}`);
  if (!cache.has(file)) {
    const source = execFileSync('git', ['show', `${manifest.commit}:${file}`], { cwd: repo, maxBuffer: 16 * 1024 * 1024 });
    assert.equal(createHash('sha256').update(source).digest('hex'), hashes.get(file), `Legacy checksum mismatch: ${file}`);
    cache.set(file, source.toString('utf8'));
  }
  return cache.get(file);
}
