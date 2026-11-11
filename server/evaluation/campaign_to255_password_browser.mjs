// Two real browser password sessions; service-issued OTP is never mailed/logged.
import { randomBytes, createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[A-Za-z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const output = path.resolve('server/evaluation/results/final_verification_campaign', label);
await mkdir(output);
const result = { checks: [], error_type: null, sessions_revoked: false,
  scope: 'Two real Chrome form logins and API password change revoke both sessions; service-issued undelivered OTP. No email, Google consent or all-application cache claim.' };
result.source_files = ['fe/src/routes/Login.tsx', 'fe/src/lib/authStore.ts', 'fe/src/lib/api.ts', 'fe/src/lib/installSessionBoundary.ts',
  'server/app/api/v1/auth.py', 'server/app/services/auth/auth_service.py'];
async function fingerprint() {
  const h = createHash('sha256');
  for (const f of result.source_files) { h.update(f); h.update(await readFile(f)); }
  return h.digest('hex');
}
result.source_before = await fingerprint();
const email = `accept-to255-${randomBytes(12).toString('hex')}@example.com`;
const password = `Fixture!9${randomBytes(16).toString('hex')}`;
const replacement = `Changed!9${randomBytes(16).toString('hex')}`;
const secrets = [email, password, replacement];
const api = 'http://127.0.0.1:8000/api/v1';
const origin = 'http://127.0.0.1:5173';
let browser, userId;
let stage = 'register';
const sessions = [];
const check = (name, passed) => result.checks.push({ name, passed: Boolean(passed), case_ids: ['AUTH-17'] });
try {
  const registration = await fetch(api + '/auth/register', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, full_name: 'Owned password browser fixture' }) });
  if (registration.status !== 201) throw new Error('Owned registration unavailable');
  userId = (await registration.json()).user.id;
  const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  for (let i = 0; i < 2; i++) {
    stage = `browser_form_${i}`;
    const context = await browser.createBrowserContext();
    const page = await context.newPage();
    await page.evaluateOnNewDocument(() => localStorage.setItem('ocr_ink_language', 'en'));
    await page.goto(origin + '/login', { waitUntil: 'domcontentloaded' });
    await page.waitForSelector('#email');
    await page.type('#email', email);
    await page.type('#password', password);
    await page.click('button[type="submit"]');
    await page.waitForFunction(() => location.pathname === '/chat', { timeout: 30000 });
    const token = await page.evaluate(() => ({ token: localStorage.getItem('accessToken'), refresh: localStorage.getItem('refreshToken') }));
    if (!token.token || !token.refresh) throw new Error('Session unavailable');
    secrets.push(token.token, token.refresh);
    sessions.push({ context, page, ...token });
    check(`browser_${i}_form_login`, true);
  }
  check('independent_refresh_sessions', sessions[0].refresh !== sessions[1].refresh);
  stage = 'undelivered_proof';
  // Only this newly registered principal can receive an undelivered test proof.
  const child = `import asyncio,json\nfrom uuid import UUID\nimport redis.asyncio as redis\nfrom app.core.config import settings\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom app.db.models import User\nfrom app.services.auth.auth_service import AuthService\nasync def main():\n cache=redis.from_url(settings.cache_redis_url or settings.redis_url)\n try:\n  async with AsyncSessionLocal() as db:\n   user=await db.get(User,UUID(${JSON.stringify(userId)}))\n   assert user is not None and user.email == ${JSON.stringify(email)} and user.email.startswith('accept-to255-')\n   proof=await AuthService(db,cache).request_otp(user.email,'password_change',send_email=False)\n   print(json.dumps({'otp':proof['otp']}))\n finally:\n  await cache.aclose()\n  await async_engine.dispose()\nasyncio.run(main())`;
  const encoded = Buffer.from(child).toString('base64');
  // Compose exec can resolve newer env_file values than the running API loaded.
  // Bind this child to the existing container's environment, without logging it.
  const running = JSON.parse(execFileSync('docker', ['inspect', 'thedocai-backend'], { encoding: 'utf8' }))[0].Config.Env;
  const overrides = ['DATABASE_URL', 'REDIS_URL', 'CACHE_REDIS_URL'].flatMap(key => {
    const entry = running.find(value => value.startsWith(key + '=')) || key + '=';
    secrets.push(entry.slice(key.length + 1));
    return ['-e', entry];
  });
  const stdout = execFileSync('docker', ['compose', 'exec', '-T', ...overrides, 'backend', 'python', '-c', `import base64;exec(base64.b64decode('${encoded}'))`],
    { encoding: 'utf8', timeout: 90000, stdio: ['ignore', 'pipe', 'pipe'] });
  const proof = JSON.parse(stdout.trim().split('\n').filter(line => line.startsWith('{')).at(-1));
  if (!proof.otp) throw new Error('Undelivered proof unavailable');
  secrets.push(proof.otp);
  stage = 'change_password';
  const changed = await fetch(api + '/auth/change-password', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + sessions[0].token },
    body: JSON.stringify({ current_password: password, otp: proof.otp, new_password: replacement }) });
  check('password_change_success', changed.status === 200);
  for (let i = 0; i < sessions.length; i++) {
    stage = `revoked_browser_${i}`;
    const session = sessions[i];
    const me = await fetch(api + '/auth/me', { headers: { Authorization: 'Bearer ' + session.token } });
    const refresh = await fetch(api + '/auth/refresh', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refresh_token: session.refresh }) });
    check(`browser_${i}_old_access_and_refresh_denied`, me.status === 401 && refresh.status === 401);
    await session.page.reload({ waitUntil: 'domcontentloaded' });
    await session.page.waitForSelector('#email', { timeout: 30000 });
    check(`browser_${i}_returns_login`, new URL(session.page.url()).pathname === '/login');
    check(`browser_${i}_old_local_auth_cleared`, await session.page.evaluate(() => !localStorage.getItem('accessToken') && !localStorage.getItem('refreshToken')));
    await session.page.screenshot({ path: path.join(output, `revoked_browser_${i}.png`) });
  }
  result.sessions_revoked = result.checks.filter(c => c.name.endsWith('_old_access_and_refresh_denied')).every(c => c.passed);
} catch (error) {
  result.error_type = error.name;
  result.error_stage = stage;
  if (error.stderr) result.child_error_classes = [...new Set(String(error.stderr).match(/\b[A-Za-z]+(?:Error|Exception)\b/g) || [])];
} finally {
  for (const session of sessions) await fetch(api + '/auth/logout', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + session.token }, body: JSON.stringify({ refresh_token: session.refresh }) }).catch(() => null);
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && result.checks.length === 10 && result.checks.every(c => c.passed) && result.sessions_revoked && result.source_before === result.source_after;
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(s => s && serialized.includes(s))) throw new Error('Secret output guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
}
console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error_type: result.error_type }));
process.exitCode = result.passed ? 0 : 1;
