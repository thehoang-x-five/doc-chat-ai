import './legacy_frontend_guard.mjs';
// Disabled input-video boundary, using only an existing disposable Settings fixture.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const base = 'server/evaluation/results/final_verification_campaign';
const output = path.resolve(base, label);
await mkdir(output);
const fixture = JSON.parse(await readFile(path.join(base, '20261031_settings_after_v11/probe.json'), 'utf8')).fixture;
const uid = fixture.user_ids[0], wid = fixture.workspace_ids[0];
const extensions = ['mp4', 'webm', 'mov', 'mkv', 'avi', 'mpeg', 'mpg', '3gp', '3g2'];
const files = ['frontend/src/routes/KnowledgeBase.tsx', 'frontend/src/components/common/DocumentViewer.tsx',
  'frontend/src/utils/file.ts', 'frontend/src/utils/sourceUrls.ts', 'frontend/src/lib/api.ts',
  'frontend/src/types.ts', 'server/app/api/v1/documents.py',
  'server/app/services/documents/document_service.py', 'server/app/utils/validation.py'];
const result = { scope: 'All nine disabled video extensions: live forced upload returns 415, actual file-input accept excludes them and injected selection is rejected without POST. Dummy nonempty bytes, not codec/media processing or audio regression.',
  extensions, checks: [], errors: [], blocked_writes: [], upload_requests: [], url_controls: [] };
let browser, token;
function python(code) {
  return execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', `import base64;exec(base64.b64decode('${Buffer.from(code).toString('base64')}'))`],
    { encoding: 'utf8', timeout: 30000, stdio: ['ignore', 'pipe', 'pipe'] }).trim();
}
async function fingerprint() {
  const hash = createHash('sha256');
  for (const file of files) { hash.update(file); hash.update(await readFile(file)); }
  return hash.digest('hex');
}
const check = (name, passed, detail) => {
  result.checks.push({ name, passed: Boolean(passed), detail });
  console.log(name, passed ? 'PASS' : 'FAIL');
};
function snapshot() {
  return JSON.parse(python(`import asyncio,json\nfrom uuid import UUID\nfrom sqlalchemy import select,func\nfrom app.db.models import Document,DocumentVersion,Job\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom app.storage.object_store import ObjectStore\nasync def main():\n async with AsyncSessionLocal() as db:\n  docs=await db.scalar(select(func.count()).select_from(Document).where(Document.workspace_id==UUID('${wid}')))\n  versions=await db.scalar(select(func.count()).select_from(DocumentVersion).join(Document,Document.id==DocumentVersion.document_id).where(Document.workspace_id==UUID('${wid}')))\n  jobs=await db.scalar(select(func.count()).select_from(Job).where(Job.workspace_id==UUID('${wid}')))\n store=ObjectStore(); prefix='documents/${wid}/'\n if store._use_local:\n  root=store._local_store.base_dir / prefix\n  objects=sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()) if root.exists() else []\n else:\n  objects=sorted(o.object_name for o in store.client.list_objects(store.bucket,prefix=prefix,recursive=True))\n print(json.dumps({'documents':docs,'versions':versions,'jobs':jobs,'objects':objects}))\n await async_engine.dispose()\nasyncio.run(main())`));
}
try {
  result.source_before = await fingerprint();
  const actor = JSON.parse(python(`import asyncio,json\nfrom uuid import UUID\nfrom app.db.models import User,WorkspaceUser\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom evaluation.upload_chat_e2e import _auth\nasync def main():\n async with AsyncSessionLocal() as db:\n  u=await db.get(User,UUID('${uid}')); m=await db.get(WorkspaceUser,(UUID('${wid}'),UUID('${uid}')))\n  assert u and u.full_name.startswith('Settings acceptance ') and u.email.startswith('settings-') and m\n  user={'id':str(u.id),'name':u.full_name,'email':u.email,'role':u.role_global}\n t=await _auth(UUID('${uid}'))\n print(json.dumps({'user':user,'token':t,'workspaceId':'${wid}'}))\n await async_engine.dispose()\nasyncio.run(main())`));
  token = actor.token;
  result.fixture = { user_id: uid, workspace_id: wid };
  result.before = snapshot();
  for (const ext of extensions) {
    const body = new FormData();
    body.set('workspace_id', wid);
    body.set('file', new Blob(['Labelled disabled video input boundary'], { type: 'video/mp4' }), `disabled-input.${ext}`);
    const response = await fetch('http://127.0.0.1:8000/api/v1/documents/upload', {
      method: 'POST', headers: { Authorization: `Bearer ${token}` }, body, signal: AbortSignal.timeout(20000),
    });
    await response.arrayBuffer();
    check(`forced_${ext}_http_415`, response.status === 415, { status: response.status });
  }
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900 });
  page.on('pageerror', error => result.errors.push(error.name));
  await page.evaluateOnNewDocument(actor => {
    if (!localStorage.getItem('ocr-ink-auth')) {
      localStorage.setItem('ocr_ink_language', 'en');
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: actor.user, accessToken: actor.token, refreshToken: null }));
      localStorage.setItem('accessToken', actor.token);
      localStorage.setItem('currentWorkspaceId', actor.workspaceId);
    }
  }, actor);
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    const local = ['http://127.0.0.1:5173', 'http://localhost:5173', 'http://127.0.0.1:8000', 'http://localhost:8000'].includes(url.origin);
    if (local && url.pathname === '/api/v1/documents/upload-url' && req.method() === 'POST') {
      const body = JSON.parse(req.postData() || '{}');
      result.url_controls.push({ url: body.url, source_type: body.source_type, workspace_id: url.searchParams.get('workspace_id') });
      void req.respond({ status: 503, headers: { 'Access-Control-Allow-Origin': 'http://127.0.0.1:5173', 'Access-Control-Allow-Credentials': 'true' },
        contentType: 'application/json', body: JSON.stringify({ detail: 'Labelled URL intent control: no upstream fetch or ingestion' }) });
    } else if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
      const row = { path: url.pathname, method: req.method() };
      if (url.pathname.includes('/documents')) result.upload_requests.push(row);
      else result.blocked_writes.push(row);
      void req.abort('blockedbyclient');
    } else if (local || ['blob:', 'data:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  await page.goto('http://127.0.0.1:5173/knowledge', { waitUntil: 'networkidle2', timeout: 45000 });
  for (const ext of extensions) {
    await page.waitForFunction(() => !document.querySelector('[class*="fixed"][class*="bottom-6"] p'));
    await page.click('button[title="Add material"]');
    await page.waitForSelector('input[type="file"][multiple]');
    const accept = await page.$eval('input[type="file"][multiple]', el => el.accept.split(',').map(x => x.trim().toLowerCase()));
    check(`picker_excludes_${ext}`, !accept.includes(`.${ext}`) && !accept.includes('video/*') && !accept.includes('*/*'));
    const previous = result.upload_requests.length;
    await page.$eval('input[type="file"][multiple]', (input, ext) => {
      const transfer = new DataTransfer();
      transfer.items.add(new File(['Labelled nonempty rejected input'], `disabled-input.${ext}`, { type: 'video/mp4' }));
      input.files = transfer.files;
      input.dispatchEvent(new Event('change', { bubbles: true }));
    }, ext);
    await page.waitForFunction(ext => document.body.innerText.includes(`disabled-input.${ext}:`), {}, ext);
    await new Promise(resolve => setTimeout(resolve, 200));
    check(`selection_${ext}_rejected_without_upload`, result.upload_requests.length === previous);
    check(`selection_${ext}_has_one_notice`, await page.$$eval('[class*="fixed"][class*="bottom-6"] p', els => els.length === 1));
  }
  await page.screenshot({ path: path.join(output, 'disabled_video.png') });
  for (const [locale, expected] of [['en', '1 Empty file(s) skipped (0 bytes)'], ['vi', '1 Tệp trống (0 bytes) đã bị bỏ qua']]) {
    await page.evaluate(locale => localStorage.setItem('ocr_ink_language', locale), locale);
    await page.reload({ waitUntil: 'networkidle2' });
    await page.evaluate(() => {
      const button = [...document.querySelectorAll('button')].find(el => ['Add material', 'Thêm học liệu'].includes(el.title));
      if (!button) throw new Error('Missing add-material command');
      button.click();
    });
    await page.waitForSelector('input[type="file"][multiple]');
    await page.$eval('input[type="file"][multiple]', input => {
      const transfer = new DataTransfer(); transfer.items.add(new File([], 'labelled-empty.pdf', { type: 'application/pdf' }));
      input.files = transfer.files; input.dispatchEvent(new Event('change', { bubbles: true }));
    });
    await page.waitForFunction(expected => [...document.querySelectorAll('[class*="fixed"][class*="bottom-6"] p')].some(el => el.textContent === expected), {}, expected);
    check(`empty_file_${locale}_one_localized_notice`, await page.$$eval('[class*="fixed"][class*="bottom-6"] p', els => els.length === 1));
    await page.screenshot({ path: path.join(output, `empty_${locale}.png`) });
  }
  result.url_scope = 'Actual browser submission intent, labelled intercepted HTTP 503. No external URL fetched, no transcript or upload-url backend success claimed.';
  await page.evaluate(() => localStorage.setItem('ocr_ink_language', 'en'));
  await page.reload({ waitUntil: 'networkidle2' });
  await page.click('button[title="Add material"]');
  await page.evaluate(() => [...document.querySelectorAll('button')].find(el => el.textContent.trim() === 'Web / YouTube link').click());
  const urlCases = [
    ['https://www.youtube.com/watch?v=fixture', 'youtube'],
    ['https://m.youtube.com/watch?v=fixture', 'youtube'],
    ['https://youtu.be/fixture', 'youtube'],
    ['https://evilyoutube.com/watch?v=fixture', 'web'],
    ['https://notyoutu.be/fixture', 'web'],
    ['https://youtube.com.example.org/watch?v=fixture', 'web'],
    ['https://example.org/lesson', 'web'],
    ['ftp://youtube.com/watch', null],
    ['file://youtube.com/watch', null],
    ['https://example.org/lesson.mp4', null],
  ];
  for (const [url, expected] of urlCases) {
    await page.waitForFunction(() => !document.querySelector('[class*="fixed"][class*="bottom-6"] p'));
    const textarea = await page.$('textarea');
    await textarea.click(); await page.keyboard.down('Control'); await page.keyboard.press('A'); await page.keyboard.up('Control');
    await page.keyboard.press('Backspace'); await textarea.type(url);
    const previous = result.url_controls.length;
    await page.evaluate(() => [...document.querySelectorAll('button')].find(el => el.textContent.trim() === 'Add to library').click());
    await page.waitForSelector('[class*="fixed"][class*="bottom-6"] p');
    await page.waitForFunction(() => ![...document.querySelectorAll('button')].find(el => el.textContent.trim() === 'Add to library').disabled);
    const rows = result.url_controls.slice(previous);
    check(`url_intent_${url}`, expected === null ? rows.length === 0 : rows.length === 1
      && rows[0].url === url && rows[0].source_type === expected && rows[0].workspace_id === wid);
  }
  await page.screenshot({ path: path.join(output, 'source_url_intent.png') });
  result.after = snapshot();
  check('rejections_create_no_document_version_job_or_object', JSON.stringify(result.before) === JSON.stringify(result.after));
  check('browser_no_mutation_attempts', !result.upload_requests.length && !result.blocked_writes.length);
} catch (error) {
  result.error_type = error.name;
  result.error_message = String(error.message).replaceAll(token || 'unavailable-secret-placeholder', '[redacted]').slice(0, 300);
} finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint().catch(() => null);
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && !result.upload_requests.length
    && result.source_before === result.source_after && result.checks.length === 50 && result.checks.every(row => row.passed);
  await writeFile(path.join(output, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
}
console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error_type: result.error_type }));
process.exitCode = result.passed ? 0 : 1;
