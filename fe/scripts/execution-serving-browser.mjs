// Actual deployed UI/API, no doubles, model calls or business writes.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const out = path.resolve('test-results', 'execution-serving-' + new Date().toISOString().replaceAll(':', '-'));
await mkdir(out, { recursive: true });
const receipt = { scope: 'Read-only central diagnostics on deployed FE/API, temporary existing-admin session only.', checks: [], errors: [], blocked_writes: [] };
const py = code => execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', maxBuffer: 1024 * 1024 });
const check = (name, passed) => { receipt.checks.push({ name, passed: Boolean(passed) }); console.log((passed ? 'PASS ' : 'FAIL ') + name); assert.ok(passed, name); };
let session, browser;
try {
 session = JSON.parse(py(`import asyncio,json,logging
from uuid import uuid4
from sqlalchemy import select
from app.db.models import User,RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from app.core.security import create_token_pair
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 async with AsyncSessionLocal() as db:
  before=await protected_snapshot(db)
  user=await db.scalar(select(User).where(User.is_active.is_(True),User.role_global=='ADMIN').order_by(User.id).limit(1))
  assert user is not None
  sid=uuid4(); pair,digest,expiry=create_token_pair(str(user.id),user.role_global,str(sid))
  db.add(RefreshToken(id=sid,user_id=user.id,token_hash=digest,expires_at=expiry,ip_address='127.0.0.1')); await db.commit()
  value={'session_id':str(sid),'access_token':pair.access_token,'refresh_token':pair.refresh_token,'before':before,
   'user':{'id':str(user.id),'email':user.email,'name':user.full_name or '', 'role':'admin','createdAt':user.created_at.isoformat()}}
 await async_engine.dispose()
 return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`));
 const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
 const { puppeteer } = await import(pathToFileURL(modulePath).href);
 browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
 const page = await browser.newPage();
 page.on('pageerror', error => receipt.errors.push(error.message));
 await page.setRequestInterception(true);
 page.on('request', request => {
  const url = new URL(request.url());
  if (url.pathname.startsWith('/api/') && !['GET', 'OPTIONS'].includes(request.method())) {
   receipt.blocked_writes.push({ path: url.pathname, method: request.method() }); return void request.abort();
  }
  void request.continue();
 });
 await page.goto('http://localhost:5173', { waitUntil: 'networkidle2' });
 await page.evaluate(session => {
  localStorage.setItem('accessToken', session.access_token);
  localStorage.setItem('refreshToken', session.refresh_token);
  localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: session.user, accessToken: session.access_token,
   refreshToken: session.refresh_token, accessTokenExpiresAt: new Date(Date.now() + 900000).toISOString() }));
  localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
 }, session);
 await page.setViewport({ width: 1440, height: 960 });
 await page.goto('http://localhost:5173/settings?section=ai-diagnostics', { waitUntil: 'networkidle2' });
 await page.waitForSelector('[data-execution-count="succeeded"]');
 check('real admin Settings available', Boolean(await page.$('[data-settings-section="ai-diagnostics"]')));
 check('real PostgreSQL process table populated', await page.$$eval('.execution-section table', tables => tables.some(table => table.querySelectorAll('tbody tr').length >= 7)));
 check('no runtime or query error', !await page.$('[data-execution-diagnostics] [role="alert"]') && receipt.errors.length === 0);
 for (const width of [1440, 390, 320]) {
  await page.setViewport({ width, height: 960 });
  check('deployed layout fits ' + width, await page.$eval('[data-execution-diagnostics]', element => {
   const box = element.getBoundingClientRect();
   return box.left >= 0 && box.right <= innerWidth + 1 && document.documentElement.scrollWidth <= innerWidth + 1;
  }));
  await page.screenshot({ path: path.join(out, 'diagnostics-' + width + '.png'), fullPage: true });
 }
 check('read-only browser made no business writes', receipt.blocked_writes.length === 0);
} catch (error) { receipt.failure = error.message; throw error; }
finally {
 if (browser) await browser.close();
 if (session) {
  const cleanup = JSON.parse(py(`import asyncio,json,logging
from uuid import UUID
from datetime import datetime,timezone
from sqlalchemy import select
from app.db.models import RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 async with AsyncSessionLocal() as db:
  row=await db.get(RefreshToken,UUID('${session.session_id}')); assert row is not None
  row.revoked_at=datetime.now(timezone.utc); await db.commit()
  after=await protected_snapshot(db)
  value={'revoked':row.revoked_at is not None,'after':after}
 await async_engine.dispose(); return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`));
  receipt.protected_unchanged = JSON.stringify(session.before) === JSON.stringify(cleanup.after);
  check('QA session revoked', cleanup.revoked);
  check('huhuhu protected unchanged', receipt.protected_unchanged);
 }
 receipt.passed = !receipt.failure && receipt.checks.every(row => row.passed);
 await writeFile(path.join(out, 'result.json'), JSON.stringify(receipt, null, 2));
 console.log(out);
}
