// Read-only serving UI inspection in the exact user-confirmed huhuhu workspace.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { unified } from 'unified';
import remarkParse from 'remark-parse';
import { toString } from 'mdast-util-to-string';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const workspace = '322ee8a9-ddc2-445d-9f71-af0b9f91829b';
const prepare = JSON.parse(await readFile(path.join(root, 'server/evaluation/results/huhuhu-workspace-prepare-20261116-v1.json'), 'utf8'));
const receiptName = process.argv[2] || 'huhuhu-workspace-live-20261116-v1.json';
assert.match(receiptName, /^(?:huhuhu-workspace-live|actor-vision-live|scoped-context-serving)-\d{8}-v\d+\.json$/);
const expectedCase = process.argv[3] || 'supported';
assert.ok(['supported', 'table', 'team', 'vision', 'context', 'files'].includes(expectedCase));
const selectedCaseName = process.argv[4];
const live = JSON.parse(await readFile(path.join(root, 'server/evaluation/results', receiptName), 'utf8'));
assert.equal(prepare.workspace_id, workspace);
assert.equal(live.workspace_id, workspace);
assert.equal(prepare.cleanup.soft_deleted_count, 92);
const output = path.join(root, 'fe/test-results', `huhuhu-workspace-${Date.now()}`);
const result = { workspace_id: workspace, expected_case: expectedCase, scope: 'Actual serving5173 and new huhuhu model answers; no response doubles, model requests, archive changes or source edits.', checks: [], screenshots: [], errors: [] };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); assert.ok(passed, name); };
const python = `import asyncio,json,logging
from sqlalchemy import select,func
from uuid import UUID,uuid4
from app.db.models import User,Workspace,RefreshToken,NotebookAssistantThread,NotebookAssistantTurn
from app.db.session import AsyncSessionLocal,async_engine
from app.core.security import create_token_pair
async def main():
 async with AsyncSessionLocal() as db:
  u=await db.scalar(select(User).where(func.lower(User.email)=='52300065@student.tdtu.edu.vn',User.is_active.is_(True)))
  w=await db.get(Workspace,UUID('${workspace}')); assert u and w and w.name=='huhuhu' and w.owner_id==u.id
  sid=uuid4(); pair,digest,expiry=create_token_pair(str(u.id),u.role_global,str(sid))
  db.add(RefreshToken(id=sid,user_id=u.id,token_hash=digest,expires_at=expiry,ip_address='127.0.0.1')); await db.commit()
  value={'session_id':str(sid),'access_token':pair.access_token,'refresh_token':pair.refresh_token,'expires_in':pair.expires_in,'user':{'id':str(u.id),'email':u.email,'name':u.full_name or '', 'role':'admin' if u.role_global=='ADMIN' else 'user','createdAt':u.created_at.isoformat()}}
  if ${expectedCase === 'files' ? 'True' : 'False'}:
   tid,turn_id,page=uuid4(),uuid4(),'draft-'+str(uuid4())
   db.add(NotebookAssistantThread(id=tid,owner_id=u.id,workspace_id=w.id,page_key=page,revision=1,reset_revision=0)); await db.flush()
   db.add(NotebookAssistantTurn(id=turn_id,user_message_id=uuid4(),thread_id=tid,revision=1,idempotency_hash=str(uuid4()),request_hash=str(uuid4()),question='Export fixture',answer='# QA file export\\n\\nExplicit serving test fixture, not a model answer.\\n\\n| Item | Count |\\n|---|---|\\n| QA | 150 |',page_hash='f'*64,evidence_json={},model='fixture',provider='fixture')); await db.commit()
   value['file_notebook']={'thread_id':str(tid),'page_key':page,'source_id':str(turn_id)}
 await async_engine.dispose(); return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`;
let browser, fixture, page;
try {
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  fixture = JSON.parse(execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', python], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 }));
  await mkdir(output, { recursive: true });
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage();
  let modelPosts = 0, webRequests = 0;
  const agentMemoryTargets = [];
  const recallResponses = [];
  page.on('response', response => { if (/\/agents\/memory\/(agent|group)\/[^/]+\/recall\?/.test(response.url())) recallResponses.push({ scope: new URL(response.url()).pathname, status: response.status() }); });
  page.on('pageerror', error => result.errors.push(error.message));
  page.on('request', request => {
    const pathname = new URL(request.url()).pathname;
    if (/^\/api\/v1\/agents\/memory\/agent\/[^/]+$/.test(pathname) && request.method() === 'GET') agentMemoryTargets.push(pathname.split('/').at(-1));
    if ((pathname === '/api/v1/chat/stream' || /\/notebook-assistant\/[^/]+\/stream$/.test(pathname)) && request.method() === 'POST') modelPosts++;
    if (pathname.startsWith('/api/v1/chat/research')) webRequests++;
  });
  await page.goto('http://localhost:5173', { waitUntil: 'networkidle2' });
  await page.evaluate(({ session, workspace }) => {
    localStorage.setItem('accessToken', session.access_token);
    localStorage.setItem('refreshToken', session.refresh_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: session.user, accessToken: session.access_token, refreshToken: session.refresh_token, accessTokenExpiresAt: new Date(Date.now() + session.expires_in * 1000).toISOString() }));
    localStorage.setItem('currentWorkspaceId', workspace);
    localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
  }, { session: fixture, workspace });
  if (expectedCase === 'files') {
    result.scope = 'Serving5173/backend8000 native exports in huhuhu. Existing real Chat/Agent/group replies plus one explicit disposable Notebook storage fixture; zero model POSTs, not AI-quality acceptance.';
    const downloads = path.join(output, 'documents'); await mkdir(downloads, { recursive: true });
    const cdp = await page.createCDPSession(); await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: downloads });
    for (const surface of ['chat', 'agent', 'group', 'notebook']) {
      const turn = surface === 'notebook' ? fixture.file_notebook : live.cases.find(item => item.surface === surface && item.expected === 'supported' && item.message_id);
      assert.ok(turn, `${surface} source required`);
      const source = surface === 'notebook' ? { source_kind: 'notebook', source_id: turn.source_id, page_key: turn.page_key }
        : { source_kind: 'chat', source_id: turn.message_id, conversation_id: turn.conversation_id };
      if (surface !== 'notebook') {
        const route = `http://localhost:5173/chat?workspace_id=${workspace}&conversation_id=${turn.conversation_id}`
          + (surface === 'agent' ? `&agent_id=${live.agents[0].id}&agent_revision=${live.agents[0].current_revision}` : '');
        await page.setViewport({ width: 1440, height: 960 }); await page.goto(route, { waitUntil: 'networkidle2' });
        await page.waitForSelector('[data-document-export]');
        check(`${surface}_serving_saved_answer_has_export_action`, Boolean(await page.$('[data-document-export]')));
        await page.click('[data-document-export]'); await page.waitForSelector('[data-document-format=docx]');
        check(`${surface}_serving_menu_has_seven_formats`, (await page.$$('[data-document-format]')).length === 7);
        await page.screenshot({ path: path.join(output, `${surface}-export-desktop.png`) }); result.screenshots.push(`${surface}-export-desktop.png`);
        await page.keyboard.press('Escape');
        await page.waitForSelector('[role=menu]', { hidden: true });
        await page.setViewport({ width: 320, height: 844 }); await new Promise(resolve => setTimeout(resolve, 300));
        await page.click('[data-document-export]'); await page.waitForSelector('[data-document-format=pdf]');
        check(`${surface}_serving_menu_fits_320`, await page.$eval('[role=menu]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; }));
        await page.screenshot({ path: path.join(output, `${surface}-export-mobile.png`) }); result.screenshots.push(`${surface}-export-mobile.png`);
        await page.keyboard.press('Escape');
      }
      for (const format of ['md', 'txt', 'csv', 'docx', 'xlsx', 'pdf', 'pptx']) {
        const headers = { Authorization: `Bearer ${fixture.access_token}`, 'Content-Type': 'application/json' };
        const created = await fetch('http://localhost:8000/api/v1/study/files', { method: 'POST', headers, body: JSON.stringify({ workspace_id: workspace, format, ...source }) });
        assert.equal(created.status, 201, `${surface}/${format}: ${await created.clone().text()}`);
        const receipt = await created.json();
        const prepared = await fetch(`http://localhost:8000/api/v1/study/artifacts/${receipt.artifact_id}/export`, { method: 'POST', headers });
        assert.equal(prepared.status, 202); assert.equal((await prepared.json()).download_ready, true);
        const downloaded = await fetch(`http://localhost:8000${receipt.download_path}`, { headers });
        assert.equal(downloaded.status, 200, `${surface}/${format}: ${await downloaded.clone().text()}`);
        const data = Buffer.from(await downloaded.arrayBuffer());
        assert.ok(data.length > 0 && downloaded.headers.get('cache-control') === 'no-store');
        if (['docx', 'xlsx', 'pptx'].includes(format)) assert.equal(data.subarray(0, 2).toString(), 'PK');
        if (format === 'pdf') assert.equal(data.subarray(0, 4).toString(), '%PDF');
        await writeFile(path.join(downloads, `${surface}.${format}`), data);
        check(`${surface}_${format}_native_create_prepare_download`, true);
      }
    }
    check('files_no_model_or_web_requests', modelPosts === 0 && webRequests === 0);
  }
  if (expectedCase === 'context') {
    result.scope = 'Actual serving5173 memory controls and Notebook local raster preview, no API doubles or model POST; not model-quality acceptance.';
    await page.setViewport({ width: 1440, height: 960 });
    await page.goto(`http://localhost:5173/agents/${live.qa_agents[0].id}?workspace_id=${workspace}&tab=memory`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-memory=agent] [data-memory-merge]');
    check('serving_memory_merge_control_requires_selection', await page.$eval('[data-memory-merge]', el => el.disabled));
    check('serving_memory_uses_new_qa_agent_scope', agentMemoryTargets.at(-1) === live.qa_agents[0].id);
    check('profile_views_are_compact_header_icons', await page.$eval('[data-agent-profile-panel]', el => el.querySelectorAll('header [data-agent-profile-tab]').length === 3 && !el.querySelector('.agent-profile-tabs')));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      check(`serving_agent_profile_fits_${width}`, await page.$eval('[data-agent-profile-panel]', el => { const r = el.getBoundingClientRect(); return r.width > 250 && r.left >= 0 && r.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1; }));
      const name = `agent-profile-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
    }
    await page.setViewport({ width: 1440, height: 960 });
    await page.goto(`http://localhost:5173/agents/${prepare.agents[0].id}?workspace_id=${workspace}`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-chat-context=agent] [data-agent-profile-open]');
    check('serving_existing_agent_resumes_direct_room', new URL(page.url()).pathname === '/chat' && Boolean(new URL(page.url()).searchParams.get('conversation_id')));
    check('serving_agent_header_has_no_chat_or_scattered_profile_controls', await page.$eval('[data-chat-header-right]', el => el.querySelectorAll('[data-agent-profile-open]').length === 1 && !el.querySelector('[data-agent-configure], [data-agent-history-open], [data-chat-memory], [data-agent-detail-tab]')));
    await page.locator('[data-agent-profile-open]').click(); await page.waitForSelector('[data-agent-profile-panel]');
    for (const view of ['configure', 'memory', 'history']) {
      await page.locator(`[data-agent-profile-tab=${view}]`).click();
      await page.waitForSelector(`[data-agent-profile-view=${view}]`);
      check(`serving_profile_view_${view}_keeps_current_chat`, new URL(page.url()).pathname === '/chat' && (await page.$$('[data-chat-details]')).length === 1);
      if (view === 'configure') {
        await page.waitForSelector('[data-agent-name]');
        check('serving_continuous_configuration_without_subtitle_or_four_tabs', await page.$eval('[data-agent-profile-panel]', el => !el.querySelector('.agent-profile-heading p, [data-agent-setup-step]') && [...el.querySelectorAll('.agent-setup-pane')].length === 4 && [...el.querySelectorAll('.agent-setup-pane')].every(pane => !pane.hidden)));
        check('serving_profile_pushes_chat_header_on_desktop', await page.evaluate(() => { const header = document.querySelector('.chat-session-toolbar').getBoundingClientRect(), panel = document.querySelector('[data-chat-details]').getBoundingClientRect(); return Math.abs(header.right - panel.left) < 2 && Math.abs(header.top - panel.top) < 2; }));
        for (const width of [1440, 390, 320]) {
          await page.setViewport({ width, height: 960 }); await new Promise(resolve => setTimeout(resolve, 250));
          check(`serving_continuous_configuration_fits_${width}`, await page.$eval('[data-agent-form]', el => el.scrollWidth <= el.clientWidth + 1));
          const name = `agent-continuous-config-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
        }
        await page.setViewport({ width: 1440, height: 960 });
      }
      if (view === 'memory') {
        await page.waitForSelector('[data-agent-memory-auto]');
        await page.waitForFunction(() => { const el = document.querySelector('[data-agent-memory-recall]'); return el && !el.querySelector('[role=status]') && !el.querySelector('[role=alert]'); });
        check('serving_agent_conversation_recall_is_visible_without_personal_memory', await page.$eval('[data-agent-memory-recall]', el => el.textContent.includes('Gợi nhớ theo hội thoại')) && !await page.$('[data-memory-scope=personal]'));
      }
    }
    check('serving_recall_endpoint_uses_current_agent_and_returns_success', recallResponses.length > 0 && recallResponses.every(item => item.status === 200) && recallResponses.some(item => item.scope.includes(prepare.agents[0].id)));
    await page.goto(`http://localhost:5173/notebook?workspace_id=${workspace}`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-new-note]'); await page.locator('[data-new-note]').click();
    await page.locator('[data-note-assistant-toggle]').click();
    await page.waitForSelector('[data-note-image-input]');
    await page.waitForFunction(() => !document.querySelector('[data-note-image-add]')?.disabled);
    const input = await page.$('[data-note-image-input]');
    await input.uploadFile(path.join(root, 'fe/test-results/notebook-assistant-2026-11-21T12-41-16.274Z/synthetic-white-pixel.png'));
    await page.waitForSelector('[data-note-image-preview]');
    await page.waitForFunction(() => document.querySelector('[data-note-image-preview]')?.naturalWidth > 0);
    check('serving_notebook_upload_previews_actual_raster', true);
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      check(`serving_notebook_media_fits_${width}`, await page.$eval('[data-note-companion]', el => {
        const rect = el.getBoundingClientRect(); return rect.width > 0 && rect.left >= 0 && rect.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1;
      }));
      const name = `notebook-media-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
    }
    await page.locator('[data-note-companion] [aria-label="Bỏ ảnh"]').click();
    await page.waitForSelector('[data-note-image-preview]', { hidden: true });
    check('serving_notebook_remove_image_without_model_call', true);
  }
  for (const surface of ['context', 'files'].includes(expectedCase) ? [] : expectedCase === 'team' ? ['group'] : expectedCase === 'vision' ? ['agent', 'group'] : ['chat', 'agent', 'group']) {
    const turn = live.cases.find(item => item.surface === surface && item.expected === expectedCase
      && (!selectedCaseName || item.name === selectedCaseName));
    assert.ok(turn?.message_id, `Completed ${surface} turn required`);
    let route = `http://localhost:5173/chat?workspace_id=${workspace}&conversation_id=${turn.conversation_id}`;
    const selectedAgent = expectedCase === 'vision' ? live.vision_agents[0] : live.agents[0];
    if (surface === 'agent') route += `&agent_id=${selectedAgent.id}&agent_revision=${selectedAgent.current_revision}`;
    await page.setViewport({ width: 1440, height: 960 });
    await page.goto(route, { waitUntil: 'networkidle2' });
    await page.waitForSelector(`[data-chat-context=${surface}]`, { timeout: 60000 });
    await page.waitForSelector('[data-chat-messages]');
    const answerText = toString(unified().use(remarkParse).parse(turn.answer));
    // UI citation chips render their number without Markdown brackets. Normalize
    // only markers backed by this saved answer's public citation metadata.
    const renderedAnswer = (turn.metadata?.agent_citations || []).reduce((text, citation) =>
      Number.isInteger(citation.display_index) ? text.replaceAll(`[${citation.display_index}]`, String(citation.display_index)) : text,
      answerText);
    const visibleParts = expectedCase === 'table'
      ? ['sepal_length_cm', '5.1', '3.5', '1.4', '0.2', 'Iris-setosa']
      : [renderedAnswer.replace(/\s+/g, ' ').slice(0, 35)];
    await page.waitForFunction(parts => {
      const text = document.querySelector('[data-chat-messages]')?.textContent.replace(/\s+/g, ' ') || '';
      return parts.every(part => text.includes(part));
    }, {}, visibleParts);
    check(`${surface}_opens_current_huhuhu_answer`, new URL(page.url()).searchParams.get('workspace_id') === workspace);
    check(`${surface}_no_old_modes_or_source_info_icon`, await page.$eval('[data-chat-messages]', el => !el.textContent.includes('Kiến thức AI bổ sung') && !el.querySelector('[aria-label="Thông tin nguồn"]')));
    check(`${surface}_memory_header_scope`, surface === 'group'
      ? await page.$('[data-chat-group]') !== null && await page.$('[data-memory-scope=personal]') === null
      : await page.$(`[data-memory-scope=${surface === 'chat' ? 'personal' : 'agent'}]`) !== null);
    if (expectedCase === 'vision') {
      if (surface === 'agent') {
        check('agent_vision_saved_pixels_and_observed_answer_visible', await page.$eval('[data-chat-messages]', el =>
          Boolean(el.querySelector('img')) && el.textContent.includes('QA 42') && el.textContent.includes('xanh lá cây')
          && Boolean(el.querySelector('button[aria-label^="Nguồn "]'))));
      }
      await page.click('[data-chat-add-toggle]');
      await page.waitForFunction(() => document.querySelector('[data-chat-image-input]')?.disabled === false);
      check(`${surface}_vision_adapter_enabled_in_composer`, await page.$eval('[data-chat-image-input]', el => !el.disabled));
      check(`${surface}_image_generation_remains_disabled`, await page.$eval('[data-chat-image-generation]', el => el.disabled));
      const menuImage = `${surface}-vision-menu.png`;
      await page.screenshot({ path: path.join(output, menuImage) }); result.screenshots.push(menuImage);
      await page.click('[data-chat-add-toggle]');
    }
    if (expectedCase === 'team') {
      const peers = (turn.metadata.collaboration || []).filter(row => row.kind === 'response');
      check('team_has_real_public_peer_responses', peers.length > 0);
      for (const peer of peers) {
        await page.waitForSelector(`[data-agent-message="${peer.id}"]`);
        check(`peer_${peer.id}_speech_and_metrics_visible`, await page.$eval(`[data-agent-message="${peer.id}"]`, el =>
          el.textContent.length > 30 && /Tokens:/.test(el.textContent)));
      }
    }
    if ((turn.saved_chunk_citations || turn.metadata?.agent_citations || []).length) {
      await page.waitForSelector('[data-chat-messages] button[aria-label^="Nguồn "]');
      await page.click('[data-chat-messages] button[aria-label^="Nguồn "]');
      await page.waitForSelector('[data-reader-pane] [role=tab][aria-selected=true]');
      check(`${surface}_citation_opens_source_reader`, await page.$('[data-reader-load-error]') === null);
      await page.click('[data-reader-pane] [aria-label="Đóng trình đọc"]');
      await page.waitForSelector('[data-reader-pane]', { hidden: true });
    }
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      check(`${surface}_fits_${width}`, await page.evaluate(() => {
        const messages = document.querySelector('[data-chat-messages]');
        return document.documentElement.scrollWidth <= innerWidth && messages?.clientWidth > 0
          && messages.scrollWidth <= messages.clientWidth + 1;
      }));
      const name = `${surface}-${width}.png`;
      await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
    }
    await page.reload({ waitUntil: 'networkidle2' });
    await page.waitForSelector(`[data-chat-context=${surface}]`);
    check(`${surface}_f5_keeps_room_and_auth`, new URL(page.url()).searchParams.get('conversation_id') === turn.conversation_id);
  }
  const listed = await page.evaluate(async workspace => {
    const response = await fetch(`/api/v1/chat/workspaces/${workspace}/conversations?limit=100&offset=0`, { headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` } });
    if (!response.ok) throw new Error(`Conversation listing HTTP${response.status}`);
    return response.json();
  }, workspace);
  const rooms = Array.isArray(listed) ? listed : listed.items || listed.conversations || [];
  check('old_soft_deleted_room_ids_not_in_visible_listing', rooms.length > 0 && rooms.every(item => !prepare.cleanup.old_conversation_ids.includes(item.id)));
  check('inspection_does_not_resubmit_model', modelPosts === 0);
  check('no_automatic_web_request', webRequests === 0);
  check('no_browser_page_errors', result.errors.length === 0);
} catch (error) {
  result.error = error.stack; process.exitCode = 1;
  if (page) {
    try {
      await mkdir(output, { recursive: true });
      await page.screenshot({ path: path.join(output, 'failure.png') });
      result.screenshots.push('failure.png');
      result.rendered_diagnostic = await page.evaluate(() => ({
        context: document.querySelector('[data-chat-context]')?.getAttribute('data-chat-context'),
        messages: document.querySelector('[data-chat-messages]')?.textContent.slice(0, 600),
      }));
    } catch { /* Preserve the original assertion failure if the page has closed. */ }
  }
} finally {
  if (browser) await browser.close();
  if (fixture) {
    const cleanup = `import asyncio\nfrom uuid import UUID\nfrom datetime import datetime,timezone\nfrom sqlalchemy import update,delete\nfrom app.db.models import RefreshToken,NotebookAssistantThread,StudyArtifact\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  ${fixture.file_notebook ? `await db.execute(delete(StudyArtifact).where(StudyArtifact.created_by==UUID('${fixture.user.id}'),StudyArtifact.workspace_id==UUID('${workspace}'),StudyArtifact.meta_json['binding']['notebook_thread_id'].astext=='${fixture.file_notebook.thread_id}')); await db.execute(delete(NotebookAssistantThread).where(NotebookAssistantThread.id==UUID('${fixture.file_notebook.thread_id}')));` : ''}\n  await db.execute(update(RefreshToken).where(RefreshToken.id==UUID('${fixture.session_id}')).values(revoked_at=datetime.now(timezone.utc))); await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`;
    try {
      execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', cleanup], { cwd: root, stdio: 'pipe' });
      result.evaluation_session_revoked = true;
    } catch { result.error ||= 'Session revocation failed'; process.exitCode = 1; }
  }
  await mkdir(output, { recursive: true });
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify({ output, checks: result.checks.length, passed: !result.error && result.checks.every(item => item.passed), error: result.error }));
}
