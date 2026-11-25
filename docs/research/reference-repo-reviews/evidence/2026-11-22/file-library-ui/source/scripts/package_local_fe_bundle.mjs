// Offline FE packaging when registry DNS is unavailable. Never mutates a running container.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cp, lstat, mkdir, mkdtemp, readFile, readdir, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const label = process.argv[2];
if (!label || !/^[a-z0-9_-]+$/.test(label)) throw new Error('Unique receipt label required');
const receiptPath = path.join(root, 'server/evaluation/results', `local-fe-package-${label}.json`);
try { await lstat(receiptPath); throw new Error('Receipt already exists'); } catch (error) { if (error.code !== 'ENOENT') throw error; }
const run = (command, args, extra = {}) => execFileSync(command, args, { cwd: root, encoding: 'utf8', maxBuffer: 16 * 1024 * 1024, ...extra });
async function files(folder) {
  const rows = [];
  for (const name of (await readdir(folder)).sort()) {
    const target = path.join(folder, name), stat = await lstat(target);
    if (stat.isSymbolicLink()) throw new Error('Symlinks are not allowed in an FE package');
    if (stat.isDirectory()) rows.push(...await files(target));
    else if (stat.isFile()) rows.push(target);
    else throw new Error('Unexpected build input type');
  }
  return rows;
}
async function fingerprint(paths, base) {
  const hash = createHash('sha256');
  for (const target of paths.sort()) {
    const name = path.relative(base, target).split(path.sep).join('/');
    hash.update(name); hash.update('\0'); hash.update(await readFile(target)); hash.update('\0');
  }
  return hash.digest('hex');
}
async function sourceFingerprint() {
  return fingerprint([...(await files(path.join(root, 'fe/src'))), ...(await files(path.join(root, 'fe/public'))),
    ...['package.json', 'package-lock.json', 'index.html', 'vite.config.ts', 'nginx.conf'].map(name => path.join(root, 'fe', name))], root);
}
const receipt = { scope: 'Local Vite build plus existing serving Nginx image, no registry/dependency changes or service restart.', label, passed: false };
try {
  const current = JSON.parse(run('docker', ['inspect', '--format', '{{json .Image}}', 'thedocai-frontend']).trim());
  if (!/^sha256:[a-f0-9]{64}$/.test(current)) throw new Error('Invalid serving image ID');
  const config = JSON.parse(run('docker', ['image', 'inspect', '--format', '{{json .Config}}', current]));
  if (!config.Cmd?.includes('nginx')) throw new Error('Serving base is not the expected Nginx runtime');
  receipt.base_image_id = current;
  receipt.source_sha256 = await sourceFingerprint();
  const npm = process.platform === 'win32' ? (process.env.ComSpec || 'cmd.exe') : 'npm';
  run(npm, process.platform === 'win32' ? ['/d', '/s', '/c', 'npm.cmd run build'] : ['run', 'build'], { cwd: path.join(root, 'fe') });
  if (await sourceFingerprint() !== receipt.source_sha256) throw new Error('Source changed during build');
  const dist = path.join(root, 'fe/dist');
  const bundleFiles = await files(dist);
  receipt.bundle_sha256 = await fingerprint(bundleFiles, dist);
  receipt.bundle_files = bundleFiles.length;
  receipt.index_sha256 = createHash('sha256').update(await readFile(path.join(dist, 'index.html'))).digest('hex');
  const temp = await mkdtemp(path.join(os.tmpdir(), 'thedocai-local-fe-'));
  const destination = `/opt/thedocai-fe/${receipt.bundle_sha256}`;
  const nginx = await readFile(path.join(root, 'fe/nginx.conf'), 'utf8');
  if (nginx.split('root /usr/share/nginx/html;').length !== 2) throw new Error('Unexpected Nginx root config');
  await cp(dist, path.join(temp, 'bundle'), { recursive: true, errorOnExist: true, force: false });
  await writeFile(path.join(temp, 'nginx.conf'), nginx.replace('root /usr/share/nginx/html;', `root ${destination};`), { flag: 'wx' });
  const baseTag = `thedocai-local-fe-base:${label}`, candidate = `thedocai-local-fe:${label}`;
  run('docker', ['tag', current, baseTag]);
  await writeFile(path.join(temp, 'Dockerfile'), `FROM ${baseTag}\nCOPY bundle ${destination}\nCOPY nginx.conf /etc/nginx/conf.d/default.conf\nLABEL org.thedocai.fe.source-sha256="${receipt.source_sha256}" org.thedocai.fe.bundle-sha256="${receipt.bundle_sha256}"\n`, { flag: 'wx' });
  run('docker', ['build', '--network=none', '--pull=false', '-t', candidate, temp], { env: { ...process.env, DOCKER_BUILDKIT: '0' } });
  run('docker', ['run', '--rm', '--network=none', '--add-host=backend:127.0.0.1', '--entrypoint=nginx', candidate, '-t']);
  const index = run('docker', ['run', '--rm', '--network=none', '--entrypoint=sha256sum', candidate, `${destination}/index.html`]);
  if (index.split(/\s+/)[0] !== receipt.index_sha256) throw new Error('Packaged index does not match local build');
  run('docker', ['tag', current, `thedocai-fe-rollback:${label}`]);
  run('docker', ['tag', candidate, 'doc-chat-ai-frontend:latest']);
  receipt.image_id = run('docker', ['image', 'inspect', '--format', '{{.Id}}', candidate]).trim();
  receipt.passed = true;
} catch (error) { receipt.failure = error.message; }
await mkdir(path.dirname(receiptPath), { recursive: true });
await writeFile(receiptPath, JSON.stringify(receipt, null, 2), { flag: 'wx' });
console.log(JSON.stringify(receipt));
process.exitCode = receipt.passed ? 0 : 1;
