// Real browser + serving API/models + DB children + actual draft download. No API doubles.
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const label = process.argv[2];
if (!label || !/^[a-z0-9_-]+$/.test(label)) throw new Error('Unique receipt label required');
const priorLabel = process.argv[3]?.startsWith('--') ? undefined : process.argv[3];
const verifySkill = process.argv.includes('--skill-read');
const verifyWhiteboard = process.argv.includes('--whiteboard');
const verifyMemory = process.argv.includes('--reviewed-memory');
const verifyPersonal = process.argv.includes('--personal-memori');
if (priorLabel && !/^[a-z0-9_-]+$/.test(priorLabel)) throw new Error('Invalid prior receipt label');
const prior = priorLabel ? JSON.parse(await readFile(path.join(root, 'server/evaluation/results', `independent-agents-live-${priorLabel}.json`), 'utf8')) : null;
if (verifyWhiteboard && (!prior || verifySkill)) throw new Error('Whiteboard verification requires prior verified results and makes no new AI calls');
if (verifyMemory && (!prior || verifySkill || verifyWhiteboard)) throw new Error('Memory verification requires prior results, no other mutation mode and no new AI calls');
if (verifyPersonal && (prior || verifySkill || verifyWhiteboard || verifyMemory)) throw new Error('Personal Memori verification requires a fresh fixture and new live turns');
if (prior && (!['independent-agents:v2', 'independent-agents:v3'].includes(prior.runtime_version) || prior.turns.length !== 2 || !['direct_dispatch_starts_beta_not_coordinator', 'beta_own_session_and_history_survive_next_turn', 'history_question_did_not_create_another_file'].every(name => prior.checks.some(c => c.name === name && c.passed)))) throw new Error('Prior core results are not verified on a supported historical runtime');
const shots = path.join(root, 'docs/research/reference-repo-reviews/evidence/2026-11-11', `independent-${label}`);
const output = path.join(root, 'server/evaluation/results', `independent-agents-live-${label}.json`);
const result = { scope: 'Real static FE 5173 + HTTP/SSE + live provider + separate durable Agent runs + Markdown export/download. Service-issued test session, not Google consent, distributed/background autonomy or whole-product acceptance.', checks: [], turns: [], screenshots: [], errors: [], passed: false };
const check = (name, ok, detail) => { result.checks.push({ name, passed: Boolean(ok), ...(detail ? { detail } : {}) }); console.log(`${ok ? 'PASS' : 'FAIL'} ${name}`); if (!ok) throw new Error(name); };
const fixture = JSON.parse(execFileSync('docker', ['exec', '-e', 'PYTHONPATH=/app', 'thedocai-backend', 'python', 'evaluation/group_research_browser_fixture.py', ...(prior ? ['--workspace', prior.workspace_id] : [])], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 }));
result.workspace_id = fixture.workspace_id; result.runtime_version = fixture.runtime_version;
const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const page = await browser.newPage(); await page.setViewport({ width: 1440, height: 960 });
await page.evaluateOnNewDocument(() => {
  window.__actorStreams = [];
  const native = window.fetch.bind(window);
  window.fetch = async (...args) => {
    const response = await native(...args);
    if (new URL(response.url).pathname === '/api/v1/chat/stream') {
      const item = { done: false, text: '', error: null }; window.__actorStreams.push(item);
      void response.clone().text().then(text => { item.text = text; }, error => { item.error = error.message; }).finally(() => { item.done = true; });
    }
    return response;
  };
});
page.on('pageerror', e => result.errors.push(e.message));
async function request(endpoint, body) {
  return page.evaluate(async ({ endpoint, body }) => {
    const response = await fetch('/api/v1' + endpoint, { method: body === undefined ? 'GET' : 'POST', headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}`, ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) }, ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
    const value = await response.json(); if (!response.ok) throw new Error(`HTTP ${response.status}: ${JSON.stringify(value).slice(0, 300)}`); return value;
  }, { endpoint, body });
}
async function shot(name) { await page.screenshot({ path: path.join(shots, name) }); result.screenshots.push(name); }
async function saveAgent(id) {
  const saved = page.waitForResponse(response => response.request().method() === 'PUT'
    && new URL(response.url()).pathname === `/api/v1/agents/${id}`, { timeout: 90000 });
  await page.click('[data-agent-save]');
  const response = await saved;
  check('agent_config_save_acknowledged_by_server', response.status() === 200);
  await page.waitForFunction(() => {
    const button = document.querySelector('[data-agent-save]');
    return button?.disabled && /Lưu Agent|Save Agent/.test(button.textContent);
  });
}
async function pickAgent(id) {
  await page.waitForSelector('[data-chat-agents]', { visible: true });
  await page.waitForFunction(() => { const button = document.querySelector('[data-chat-agents]'); return button && !button.disabled; });
  await page.locator('[data-chat-agents]').click();
  const selector = id ? `[data-agent-option="${id}"]` : '[data-agent-default]';
  await page.waitForFunction(selector => { const button = document.querySelector(selector); return button && !button.disabled; }, {}, selector);
  await page.locator(selector).click();
  if (id) await page.waitForSelector(`[data-selected-agent] [data-agent-avatar="${id}"]`);
  else await page.waitForSelector('[data-selected-agent]', { hidden: true });
}
async function send(question) {
  if (/[\r\n]/.test(question)) throw new Error('Browser typing must not submit on embedded Enter');
  await page.click('[data-chat-input]'); await page.keyboard.down('Control'); await page.keyboard.press('A'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace'); await page.keyboard.type(question);
  await page.waitForFunction(() => document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Gửi tin nhắn' && !document.querySelector('[data-chat-send]')?.disabled);
  const index = await page.evaluate(() => window.__actorStreams.length);
  await page.click('[data-chat-send]');
  await page.waitForFunction(index => window.__actorStreams[index]?.done, { timeout: 240000 }, index);
  const stream = await page.evaluate(index => window.__actorStreams[index], index);
  check(`turn_${result.turns.length + 1}_saved_without_stream_error`, !stream.error && stream.text.includes('event: saved') && !stream.text.includes('event: error'), stream.text.includes('event: error') ? stream.text.slice(-900) : undefined);
  const messages = (await request(`/chat/conversations/${result.conversation_id}/messages?include_citations=true`)).items;
  const answer = messages.filter(m => m.role === 'assistant').at(-1);
  const turn = { message_id: answer.id, answer: answer.content, metadata: answer.metadata || answer.message_metadata };
  result.turns.push(turn);
  await page.waitForFunction(() => document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Gửi tin nhắn' && !document.querySelector('[data-chat-input]')?.disabled);
  return turn;
}
function runs(parentId) {
  const code = `import asyncio,json\nfrom uuid import UUID\nfrom sqlalchemy import select\nfrom app.db.models import AgentRun\nfrom app.db.session import AsyncSessionLocal\nasync def main():\n async with AsyncSessionLocal() as db:\n  parent=await db.get(AgentRun,UUID('${parentId}'))\n  assert str(parent.workspace_id)=='${fixture.workspace_id}'\n  ids=[UUID(v) for v in parent.state_json['actor_runs']]\n  children=list(await db.scalars(select(AgentRun).where(AgentRun.id.in_(ids))))\n  print(json.dumps({'parent':str(parent.id),'version':parent.workflow_version,'status':parent.status,'children':[{'id':str(r.id),'actor_id':r.state_json['actor_id'],'session_id':r.state_json['actor_session_id'],'status':r.status,'models':r.provenance_json.get('model_used',{}),'steps':r.state_json.get('usage',{}).get('steps')} for r in children]}))\nasyncio.run(main())`;
  return JSON.parse(execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 }));
}
async function revalidate() {
  result.prior_receipt = priorLabel;
  result.revalidated_runtime_version = prior.runtime_version;
  result.scope += verifySkill ? ' Revalidates prior live results, then makes one explicit live read_skill turn. No rewritten statuses.' : ' Read-only continuation: revalidates prior live-model results against actual messages, actor runs and file bytes; no new AI turns or rewritten statuses.';
  result.conversation_id = prior.conversation_id; result.agent_ids = prior.agent_ids;
  await page.goto(`http://localhost:5173/chat?workspace_id=${fixture.workspace_id}&conversation_id=${prior.conversation_id}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-chat-group]');
  const messages = (await request(`/chat/conversations/${prior.conversation_id}/messages?include_citations=true`)).items;
  for (const turn of prior.turns) {
    const saved = messages.find(m => m.id === turn.message_id);
    check(`persisted_turn_${result.turns.length + 1}_matches_prior_live_result`, saved?.content === turn.answer && (saved.metadata || saved.message_metadata).agent_run_id === turn.metadata.agent_run_id);
    result.turns.push({ message_id: saved.id, answer: saved.content, metadata: saved.metadata || saved.message_metadata });
  }
  const first = runs(result.turns[0].metadata.agent_run_id), second = runs(result.turns[1].metadata.agent_run_id);
  result.first_runs = first; result.second_runs = second;
  check('persisted_runs_confirm_distinct_independent_recipients', first.version === prior.runtime_version && first.children.length === 2 && new Set(first.children.map(c => c.session_id)).size === 2 && first.children.every(c => c.status === 'completed' && Object.keys(c.models).length > 0));
  check('persisted_direct_beta_identity_and_private_session_are_correct', second.status === 'completed' && second.children.length === 1 && second.children[0].actor_id === prior.agent_ids[1] && second.children[0].session_id === first.children.find(c => c.actor_id === prior.agent_ids[1]).session_id && result.turns[1].metadata.responding_agent.id === prior.agent_ids[1] && result.turns[1].answer.includes('ORCHID-4826'));
  await page.waitForSelector('[data-agent-reply] [data-agent-file]');
  await shot('01-live-group-discussion-file.png');
  await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-group]');
  check('service_session_and_saved_history_survive_f5', new URL(page.url()).pathname === '/chat');
  await page.click('[data-chat-group]'); await page.waitForSelector('[data-agent-files] [data-agent-file]');
  const artifact = prior.download.artifact_id;
  const download = page.waitForResponse(r => r.url().includes(`/study/artifacts/${artifact}/download`), { timeout: 90000 });
  await page.click(`[data-agent-files] [data-agent-file="${artifact}"]`);
  check('persisted_file_button_still_downloads_real_bytes', (await download).status() === 200);
  const content = await page.evaluate(async id => {
    const r = await fetch(`/api/v1/study/artifacts/${id}/download`, { headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` } });
    return { status: r.status, text: await r.text() };
  }, artifact);
  check('persisted_markdown_content_and_length_match', content.status === 200 && Buffer.byteLength(content.text) === prior.download.bytes && content.text.includes('ORCHID-4826') && content.text.includes('Write a Python loop'));
  result.download = { ...prior.download, sha256: createHash('sha256').update(content.text).digest('hex') };
  const files = await request(`/agents/conversations/${prior.conversation_id}/files?workspace_id=${fixture.workspace_id}`);
  check('revalidation_does_not_create_extra_files', files.total === 1 && files.items[0].id === artifact);
  await shot('02-live-group-profile-files.png');
  await page.click('[data-chat-panel=group] [aria-label="Đóng"]');
  await pickAgent(prior.agent_ids[1]);
  await page.waitForSelector('[data-selected-agent]');
  await page.reload({ waitUntil: 'networkidle2' });
  await page.waitForFunction(() => document.querySelector('[data-selected-agent]')?.textContent.includes('Beta independent'));
  check('selected_recipient_survives_f5_after_server_identity_revalidation', await page.$eval('[data-chat-model-toggle]', el => el.disabled));
  await pickAgent(null);
  await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-group]');
  check('clearing_recipient_is_not_undone_by_cached_selection', !await page.$('[data-selected-agent]'));
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: width === 1440 ? 960 : 844 });
    await page.goto(`http://localhost:5173/agents/${prior.agent_ids[0]}?workspace_id=${fixture.workspace_id}&tab=configure`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-appearance] img');
    check(`agent_configure_header_and_content_fit_${width}`, await page.$eval('[data-agent-detail]', el => {
      const r = el.getBoundingClientRect(); return el.querySelector('header').getBoundingClientRect().height === 52 && r.left >= -.5 && r.right <= innerWidth + .5 && el.scrollWidth <= el.clientWidth + 1;
    }) && !await page.$('[data-agent-new]'));
    await shot(`05-configure-${width}.png`);
  }
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(`http://localhost:5173/chat?workspace_id=${fixture.workspace_id}&conversation_id=${prior.conversation_id}&agent_group=1`, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('[data-group-overview]');
  await page.waitForSelector(`[data-agent-sidebar] a[href*="conversation_id=${prior.conversation_id}"]`);
  check('sidebar_group_cache_refreshes_to_actual_saved_group', Boolean(await page.$(`[data-agent-sidebar] a[href*="conversation_id=${prior.conversation_id}"]`)));
  if (verifySkill) {
    await pickAgent(prior.agent_ids[1]);
    await page.waitForFunction(() => document.querySelector('[data-selected-agent]')?.textContent.includes('Beta independent'));
    const third = await send('Beta, hãy thực hiện action read_skill với skill_id review trước. Sau khi đọc xong hãy nêu ngắn gọn một quy tắc của kỹ năng review. Không tạo tệp và không gọi Agent khác.');
    check('skill_request_is_admitted_to_requested_agent', Boolean(third.metadata?.agent_run_id) && third.metadata.responding_agent?.id === prior.agent_ids[1]);
    const code = `import asyncio,json\nfrom uuid import UUID\nfrom sqlalchemy import select\nfrom app.db.models import AgentRun\nfrom app.db.session import AsyncSessionLocal\nasync def main():\n async with AsyncSessionLocal() as db:\n  parent=await db.get(AgentRun,UUID('${third.metadata.agent_run_id}'))\n  assert str(parent.workspace_id)=='${fixture.workspace_id}'\n  children=list(await db.scalars(select(AgentRun).where(AgentRun.id.in_([UUID(v) for v in parent.state_json['actor_runs']]))))\n  actions=[]\n  for row in children:\n   for message in row.state_json.get('history',[]):\n    if message.get('role')!='assistant': continue\n    try: value=json.loads(message.get('content',''))\n    except ValueError: continue\n    if isinstance(value,dict) and value.get('action')=='read_skill': actions.append({'skill_id':value.get('skill_id'),'actor_id':row.state_json['actor_id'],'run_id':str(row.id)})\n  print(json.dumps(actions))\nasyncio.run(main())`;
    result.skill_reads = JSON.parse(execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 }));
    check('live_model_actually_called_read_skill_in_its_own_actor', result.skill_reads.some(action => action.skill_id === 'review' && action.actor_id === prior.agent_ids[1]));
    const after = await request(`/agents/conversations/${prior.conversation_id}/files?workspace_id=${fixture.workspace_id}`);
    check('reading_skill_did_not_grant_or_create_an_extra_file', after.total === files.total);
    await shot('06-live-skill-read.png');
  }
}
async function verifyReviewedMemory() {
  result.scope += ' Reviewed memory follow-up: real UI/HTTP manual creation, F5, scope isolation, deletion and metadata audit. No new model turn or model-generated proposal; those are separate tool/HTTP tests.';
  const pendingCleanup = [];
  const marker = `Synthetic reviewed memory ${label}`;
  const route = (kind, id) => `/agents/memory/${kind}/${id}?workspace_id=${fixture.workspace_id}`;
  async function add(kind, target, text) {
    await page.waitForFunction(() => document.querySelector('[data-memory-add]') && !document.querySelector('[data-memory-add]').disabled);
    await page.click('[data-memory-add]'); await page.waitForSelector('[data-memory-content]', { visible: true });
    await page.locator('[data-memory-content]').click(); await page.keyboard.type(text);
    check(`real_${kind}_memory_draft_matches_input`, await page.$eval('[data-memory-content]', (el, value) => el.value === value, text));
    await page.locator('[data-memory-save]').click();
    await page.waitForSelector('[data-memory-form]', { hidden: true });
    const rows = await request(route(kind, target) + `&query=${encodeURIComponent(marker)}`);
    const entry = rows.items.find(row => row.content === text);
    if (entry) pendingCleanup.push({ kind, target, id: entry.id });
    check(`real_${kind}_memory_created_via_ui`, entry?.status === 'approved' && entry.provenance.source === 'manual' && entry.revision === 1);
    return entry;
  }
  try {
    const alpha = prior.agent_ids[0], beta = prior.agent_ids[1];
    await page.setViewport({ width: 1440, height: 960 });
    await page.goto(`http://localhost:5173/agents/${alpha}?workspace_id=${fixture.workspace_id}&tab=memory`, { waitUntil: 'domcontentloaded' });
    await page.waitForSelector('[data-agent-memory=agent]');
    const entry = await add('agent', alpha, `${marker}: private Alpha only`);
    await page.reload({ waitUntil: 'domcontentloaded' }); await page.waitForSelector(`[data-memory-entry="${entry.id}"]`);
    check('real_memory_and_auth_survive_f5', new URL(page.url()).pathname === `/agents/${alpha}`);
    check('real_peer_and_group_do_not_receive_private_memory', (await request(route('agent', beta) + `&query=${encodeURIComponent(marker)}`)).total === 0 && (await request(route('group', prior.conversation_id) + `&query=${encodeURIComponent(marker)}`)).total === 0);
    await shot('08-private-memory-real-api.png');
    await page.goto(`http://localhost:5173/chat?workspace_id=${fixture.workspace_id}&conversation_id=${prior.conversation_id}&agent_group=1&group_memory=1&review_memory=synthetic-ui-review`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => document.querySelector('[data-agent-memory=group] [data-memory-status]')?.textContent.includes('Cần duyệt') && !new URLSearchParams(location.search).has('agent_group'));
    check('real_group_memory_review_deeplink_consumed_once', new URL(page.url()).searchParams.get('conversation_id') === prior.conversation_id);
    await page.click('[data-memory-status]'); await page.click('[data-memory-filter=approved]');
    const shared = await add('group', prior.conversation_id, `${marker}: explicitly shared context`);
    check('real_private_and_group_memory_have_distinct_targets', !(await request(route('agent', alpha) + `&query=${encodeURIComponent(marker)}`)).items.some(row => row.id === shared.id));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 900 });
      await page.waitForFunction(() => { const el = document.querySelector('[data-chat-panel=group]'); if (!el) return false; const r = el.getBoundingClientRect(); return r.left >= -.5 && r.right <= innerWidth + .5 && el.scrollWidth <= el.clientWidth + 1; });
      check(`real_group_memory_fits_${width}`, await page.$eval('[data-chat-panel=group] header', el => el.getBoundingClientRect().height === 52));
      await shot(`09-shared-memory-${width}.png`);
    }
    await page.click(`[data-memory-entry="${shared.id}"] [data-memory-delete]`); await page.waitForSelector('[data-memory-confirm-delete]'); await page.click('[data-memory-confirm-delete]');
    await page.waitForSelector(`[data-memory-entry="${shared.id}"]`, { hidden: true });
    check('real_memory_delete_ui_erases_saved_entry', (await request(route('group', prior.conversation_id) + `&query=${encodeURIComponent(marker)}`)).total === 0);
    const audit = await request(`/agents/memory/group/${prior.conversation_id}/${shared.id}/history?workspace_id=${fixture.workspace_id}`);
    check('real_memory_audit_keeps_metadata_only', audit.items.map(row => row.action).join(',') === 'create,delete' && !JSON.stringify(audit).includes(marker));
  } finally {
    result.memory_cleanup = [];
    for (const item of pendingCleanup) {
      const rows = await request(route(item.kind, item.target) + `&query=${encodeURIComponent(marker)}`);
      const row = rows.items.find(value => value.id === item.id);
      if (row) await request(`/agents/memory/${item.kind}/${item.target}/${row.id}/review?workspace_id=${fixture.workspace_id}`, { expected_revision: row.revision, action: 'delete' });
      const retained = await request(route(item.kind, item.target) + `&query=${encodeURIComponent(marker)}`);
      result.memory_cleanup.push({ id: item.id, removed: !retained.items.some(value => value.id === item.id) });
    }
    check('temporary_memory_entries_removed_after_verification', result.memory_cleanup.length === pendingCleanup.length && result.memory_cleanup.every(item => item.removed));
  }
  check('both_memory_scopes_were_verified', pendingCleanup.length === 2);
}
async function verifyPinnedAnswer() {
  result.scope += ' Whiteboard follow-up pins/unpins one existing public answer via real UI/API; restores its original shared config, no new model calls.';
  const endpoint = `/agents/conversations/${prior.conversation_id}/group?workspace_id=${fixture.workspace_id}`;
  const baseline = await request(endpoint);
  const source = prior.turns[0];
  const quote = source.answer.slice(0, 500).trim();
  let entryId;
  try {
    await page.setViewport({ width: 1440, height: 960 });
    if (await page.$('[data-chat-panel=group]')) await page.click('[data-chat-panel=group] [aria-label="Đóng"]');
    await page.locator(`[data-answer-pin="${source.message_id}"]`).click();
    await page.waitForSelector('[data-answer-pin-quote]');
    await page.locator('[data-answer-pin-quote]').fill(quote);
    await page.click('[data-answer-pin-confirm]'); await page.waitForSelector('[data-answer-pin-popover]', { hidden: true });
    const pinned = await request(endpoint);
    const entry = pinned.config.whiteboard.find(item => item.source_message_id === source.message_id && item.quote === quote);
    entryId = entry?.id;
    check('real_ui_pin_matches_saved_public_answer_and_author', Boolean(entryId) && entry.author_id === source.metadata.responding_agent.id && /^[a-f0-9]{64}$/.test(entry.source_hash) && pinned.revision === baseline.revision + 1);
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-group]');
    if (!await page.$('[data-chat-panel=group]')) await page.click('[data-chat-group]');
    await page.waitForSelector(`[data-group-pin="${entryId}"]`);
    check('real_pinned_context_survives_f5', await page.$eval(`[data-group-pin="${entryId}"]`, (el, quote) => el.textContent.includes(quote) && el.textContent.includes('Chưa kiểm chứng'), quote));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: width === 1440 ? 960 : 844 });
      await page.waitForFunction(() => { const el = document.querySelector('[data-chat-panel=group]'); if (!el) return false; const box = el.getBoundingClientRect(); return box.left >= -.5 && box.right <= innerWidth + .5; });
      await page.waitForSelector(`[data-group-pin="${entryId}"]`, { visible: true });
      check(`real_whiteboard_entry_fits_${width}`, await page.$eval(`[data-group-pin="${entryId}"]`, el => el.scrollWidth <= el.clientWidth + 1) && await page.$eval('[data-chat-panel=group] header', el => el.getBoundingClientRect().height === 52));
      await shot(`07-whiteboard-${width}.png`);
    }
    await page.locator(`[data-group-unpin="${entryId}"]`).click(); await page.waitForSelector(`[data-group-pin="${entryId}"]`, { hidden: true });
    const restored = await request(endpoint);
    check('real_ui_unpin_restores_original_shared_configuration', JSON.stringify(restored.config) === JSON.stringify(baseline.config) && restored.revision === pinned.revision + 1);
    entryId = null;
  } finally {
    if (entryId) {
      const current = await request(endpoint);
      const retained = current.config.whiteboard.find(item => item.id === entryId);
      if (retained?.quote === quote && retained.source_message_id === source.message_id) {
        const status = await page.evaluate(async ({ conversation, workspace, entryId, revision }) => {
          const response = await fetch(`/api/v1/agents/conversations/${conversation}/whiteboard/${entryId}?workspace_id=${workspace}&expected_revision=${revision}`, { method: 'DELETE', headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` } });
          return response.status;
        }, { conversation: prior.conversation_id, workspace: fixture.workspace_id, entryId, revision: current.revision });
        result.whiteboard_cleanup_status = status;
        if (status !== 200) throw new Error('Failed to remove verification pin');
      }
    }
  }
}
async function verifyPersonalMemori() {
  const groupConversation = result.conversation_id;
  const beta = result.agent_ids[1];
  result.personal_memori_fixture = { synthetic: true, seed: 'Existing MemoriManager with real embedding service; no model or API doubles', fact_id: null, removed: false };
  const marker = 'SYNTHETIC-PYTHON-MEMORI-5724';
  try {
    const code = `import asyncio,json\nfrom uuid import UUID\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom app.db.models import Workspace\nfrom app.services.memori import MemoriConfig,MemoriManager\nasync def main():\n async with AsyncSessionLocal() as db:\n  ws=await db.get(Workspace,UUID('${fixture.workspace_id}'))\n  assert str(ws.owner_id)=='${fixture.user.id}' and ws.name=='Group research E2E 10-11'\n  manager=MemoriManager(db,MemoriConfig(entity_id=str(ws.owner_id),workspace_id=ws.id))\n  ids=await manager.add_facts(str(ws.owner_id),['I prefer Python programming examples. My synthetic example label is ${marker}.'],extract_triples=False)\n  assert len(ids)==1\n  await db.commit()\n  print(json.dumps({'fact_id':ids[0]}))\n await async_engine.dispose()\nasyncio.run(main())`;
    const seeded = JSON.parse(execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 }));
    result.personal_memori_fixture.fact_id = seeded.fact_id;
    await page.goto(`http://localhost:5173/agents/${beta}?workspace_id=${fixture.workspace_id}&tab=configure`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-tool="personal_memori_search:v1"]');
    check('personal_memori_grant_is_not_implicitly_enabled', await page.$eval('[data-agent-tool="personal_memori_search:v1"]', el => !el.checked));
    await page.click('[data-agent-tool="personal_memori_search:v1"]');
    await page.waitForFunction(() => !document.querySelector('[data-agent-save]')?.disabled);
    await saveAgent(beta);
    const agent = await request(`/agents/${beta}?workspace_id=${fixture.workspace_id}`);
    check('personal_memori_grant_saved_in_real_revision', agent.config.tool_ids.includes('personal_memori_search:v1') && agent.current_revision === 2);
    await page.reload({ waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-tool="personal_memori_search:v1"]:checked');
    await shot('05-personal-memori-explicit-grant.png');
    const conversation = await request(`/agents/${beta}/conversations?workspace_id=${fixture.workspace_id}`, { expected_revision: agent.current_revision });
    result.conversation_id = conversation.conversation_id;
    result.personal_memori_conversation_id = result.conversation_id;
    await page.goto(`http://localhost:5173/chat?workspace_id=${fixture.workspace_id}&conversation_id=${result.conversation_id}&agent_id=${beta}&agent_revision=${agent.current_revision}`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-chat-input]');
    check('ordinary_direct_chat_has_no_group_profile_button', !await page.$('[data-chat-group]'));
    const answer = await send('Beta, hãy gọi personal_memori_search:v1 với query "Python programming examples synthetic example label" để tìm sở thích ví dụ lập trình của tôi đã lưu. Trả lời ngôn ngữ và nhãn ví dụ đúng trong bộ nhớ. Không đoán nhãn, không tạo tệp, không gọi Agent khác.');
    result.personal_memori_turn = result.turns.pop();
    check('real_model_reads_existing_personal_memori_not_prompt_guess', answer.answer.includes(marker) && /Python/i.test(answer.answer));
    const runCode = `import asyncio,json\nfrom uuid import UUID\nfrom sqlalchemy import select\nfrom app.db.models import AgentRun,AgentToolCall\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  root=await db.get(AgentRun,UUID('${answer.metadata.agent_run_id}'))\n  assert str(root.workspace_id)=='${fixture.workspace_id}'\n  children=[UUID(v) for v in root.state_json['actor_runs']]\n  calls=list(await db.scalars(select(AgentToolCall).where(AgentToolCall.run_id.in_(children))))\n  print(json.dumps({'status':root.status,'version':root.workflow_version,'tools':[{'name':c.tool_name,'status':c.status} for c in calls]}))\n await async_engine.dispose()\nasyncio.run(main())`;
    result.personal_memori_run = JSON.parse(execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', runCode], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 }));
    check('personal_memori_tool_success_is_persisted_on_actual_actor', result.personal_memori_run.status === 'completed' && result.personal_memori_run.version === fixture.runtime_version && result.personal_memori_run.tools.some(c => c.name === 'personal_memori_search' && c.status === 'completed'));
    await shot('06-personal-memori-real-model.png');
  } finally {
    result.conversation_id = groupConversation;
    if (result.personal_memori_fixture.fact_id) {
      const code = `import asyncio,json\nfrom uuid import UUID\nfrom sqlalchemy import select,delete,func\nfrom app.db.models import MemoriEntity,MemoriEntityFact\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  ids=select(MemoriEntity.id).where(MemoriEntity.workspace_id==UUID('${fixture.workspace_id}'),MemoriEntity.external_id=='${fixture.user.id}')\n  await db.execute(delete(MemoriEntityFact).where(MemoriEntityFact.entity_id.in_(ids),MemoriEntityFact.id==${result.personal_memori_fixture.fact_id}))\n  await db.commit()\n  count=await db.scalar(select(func.count()).select_from(MemoriEntityFact).where(MemoriEntityFact.entity_id.in_(ids),MemoriEntityFact.id==${result.personal_memori_fixture.fact_id}))\n  print(json.dumps({'removed':count==0}))\n await async_engine.dispose()\nasyncio.run(main())`;
      result.personal_memori_fixture.removed = JSON.parse(execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 })).removed;
      check('synthetic_personal_fact_removed_after_verification', result.personal_memori_fixture.removed);
    }
    await page.goto(`http://localhost:5173/chat?workspace_id=${fixture.workspace_id}&conversation_id=${groupConversation}`, { waitUntil: 'networkidle2' });
  }
}
try {
  await mkdir(shots, { recursive: true });
  await page.goto('http://localhost:5173/login', { waitUntil: 'networkidle2' });
  await page.evaluate(s => {
    localStorage.setItem('accessToken', s.access_token); localStorage.setItem('refreshToken', s.refresh_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: s.user, accessToken: s.access_token, refreshToken: s.refresh_token, accessTokenExpiresAt: new Date(Date.now() + s.expires_in * 1000).toISOString() }));
    localStorage.setItem('currentWorkspaceId', s.workspace_id); localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
  }, fixture);
  if (prior) await revalidate();
  else {
  await page.goto(`http://localhost:5173/agents?view=groups&workspace_id=${fixture.workspace_id}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-group-directory]');
  const agents = [];
  for (const [index, [name, instructions, tool_ids]] of [
    ['Alpha independent', 'For file-creation requests, call Beta independent with the complete requested file task. You have no file tools yourself. After Beta returns, give a short Vietnamese summary. Do not impersonate Beta or claim success without its tool confirmation.', []],
    ['Beta independent', 'Read the review skill with read_skill before file work. For file-creation requests, use create_text_file:v1 to save the exact requested Markdown filename and contents, then finish briefly. For later questions about your work, answer from your own session history without creating another file. Do not call peers.', ['create_text_file:v1']],
  ].entries()) agents.push(await request(`/agents?workspace_id=${fixture.workspace_id}`, { name, appearance: { color: index === 0 ? '#0369a1' : '#be123c' }, config: { capability: 'AssistantAgent', instructions, tool_ids, skill_ids: index === 1 ? ['review'] : [], max_output_tokens: 2200 } }));
  result.agent_ids = agents.map(a => a.id);
  await page.goto(`http://localhost:5173/agents/${agents[0].id}?workspace_id=${fixture.workspace_id}&tab=configure`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-agent-avatar-upload]');
  await page.waitForSelector('[data-agent-tool="personal_memori_search:v1"]');
  check('personal_memori_is_available_but_requires_explicit_opt_in', await page.$eval('[data-agent-tool="personal_memori_search:v1"]', el => !el.checked && el.closest('label').textContent.includes('Chat riêng')));
  const avatarPath = path.join(shots, 'avatar-upload-fixture.png');
  const avatar = await page.evaluate(() => {
    const canvas = document.createElement('canvas'); canvas.width = canvas.height = 128;
    const context = canvas.getContext('2d'); context.fillStyle = '#0369a1'; context.fillRect(0, 0, 128, 128);
    context.fillStyle = 'white'; context.font = '64px sans-serif'; context.fillText('A', 40, 88); return canvas.toDataURL('image/png').split(',')[1];
  });
  await writeFile(avatarPath, Buffer.from(avatar, 'base64'), { flag: 'wx' });
  await (await page.$('[data-agent-avatar-upload]')).uploadFile(avatarPath);
  await page.waitForFunction(() => document.querySelector('[data-agent-appearance] img') && !document.querySelector('[data-agent-save]')?.disabled);
  await saveAgent(agents[0].id);
  agents[0] = await request(`/agents/${agents[0].id}?workspace_id=${fixture.workspace_id}`);
  check('avatar_upload_saved_as_versioned_raster_not_remote_url', agents[0].current_revision === 2 && agents[0].appearance.image.startsWith('data:image/png;base64,'));
  await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-agent-appearance] img');
  check('avatar_survives_f5_and_sidebar_uses_own_identity', await page.$eval('[data-agent-appearance] img', el => el.complete && el.naturalWidth === 128) && Boolean(await page.$(`[data-agent-sidebar] [data-agent-avatar="${agents[0].id}"] img`)));
  await shot('00-agent-configure-avatar.png');
  await page.goto(`http://localhost:5173/agents?view=groups&workspace_id=${fixture.workspace_id}`, { waitUntil: 'networkidle2' });
  await page.waitForFunction(() => document.querySelector('[data-create-group]') && !document.querySelector('[data-create-group]').disabled, { timeout: 90000 });
  await page.click('[data-create-group]'); await page.waitForSelector('[data-group-name]'); await page.locator('[data-group-name]').fill('Nhóm Agent độc lập · Demo');
  for (const agent of agents) await page.click(`[data-group-member="${agent.id}"]`);
  await page.click('[data-new-group-coordinator]'); await page.waitForSelector('[role=option]');
  await page.$$eval('[role=option]', options => options.find(o => o.textContent.includes('Alpha independent')).click());
  await page.click('[data-group-create-submit]'); await page.waitForSelector('[data-chat-group]', { timeout: 30000 });
  result.conversation_id = new URL(page.url()).searchParams.get('conversation_id');
  check('group_created_in_real_ui_with_independent_assistants', Boolean(result.conversation_id));
  const first = await send('Alpha hãy giao Beta tạo tệp practice.md bằng Markdown: tiêu đề Practice, dòng Session code: ORCHID-4826 và danh sách hai mục tiếng Anh chính xác là Write a Python loop. và Check the output. Sau khi Beta lưu thật, báo kết quả ngắn gọn. Không lấy dữ liệu bên ngoài.');
  const firstRuns = runs(first.metadata.agent_run_id); result.first_runs = firstRuns;
  check('two_real_agent_runs_with_distinct_sessions', firstRuns.version === fixture.runtime_version && firstRuns.status === 'completed' && firstRuns.children.length === 2 && new Set(firstRuns.children.map(c => c.session_id)).size === 2 && firstRuns.children.every(c => c.status === 'completed' && Object.values(c.models).length > 0));
  check('each_recipient_used_its_own_runtime', firstRuns.children.some(c => c.actor_id === agents[0].id && c.steps >= 2) && firstRuns.children.some(c => c.actor_id === agents[1].id && c.steps >= 2));
  const artifact = first.metadata.collaboration.find(e => e.kind === 'file')?.artifact;
  check('file_confirmation_is_server_generated', Boolean(artifact?.artifact_id));
  await page.waitForSelector('[data-agent-reply] [data-agent-file]');
  check('group_answers_are_separate_visible_speakers_with_avatars', Boolean(await page.$(`[data-agent-reply="${agents[1].id}"] [data-agent-avatar="${agents[1].id}"]`)) && Boolean(await page.$(`#message-${first.message_id} [data-agent-avatar="${agents[0].id}"] img`)) && !await page.$('[data-agent-collaboration]'));
  const downloaded = page.waitForResponse(r => r.url().includes(`/study/artifacts/${artifact.artifact_id}/download`), { timeout: 90000 });
  await page.click(`[data-agent-file="${artifact.artifact_id}"]`); check('real_file_button_downloads_successfully', (await downloaded).status() === 200);
  const content = await page.evaluate(async id => {
    const r = await fetch(`/api/v1/study/artifacts/${id}/download`, { headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` } });
    return { status: r.status, content: await r.text(), type: r.headers.get('content-type') };
  }, artifact.artifact_id);
  check('download_contains_actual_markdown_not_a_done_flag', content.status === 200 && content.content.includes('ORCHID-4826') && content.content.includes('Write a Python loop'));
  result.download = { artifact_id: artifact.artifact_id, filename: artifact.filename, bytes: Buffer.byteLength(content.content), mime_type: content.type };
  const summaries = await request(`/study/artifact-summaries?workspace_id=${fixture.workspace_id}`);
  check('agent_draft_is_not_misclassified_as_practice', !summaries.items.some(item => item.id === artifact.artifact_id));
  await shot('01-live-group-discussion-file.png');
  await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-group]');
  check('service_session_survives_f5', new URL(page.url()).pathname === '/chat');
  await page.click('[data-chat-group]'); await page.waitForSelector('[data-agent-files] [data-agent-file]'); await shot('02-live-group-profile-files.png');
  check('group_file_survives_reload', Boolean(await page.$(`[data-agent-files] [data-agent-file="${artifact.artifact_id}"]`)));
  await page.click('[data-chat-panel=group] [aria-label="Đóng"]');
  await pickAgent(agents[1].id);
  await page.waitForFunction(() => document.querySelector('[data-selected-agent]')?.textContent.includes('Beta independent'));
  const second = await send('Beta, trong tệp Markdown bạn vừa tự lưu ở lượt trước, Session code là gì? Chỉ nhắc đúng mã và tên tệp từ lịch sử riêng của bạn; không tạo lại tệp và không hỏi Agent khác.');
  const secondRuns = runs(second.metadata.agent_run_id); result.second_runs = secondRuns;
  check('direct_dispatch_starts_beta_not_coordinator', secondRuns.children.length === 1 && secondRuns.children[0].actor_id === agents[1].id && second.metadata.responding_agent.id === agents[1].id);
  check('beta_own_session_and_history_survive_next_turn', secondRuns.children[0].session_id === firstRuns.children.find(c => c.actor_id === agents[1].id).session_id && second.answer.includes('ORCHID-4826') && second.answer.includes('practice.md'));
  const files = await request(`/agents/conversations/${result.conversation_id}/files?workspace_id=${fixture.workspace_id}`);
  check('history_question_did_not_create_another_file', files.total === 1);
  await shot('03-beta-direct-session-history.png');
  await page.goto(`http://localhost:5173/agents/${agents[1].id}?workspace_id=${fixture.workspace_id}&tab=history`, { waitUntil: 'networkidle2' });
  await page.waitForSelector(`[data-agent-history-room="${result.conversation_id}"]`);
  check('agent_history_contains_the_actual_owned_group_conversation', Boolean(await page.$(`[data-agent-history-room="${result.conversation_id}"]`)));
  await shot('03b-agent-owned-history.png');
  await page.click(`[data-agent-history-room="${result.conversation_id}"]`); await page.waitForSelector('[data-chat-group]');
  check('agent_history_reopens_exact_conversation_and_target', new URL(page.url()).searchParams.get('conversation_id') === result.conversation_id && new URL(page.url()).searchParams.get('agent_id') === agents[1].id);
  if (verifyPersonal) await verifyPersonalMemori();
  }
  await page.waitForSelector('[data-chat-group]', { visible: true });
  if (!await page.$('[data-chat-panel=group]')) await page.click('[data-chat-group]');
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: width === 1440 ? 960 : 844 });
    await page.waitForFunction(() => { const el = document.querySelector('[data-chat-panel=group]'); if (!el) return false; const r = el.getBoundingClientRect(); return r.left >= -.5 && r.right <= innerWidth + .5 && el.scrollWidth <= el.clientWidth + 1; }, { timeout: 15000 });
    await page.waitForSelector('[data-group-overview]');
    check(`stable_group_panel_fits_${width}`, await page.$eval('[data-chat-panel=group] header', el => el.getBoundingClientRect().height === 52));
    await shot(`04-profile-${width}.png`);
  }
  if (verifyWhiteboard) await verifyPinnedAnswer();
  if (verifyMemory) await verifyReviewedMemory();
  if (prior && !verifySkill) check(verifyWhiteboard ? 'whiteboard_followup_made_no_new_ai_calls' : 'read_only_continuation_made_no_new_ai_calls', await page.evaluate(() => window.__actorStreams.length === 0));
  check('no_uncaught_browser_errors', result.errors.length === 0, result.errors);
  result.passed = true;
} catch (error) { result.failure = `${error.name}: ${error.message}`; await shot('failure.png').catch(() => {}); }
finally {
  result.session_revoked = await request('/auth/logout', { refresh_token: await page.evaluate(() => localStorage.getItem('refreshToken')) }).then(() => true, () => false);
  if (!result.session_revoked) result.passed = false;
  await browser.close();
  const encoded = JSON.stringify(result, null, 2);
  if ([fixture.access_token, fixture.refresh_token].some(s => encoded.includes(s))) throw new Error('Secret guard');
  await mkdir(path.dirname(output), { recursive: true }); await writeFile(output, encoded, { flag: 'wx' });
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, failure: result.failure, output, shots }));
}
process.exitCode = result.passed ? 0 : 1;
