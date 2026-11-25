// Explicit live Chat smoke in the user-confirmed workspace. No API/model doubles.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const workspace = '322ee8a9-ddc2-445d-9f71-af0b9f91829b';
const documentId = '6572b09d-7672-43d1-805f-4da139164479';
const model = 'gemini-3.1-flash-lite';
const output = path.join(root, 'fe/test-results', `chat-file-live-${Date.now()}`);
await mkdir(output, { recursive: true });
const result = { started_at: new Date().toISOString(), workspace_id: workspace, document_id: documentId, model,
  scope: 'Three explicit real Chat UI prompts in huhuhu, actual selected owner model/source, native DOCX download. Functional smoke, not scientific parity.',
  checks: [], turns: [], screenshots: [], browser_errors: [], model_requests: [], web_requests: 0 };
const py = code => execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', code], { cwd: root, encoding: 'utf8', maxBuffer: 4 * 1024 * 1024 });
const check = (name, passed, observed) => { result.checks.push({ name, passed: Boolean(passed), observed }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); };
const save = () => writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
let session, browser, page, running = false;
const setup = `import asyncio,json,logging
from sqlalchemy import select,func
from uuid import UUID,uuid4
from app.db.models import User,Workspace,RefreshToken,Document,DocumentVersion,Chunk
from app.db.session import AsyncSessionLocal,async_engine
from app.core.security import create_token_pair
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 async with AsyncSessionLocal() as db:
  u=await db.scalar(select(User).where(func.lower(User.email)=='52300065@student.tdtu.edu.vn',User.is_active.is_(True)))
  w=await db.get(Workspace,UUID('${workspace}')); assert u and w and w.name=='huhuhu' and w.owner_id==u.id
  d=await db.get(Document,UUID('${documentId}')); assert d and d.workspace_id==w.id and d.status in ('READY','READY_ENRICHED','READY_BASIC')
  chunks=list(await db.scalars(select(Chunk.content).join(DocumentVersion).where(DocumentVersion.document_id==d.id).order_by(Chunk.chunk_index)))
  before=await protected_snapshot(db)
  sid=uuid4(); pair,digest,expiry=create_token_pair(str(u.id),u.role_global,str(sid))
  db.add(RefreshToken(id=sid,user_id=u.id,token_hash=digest,expires_at=expiry,ip_address='127.0.0.1')); await db.commit()
  value={'session_id':str(sid),'access_token':pair.access_token,'refresh_token':pair.refresh_token,'expires_in':pair.expires_in,'before':before,'source_excerpt':'\\n'.join(chunks)[:12000],'user':{'id':str(u.id),'email':u.email,'name':u.full_name or '', 'role':'admin' if u.role_global=='ADMIN' else 'user','createdAt':u.created_at.isoformat()}}
 await async_engine.dispose(); return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`;
async function api(method, endpoint, body) {
  const response = await fetch(`http://localhost:8000/api/v1${endpoint}`, {
    method, headers: { Authorization: `Bearer ${session.access_token}`, 'Content-Type': 'application/json' },
    ...(body ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(30000),
  });
  assert.ok(response.ok, `HTTP${response.status} ${endpoint}: ${await response.clone().text()}`);
  return response.json();
}
async function chooseControls() {
  await page.click('[data-chat-model-toggle]');
  await page.waitForSelector(`[data-chat-model-option="${model}"]`);
  assert.ok(!await page.$eval(`[data-chat-model-option="${model}"]`, el => el.disabled), 'Selected model is unavailable; do not silently switch');
  await page.click(`[data-chat-model-option="${model}"]`);
  await page.waitForSelector('[data-chat-model-popover]', { hidden: true });
  await page.click('[data-chat-sources]');
  await page.waitForSelector(`.chat-source-popover [data-source-id="${documentId}"]`);
  if (await page.$eval('.chat-source-popover .source-all', el => el.getAttribute('aria-pressed') === 'true')) await page.click('.chat-source-popover .source-all');
  await page.click(`.chat-source-popover [data-source-id="${documentId}"] input[type=checkbox]`);
  const selected = await page.$$eval('.chat-source-popover [data-source-id]', rows => rows.filter(row => row.querySelector('input')?.checked).map(row => row.dataset.sourceId));
  assert.deepEqual(selected, [documentId]);
  await page.keyboard.press('Escape'); await page.waitForSelector('.chat-source-popover', { hidden: true });
}
async function submit(name, question) {
  const entry = { name, question, started_at: new Date().toISOString() }; result.turns.push(entry); await save();
  await page.focus('[data-chat-input]');
  await page.keyboard.type(question, { delay: 1 });
  await page.waitForFunction(() => !document.querySelector('[data-chat-send]')?.disabled, { timeout: 15000 });
  const captureIndex = await page.evaluate(() => window.__qaChatWires.length);
  const pendingResponse = page.waitForResponse(response => new URL(response.url()).pathname === '/api/v1/chat/stream' && response.request().method() === 'POST', { timeout: 30000 });
  await page.click('[data-chat-send]'); running = true;
  const response = await pendingResponse;
  try {
    await page.waitForFunction(index => window.__qaChatWires[index]?.done, { timeout: 240000 }, captureIndex);
    const capture = await page.evaluate(index => window.__qaChatWires[index], captureIndex);
    const wire = capture.wire;
    entry.transport_error = capture.error;
    await writeFile(path.join(output, `${name}.sse.txt`), wire);
    entry.events = wire.split(/\r?\n\r?\n/).map(frame => {
      const event = frame.match(/^event:\s*(.+)$/m)?.[1]; const data = frame.match(/^data:\s*(.+)$/m)?.[1];
      if (!event || !data) return null; try { return { event, data: JSON.parse(data) }; } catch { return { event, data }; }
    }).filter(Boolean);
    assert.ok(!capture.error, capture.error);
    assert.equal(response.status(), 200);
    const errors = entry.events.filter(event => ['error', 'failed'].includes(event.event));
    entry.errors = errors; assert.equal(errors.length, 0, JSON.stringify(errors));
    assert.ok(entry.events.some(event => event.event === 'done'), 'SSE must reach done');
    await page.waitForFunction(() => document.querySelector('[data-chat-send]')?.getAttribute('aria-label') !== 'Dừng tạo', { timeout: 30000 });
    running = false;
    const history = await api('GET', `/chat/conversations/${result.conversation_id}/messages?include_citations=true`);
    const messages = Array.isArray(history) ? history : history.items || history.messages || [];
    entry.message = messages.filter(message => message.role === 'assistant').at(-1);
    entry.message_counts = { user: messages.filter(message => message.role === 'user').length, assistant: messages.filter(message => message.role === 'assistant').length };
    assert.ok(entry.message?.id && entry.message.content.trim());
    const request = result.model_requests.at(-1);
    check(`${name}_request_keeps_model_and_exact_source`, request?.model === model && JSON.stringify(request.document_ids) === JSON.stringify([documentId]) && !request.agent_id);
    check(`${name}_sse_saved_done_and_one_response`, entry.events.some(event => event.event === 'saved') && entry.message_counts.user === result.turns.length && entry.message_counts.assistant === result.turns.length);
    entry.completed_at = new Date().toISOString();
    await save(); return entry.message;
  } finally { await save(); }
}
function citations(message) { return [...(message.citations || []), ...(message.message_metadata?.agent_citations || [])]; }
try {
  session = JSON.parse(py(setup));
  result.protected_before = session.before; result.source_excerpt = session.source_excerpt;
  assert.ok(/150/.test(session.source_excerpt) && /50/.test(session.source_excerpt), 'Preselected source must contain the expected facts');
  const resume = process.argv[2];
  if (resume) assert.match(resume, /^[a-f0-9-]{36}$/);
  const room = resume ? { id: resume } : await api('POST', `/chat/workspaces/${workspace}/conversations`, { title: 'QA Chat · Tạo Word và ngữ cảnh · 22/11' });
  if (resume) {
    const old = await api('GET', `/chat/conversations/${resume}/messages`);
    assert.equal((old.items || old.messages || old).length, 0, 'Resume only an empty QA room; do not replay prompts');
  }
  result.conversation_id = room.id; await save();
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage();
  // Passively tee the real stream: Chrome may evict an SSE body before response.text().
  await page.evaluateOnNewDocument(() => {
    const nativeFetch = window.fetch;
    window.__qaChatWires = [];
    window.fetch = async function (...args) {
      const response = await nativeFetch.apply(this, args);
      const input = args[0];
      const url = new URL(typeof input === 'string' ? input : input.url || String(input), location.href);
      if (url.pathname === '/api/v1/chat/stream' && response.body) {
        const capture = { status: response.status, wire: '', done: false };
        window.__qaChatWires.push(capture);
        const reader = response.clone().body.getReader();
        const decoder = new TextDecoder();
        void (async () => {
          try {
            while (true) {
              const { value, done } = await reader.read();
              if (done) break;
              capture.wire += decoder.decode(value, { stream: true });
              if (capture.wire.length > 2 * 1024 * 1024) throw new Error('QA SSE capture exceeds 2MiB');
            }
            capture.wire += decoder.decode();
          } catch (error) { capture.error = String(error); }
          finally { capture.done = true; reader.releaseLock(); }
        })();
      }
      return response;
    };
  });
  const downloadFolder = path.join(output, 'downloads'); await mkdir(downloadFolder, { recursive: true });
  const cdp = await page.createCDPSession(); await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: downloadFolder });
  page.on('pageerror', error => result.browser_errors.push(error.message));
  page.on('request', request => {
    const route = new URL(request.url()).pathname;
    if (route === '/api/v1/chat/stream' && request.method() === 'POST') result.model_requests.push(JSON.parse(request.postData()));
    if (route.startsWith('/api/v1/chat/research')) result.web_requests++;
  });
  await page.goto('http://localhost:5173', { waitUntil: 'networkidle2' });
  await page.evaluate(({ session, workspace }) => {
    localStorage.setItem('accessToken', session.access_token); localStorage.setItem('refreshToken', session.refresh_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: session.user, accessToken: session.access_token, refreshToken: session.refresh_token, accessTokenExpiresAt: new Date(Date.now() + session.expires_in * 1000).toISOString() }));
    localStorage.setItem('currentWorkspaceId', workspace); localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
  }, { session: { access_token: session.access_token, refresh_token: session.refresh_token, user: session.user, expires_in: session.expires_in }, workspace });
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(`http://localhost:5173/chat?workspace_id=${workspace}&conversation_id=${room.id}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-chat-context=chat]'); await page.waitForSelector('[data-chat-input]');
  await chooseControls();
  const first = await submit('source-answer', 'Theo học liệu 04_iris_metadata.json đã chọn, Iris có bao nhiêu mẫu, bao nhiêu lớp và mỗi lớp bao nhiêu mẫu? Trả lời ngắn, trích dẫn đúng nguồn.');
  check('source_answer_has_correct_150_3_50', /\b150\b/.test(first.content) && /\b3\b|ba lớp/i.test(first.content) && /\b50\b/.test(first.content));
  check('source_answer_cites_only_selected_document', citations(first).length > 0 && citations(first).every(item => (item.document_id || item.documentId) === documentId));
  const second = await submit('create-word', 'Hãy tạo file Word (.docx) về những thông tin Iris vừa xác nhận: tiêu đề, một bảng tổng hợp số mẫu, số lớp, số mẫu mỗi lớp, và 3 bước kiểm nguồn. Không đoán thêm dữ liệu. Kèm tệp tải xuống.');
  const files = second.message_metadata?.document_files || [];
  check('chat_creates_docx_on_current_user_request', files.length === 1 && files[0].format === 'docx', { files, error: second.message_metadata?.document_file_error });
  assert.ok(files[0]?.artifact_id, 'Live Chat did not publish a file receipt');
  await page.waitForSelector(`[data-agent-file="${files[0].artifact_id}"]`);
  await page.click(`[data-agent-file="${files[0].artifact_id}"]`);
  let names = [];
  for (let i = 0; i < 200; i++) { names = (await readdir(downloadFolder)).filter(name => name.endsWith('.docx')); if (names.length) break; await new Promise(resolve => setTimeout(resolve, 100)); }
  assert.equal(names.length, 1, 'Browser must download the newly generated DOCX');
  const bytes = await readFile(path.join(downloadFolder, names[0]));
  const inspect = `import io,sys,json\nfrom docx import Document\nd=Document(io.BytesIO(sys.stdin.buffer.read()))\ntext='\\n'.join([p.text for p in d.paragraphs]+[c.text for t in d.tables for r in t.rows for c in r.cells])\nprint(json.dumps({'text':text,'tables':len(d.tables),'paragraphs':len(d.paragraphs),'headings':[p.text for p in d.paragraphs if p.style.name.startswith('Heading')],'numbered_steps':[p.text for p in d.paragraphs if p.style.name.startswith('List Number')]}))`;
  result.document = JSON.parse(execFileSync('docker', ['exec', '-i', 'thedocai-backend', 'python', '-c', inspect], { input: bytes, maxBuffer: 1024 * 1024 }).toString());
  result.document.filename = names[0]; result.document.sha256 = createHash('sha256').update(bytes).digest('hex');
  check('downloaded_docx_reopens_with_table_and_correct_data', result.document.tables >= 1 && /\b150\b/.test(result.document.text) && /\b50\b/.test(result.document.text));
  check('downloaded_docx_has_visible_title', result.document.headings.length > 0);
  check('downloaded_docx_has_three_source_check_steps', result.document.numbered_steps.length === 3 ||
    (result.document.text.match(/(?:^|\n)(?:\*\*)?(?:Bước\s+|[1-3][.)]\s)/gi) || []).length === 3,
    { numbered_steps: result.document.numbered_steps });
  await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector(`[data-agent-file="${files[0].artifact_id}"]`);
  check('f5_keeps_file_and_does_not_resubmit', result.model_requests.length === 2 && new URL(page.url()).searchParams.get('conversation_id') === room.id);
  await chooseControls();
  const third = await submit('followup-context', 'Không đọc tài liệu khác: con số 50 ở trên là số mẫu của mỗi lớp hay tổng bộ dữ liệu? Trả lời một câu, giữ trích dẫn phù hợp.');
  check('followup_resolves_50_as_per_class', /\b50\b/.test(third.content) && /mỗi lớp|từng lớp|mỗi lớp/i.test(third.content));
  check('followup_citation_stays_in_selected_document', citations(third).length > 0 && citations(third).every(item => (item.document_id || item.documentId) === documentId));
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 }); await new Promise(resolve => setTimeout(resolve, 250));
    check(`live_chat_fits_${width}`, await page.$eval('[data-chat-messages]', el => document.documentElement.scrollWidth <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1));
    const name = `chat-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
  }
  check('exactly_three_user_submissions_no_automatic_web', result.model_requests.length === 3 && result.web_requests === 0);
  check('no_browser_errors', result.browser_errors.length === 0);
} catch (error) {
  result.error = error.stack; process.exitCode = 1;
  if (page) {
    if (running) {
      try { if (await page.$('[data-chat-send][aria-label="Dừng tạo"]')) await page.click('[data-chat-send][aria-label="Dừng tạo"]'); } catch { /* Keep the original failure. */ }
    }
    await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
    result.rendered_failure = await page.$eval('[data-chat-messages]', el => el.innerText).catch(() => null);
    result.composer_failure = await page.evaluate(() => ({ value: document.querySelector('[data-chat-input]')?.value,
      inputDisabled: document.querySelector('[data-chat-input]')?.disabled,
      sendDisabled: document.querySelector('[data-chat-send]')?.disabled,
      alerts: [...document.querySelectorAll('[role=alert]')].map(el => el.textContent),
      context: document.querySelector('[data-chat-context]')?.dataset.chatContext }));
  }
} finally {
  if (browser) await browser.close();
  if (session) {
    const cleanup = `import asyncio,json,logging\nfrom uuid import UUID\nfrom datetime import datetime,timezone\nfrom sqlalchemy import update\nfrom app.db.models import RefreshToken\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom evaluation.huhuhu_workspace_acceptance import protected_snapshot\nasync def main():\n async with AsyncSessionLocal() as db:\n  after=await protected_snapshot(db)\n  await db.execute(update(RefreshToken).where(RefreshToken.id==UUID('${session.session_id}')).values(revoked_at=datetime.now(timezone.utc))); await db.commit()\n await async_engine.dispose(); return after\nlogging.disable(logging.CRITICAL)\nprint(json.dumps(asyncio.run(main())))`;
    try { result.protected_after = JSON.parse(py(cleanup)); result.evaluation_session_revoked = true; check('documents_agents_skills_memory_unchanged', JSON.stringify(result.protected_before) === JSON.stringify(result.protected_after)); }
    catch (error) { result.cleanup_error = error.message; process.exitCode = 1; }
  }
  result.completed_at = new Date().toISOString(); await save();
  const passed = !result.error && !result.cleanup_error && result.checks.every(item => item.passed);
  if (!passed) process.exitCode = 1;
  console.log(JSON.stringify({ output, passed, checks: result.checks.length, live_requests: result.model_requests.length, error: result.error }));
}
