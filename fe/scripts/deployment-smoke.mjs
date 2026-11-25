import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const output = path.join(root, 'test-results', `deployment-${new Date().toISOString().replaceAll(':', '-')}.json`);
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5173';
const receipt = { measured_at: new Date().toISOString(), origin, scope: 'Local deployed static FE, HTTP/cache/API proxy and container health only. No live AI, upload throughput, Google consent, email or security/SLO certification.', checks: [] };
function check(name, passed) { receipt.checks.push({ name, passed: Boolean(passed) }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); }
const get = route => fetch(origin + route, { redirect: 'manual', signal: AbortSignal.timeout(15000) });
try {
  const index = await get('/');
  const html = await index.text();
  check('entry_html_no_store', index.status === 200 && index.headers.get('cache-control')?.includes('no-store') && html.includes('type="module"'));
  for (const route of ['/chat', '/learning?panel=calendar', '/notebook', '/settings?section=models', '/auth/callback']) {
    const response = await get(route);
    check(`spa_reload_${route}`, response.status === 200 && response.headers.get('cache-control')?.includes('no-store') && await response.text() === html);
  }
  const asset = html.match(/src="(\/assets\/[^"?]+\.js)"/)?.[1];
  check('hashed_module_asset_declared', asset && /-[\w-]+\.js$/.test(asset));
  if (asset) {
    const response = await get(asset);
    check('module_asset_immutable_and_javascript', response.status === 200 && response.headers.get('cache-control')?.includes('immutable') && /javascript/.test(response.headers.get('content-type')));
    await response.arrayBuffer();
  }
  const missing = await get('/assets/retirement-nonexistent.js');
  check('missing_asset_is_404_not_spa', missing.status === 404);
  const health = await get('/healthz');
  check('nginx_health', health.status === 200 && (await health.text()).trim() === 'ok');
  const api = await get('/api/v1/preferences');
  check('anonymous_private_api_is_401_json', api.status === 401 && api.headers.get('content-type')?.includes('application/json'));
  const capabilities = await get('/api/v1/chat/capabilities');
  check('anonymous_readiness_discovery_requires_auth', capabilities.status === 401 && capabilities.headers.get('content-type')?.includes('application/json'));
  const backend = await get('/api/health');
  check('backend_health_is_proxied_json', backend.status === 200 && backend.headers.get('content-type')?.includes('application/json'));
  const container = JSON.parse(execFileSync('docker', ['inspect', 'thedocai-frontend'], { encoding: 'utf8' }))[0];
  receipt.image_id = container.Image;
  receipt.container_health = container.State.Health?.Status;
  check('default_container_healthy_without_legacy_mounts', receipt.container_health === 'healthy' && container.Mounts.length === 0);
  execFileSync('docker', ['exec', 'thedocai-frontend', 'nginx', '-t'], { stdio: 'pipe' });
  check('nginx_config_valid', true);
  receipt.frontend_lock_sha256 = createHash('sha256').update(await readFile(path.join(root, 'package-lock.json'))).digest('hex');
} catch (error) {
  receipt.error = error.message;
  check('smoke_completed', false);
}
await mkdir(path.dirname(output), { recursive: true });
await writeFile(output, JSON.stringify(receipt, null, 2) + '\n');
console.log(`Receipt: ${output}`);
if (receipt.checks.some(row => !row.passed)) process.exitCode = 1;
