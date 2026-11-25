// Authenticated read-only serving probe. Never submits Chat/model or edits existing data.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const output = path.resolve('test-results', `file-library-serving-${Date.now()}`);
await mkdir(output, { recursive: true });
const workspace = '322ee8a9-ddc2-445d-9f71-af0b9f91829b';
const failedRoom = 'bf0cb57a-fead-43d9-98c6-c294fb29742f';
const result = { scope: 'Read-only huhuhu serving UI/API; no model requests, creation, deletion or configuration writes.', checks: [], browser_errors: [], writes: [], screenshots: [] };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); };
const py = code => execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', maxBuffer: 1024 * 1024 });
let session, browser;
try {
  session = JSON.parse(py(`import asyncio,json,logging
from sqlalchemy import select,func
from uuid import UUID,uuid4
from app.db.models import User,Workspace,RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from app.core.security import create_token_pair
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 async with AsyncSessionLocal() as db:
  u=await db.scalar(select(User).where(func.lower(User.email)=='52300065@student.tdtu.edu.vn',User.is_active.is_(True)))
  w=await db.get(Workspace,UUID('${workspace}')); assert u and w and w.name=='huhuhu' and w.owner_id==u.id
  before=await protected_snapshot(db); sid=uuid4(); pair,digest,expiry=create_token_pair(str(u.id),u.role_global,str(sid))
  db.add(RefreshToken(id=sid,user_id=u.id,token_hash=digest,expires_at=expiry,ip_address='127.0.0.1')); await db.commit()
  value={'session_id':str(sid),'access_token':pair.access_token,'refresh_token':pair.refresh_token,'before':before,'user':{'id':str(u.id),'email':u.email,'name':u.full_name or '', 'role':'admin' if u.role_global=='ADMIN' else 'user','createdAt':u.created_at.isoformat()}}
 await async_engine.dispose(); return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`));
  result.protected_before = session.before;
  const api = async route => {
    const response = await fetch(`http://localhost:8000/api/v1${route}`, { headers: { Authorization: `Bearer ${session.access_token}` }, signal: AbortSignal.timeout(30000) });
    assert.ok(response.ok, `${response.status} ${route}`); return response.json();
  };
  const listed = await api(`/study/files?workspace_id=${workspace}`);
  result.listed_files = listed.items;
  check('real_library_excludes_failed_word', !listed.items.some(file => file.id === '22ebdcaa-8823-56ee-a07d-4bfa4602cca6'));
  const denied = await fetch('http://localhost:8000/api/v1/study/artifacts/22ebdcaa-8823-56ee-a07d-4bfa4602cca6/download', { headers: { Authorization: `Bearer ${session.access_token}` } });
  check('historical_failed_word_download_denied', denied.status === 409);
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const page = await browser.newPage();
  page.on('pageerror', error => result.browser_errors.push(error.message));
  page.on('request', request => { if (new URL(request.url()).pathname.startsWith('/api/') && request.method() !== 'GET' && request.method() !== 'OPTIONS') result.writes.push({ route: new URL(request.url()).pathname, method: request.method() }); });
  await page.goto('http://localhost:5173', { waitUntil: 'networkidle2' });
  await page.evaluate(({ session, workspace }) => {
    localStorage.setItem('accessToken', session.access_token); localStorage.setItem('refreshToken', session.refresh_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: session.user, accessToken: session.access_token, refreshToken: session.refresh_token, accessTokenExpiresAt: new Date(Date.now() + 900000).toISOString() }));
    localStorage.setItem('currentWorkspaceId', workspace); localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
  }, { session, workspace });
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(`http://localhost:5173/chat?workspace_id=${workspace}&conversation_id=${failedRoom}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-chat-files]');
  check('failed_historical_message_has_no_download_or_export', await page.$$eval('[data-answer-body]', bodies => {
    const failed = bodies.filter(body => /kiểm chứng xong|dịch vụ AI hiện chưa/.test(body.textContent));
    return failed.length === 2 && failed.every(body => !body.querySelector('[data-agent-file]') && !body.parentElement.querySelector('[data-document-export]'));
  }));
  await page.click('[data-chat-files]'); await page.waitForSelector('[data-chat-panel=files] [data-file-type]');
  await page.waitForFunction(() => document.querySelector('[data-chat-panel=files] [aria-busy]')?.getAttribute('aria-busy') === 'false');
  for (const format of ['docx', 'pdf', 'xlsx', 'pptx', 'csv', 'txt', 'md', 'image']) {
    await page.click('[data-file-type]'); await page.waitForSelector(`[data-file-type-option=${format}]`); await page.click(`[data-file-type-option=${format}]`);
    await page.waitForSelector('[role=listbox]', { hidden: true });
    check(`serving_filter_${format}`, await page.$eval('[data-file-type]', (el, value) => el.textContent.includes(value === 'image' ? 'Hình ảnh' : value.toUpperCase()), format));
  }
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 });
    check(`serving_file_panel_fits_${width}`, await page.$eval('[data-chat-panel=files]', el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= innerWidth + 1));
    const name = `files-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
  }
  const groups = await api(`/agents/groups?workspace_id=${workspace}&limit=50&offset=0`);
  if (groups.items.length) {
    await page.goto(`http://localhost:5173/chat?workspace_id=${workspace}&conversation_id=${groups.items[0].conversation_id}&agent_group=1`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-chat-group]'); await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-view=overview]');
    await page.waitForFunction(() => !document.querySelector('[data-group-view=members]')?.disabled, { timeout: 60000 });
    for (const view of ['overview', 'members', 'settings']) {
      await page.click(`[data-group-view=${view}]`);
      await page.waitForFunction(value => document.querySelector(`[data-group-view="${value}"]`)?.getAttribute('aria-selected') === 'true', {}, view);
      check(`serving_group_${view}`, true);
    }
    check('group_old_files_section_removed', !await page.$('[data-agent-files]'));
    await page.click('[data-chat-panel=group] [aria-label="Đóng"]'); await page.waitForSelector('[data-chat-panel=group]', { hidden: true });
    await page.click('[data-chat-files]'); await page.waitForSelector('[data-chat-panel=files]');
    check('group_files_use_shared_dock', !await page.$('[data-chat-panel=group]'));
  }
  check('no_model_or_data_writes', result.writes.length === 0);
  check('no_browser_errors', result.browser_errors.length === 0);
} catch (error) { result.error = error.stack; process.exitCode = 1; }
finally {
  if (browser) await browser.close();
  if (session) {
    result.protected_after = JSON.parse(py(`import asyncio,json,logging
from uuid import UUID
from datetime import datetime,timezone
from sqlalchemy import update
from app.db.models import RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 async with AsyncSessionLocal() as db:
  await db.execute(update(RefreshToken).where(RefreshToken.id==UUID('${session.session_id}')).values(revoked_at=datetime.now(timezone.utc))); await db.commit()
  after=await protected_snapshot(db)
 await async_engine.dispose(); return after
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`));
    result.evaluation_session_revoked = true;
    check('protected_data_unchanged', JSON.stringify(result.protected_before) === JSON.stringify(result.protected_after));
  }
  result.passed = !result.error && result.checks.every(check => check.passed);
  if (!result.passed) process.exitCode = 1;
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify({ output, passed: result.passed, checks: result.checks.length, error: result.error }));
}
