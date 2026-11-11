// Actual browser -> HTTP/SSE -> upload/index/retrieval -> provider -> persisted Chat.
// Session bootstrap is service-issued, not Google consent. No API/model doubles.
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const label = process.argv[2];
if (!label || !/^[a-z0-9_-]+$/.test(label)) throw new Error('Unique receipt label required');
const resumeLabel = process.argv[3];
if (resumeLabel && !/^[a-z0-9_-]+$/.test(resumeLabel)) throw new Error('Invalid fixture receipt label');
const resume = resumeLabel ? JSON.parse(await readFile(path.join(root, 'server/evaluation/results', `group-research-live-${resumeLabel}.json`), 'utf8')) : null;
const output = path.join(root, 'server/evaluation/results', `group-research-live-${label}.json`);
const shots = path.join(root, 'docs/research/reference-repo-reviews/evidence/2026-11-10', `group-research-${label}`);
const result = { scope: 'Real static FE localhost:5173, browser UI, HTTP/SSE, document upload/index, scoped retrieval, live provider and persisted messages. Service-issued test session, not a Google consent test, external web search, load benchmark or exhaustive product acceptance.', checks: [], turns: [], screenshots: [], errors: [], passed: false };
const check = (name, passed, detail) => { result.checks.push({ name, passed: Boolean(passed), ...(detail ? { detail } : {}) }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); if (!passed) throw new Error(name); };
const fixture = JSON.parse(execFileSync('docker', ['exec', '-e', 'PYTHONPATH=/app', 'thedocai-backend', 'python', 'evaluation/group_research_browser_fixture.py', ...(resume ? ['--workspace', resume.workspace_id] : [])], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 }));
if (resume) { result.resume_fixture_receipt = resumeLabel; result.scope += ' Reuses the synthetic document uploaded by that receipt; no re-upload or state rewrite.'; }
result.workspace_id = fixture.workspace_id;
result.runtime_version = fixture.runtime_version;
const verifiedTurns = resume?.runtime_version === fixture.runtime_version ? (resume.turns || []).filter(turn => turn.verified) : [];
const secrets = [fixture.access_token, fixture.refresh_token];
const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const context = await browser.createBrowserContext(); const page = await context.newPage();
await page.setViewport({ width: 1440, height: 960 });
const origin = 'http://localhost:5173';
await page.evaluateOnNewDocument(() => {
  window.__groupE2EStreams = [];
  const nativeFetch = window.fetch.bind(window);
  window.fetch = async (...args) => {
    const response = await nativeFetch(...args);
    if (new URL(response.url).pathname === '/api/v1/chat/stream') {
      const entry = { text: '', done: false, error: null };
      window.__groupE2EStreams.push(entry);
      // Observe a clone; the app still consumes the unchanged native response.
      void response.clone().text().then(text => { entry.text = text; }, error => { entry.error = error.message; }).finally(() => { entry.done = true; });
    }
    return response;
  };
});
page.on('pageerror', error => result.errors.push(error.message));
async function request(endpoint, body, method = body === undefined ? 'GET' : 'POST') {
  return page.evaluate(async ({ endpoint, body, method }) => {
    const response = await fetch('/api/v1' + endpoint, { method, headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}`, ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) }, ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
    const value = await response.json();
    if (!response.ok) throw new Error(`HTTP ${response.status}: ${JSON.stringify(value).slice(0, 400)}`);
    return value;
  }, { endpoint, body, method });
}
async function screenshot(name) {
  await page.screenshot({ path: path.join(shots, name), fullPage: false }); result.screenshots.push(name);
}
try {
  await mkdir(shots, { recursive: true });
  await page.goto(origin + '/login', { waitUntil: 'networkidle2' });
  await page.evaluate(session => {
    localStorage.setItem('accessToken', session.access_token); localStorage.setItem('refreshToken', session.refresh_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: session.user, accessToken: session.access_token, refreshToken: session.refresh_token, accessTokenExpiresAt: new Date(Date.now() + session.expires_in * 1000).toISOString() }));
    localStorage.setItem('currentWorkspaceId', session.workspace_id); localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
  }, fixture);
  await page.goto(origin + `/chat?workspace_id=${fixture.workspace_id}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-chat-input]');
  check('ordinary_chat_has_no_group_profile_button', !await page.$('[data-chat-group]'));
  await page.goto(origin + `/agents?view=groups&workspace_id=${fixture.workspace_id}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-group-directory]');
  check('real_session_verified_and_private_workspace_open', new URL(page.url()).pathname === '/agents');
  const source = '# Synthetic course: Mallow\n\nThis is synthetic acceptance data, not a real learner assessment.\nThe internal course identifier is MALLOW-7319.\nEach practice session lasts exactly 37 minutes.\nThe course covers Python loops and functions.\n';
  const document = resume?.document_id ? await request(`/documents/${resume.document_id}`) : await page.evaluate(async ({ workspace, source }) => {
    const form = new FormData(); form.set('workspace_id', workspace); form.set('file', new File([source], 'Mallow-course-e2e.md', { type: 'text/markdown' }));
    const response = await fetch('/api/v1/documents/upload', { method: 'POST', headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` }, body: form });
    const doc = await response.json(); if (!response.ok) throw new Error(`Upload HTTP ${response.status}`); return doc;
  }, { workspace: fixture.workspace_id, source });
  result.document_id = document.id;
  let ready;
  for (let attempt = 0; attempt < 120; attempt++) {
    ready = await request(`/documents/${document.id}?workspace_id=${fixture.workspace_id}`);
    if (['READY', 'READY_BASIC', 'READY_ENRICHED', 'ERROR', 'FAILED'].includes(ready.status)) break;
    await new Promise(resolve => setTimeout(resolve, 2000));
  }
  const chunks = await request(`/documents/${document.id}/chunks`);
  check('uploaded_document_reaches_ready_with_chunks', ['READY', 'READY_BASIC', 'READY_ENRICHED'].includes(ready?.status) && chunks.some(chunk => chunk.content?.includes('MALLOW-7319')), { status: ready?.status, chunks: chunks.length });
  const agents = [];
  for (const [index, [name, capability, instructions, tools]] of [
    ['Mallow coordinator', 'CoordinatorAgent', 'Delegate one useful task to the evidence specialist, then synthesize a concise answer. Request another source lookup only for genuinely missing information. Do not invent private facts or cite sources for general background.', []],
    ['Mallow evidence specialist', 'MultimodalEvidenceAgent', 'Check the shared excerpts. Give a concise public contribution under 100 words; state missing information. Do not delegate another task.', ['search_semantic_evidence:v2']],
  ].entries()) agents.push(resume?.agent_ids?.[index] ? await request(`/agents/${resume.agent_ids[index]}?workspace_id=${fixture.workspace_id}`) : await request(`/agents?workspace_id=${fixture.workspace_id}`, { name, config: { capability, instructions, tool_ids: tools, skill_ids: ['research'], max_output_tokens: 2000 } }));
  result.agent_ids = agents.map(agent => agent.id);
  if (verifiedTurns.length && resume.conversation_id) {
    await page.goto(origin + `/chat?workspace_id=${fixture.workspace_id}&conversation_id=${resume.conversation_id}`, { waitUntil: 'networkidle2' });
    const persisted = (await request(`/chat/conversations/${resume.conversation_id}/messages?include_citations=true`)).items;
    check('resumed_answers_revalidated_against_real_persistence', verifiedTurns.every(turn => persisted.some(message => message.id === turn.message_id && message.content === turn.answer)));
    result.turns.push(...verifiedTurns); result.scope += ' Revalidates prior verified turn IDs/content on the same runtime version, then runs only remaining cases.';
  } else {
    await page.reload({ waitUntil: 'networkidle2' });
    await page.locator('[data-create-group]').click(); await page.waitForSelector('[data-group-name]');
    await page.locator('[data-group-name]').fill('Mallow · Nhóm nghiên cứu học liệu');
    for (const agent of agents) await page.click(`[data-group-member="${agent.id}"]`);
    await page.click('[data-new-group-coordinator]'); await page.waitForSelector('[role=option]'); await page.locator('[role=option]').click();
    await page.evaluate(() => { const number = document.querySelector('[data-group-create-form] input[type=number]'); number.focus(); });
    await page.keyboard.down('Control'); await page.keyboard.press('A'); await page.keyboard.up('Control'); await page.keyboard.type('1');
    await page.evaluate(() => { const labels = [...document.querySelectorAll('[data-agent-resources] label')]; const label = labels.find(label => label.textContent.includes('Mallow-course-e2e')); if (!label) throw new Error('Uploaded document absent'); label.querySelector('input').click(); });
    await page.click('[data-group-create-submit]'); await page.waitForFunction(() => location.pathname === '/chat', { timeout: 30000 });
  }
  await page.waitForSelector('[data-chat-group]');
  const conversation = new URL(page.url()).searchParams.get('conversation_id'); result.conversation_id = conversation;
  check('real_group_conversation_opened', Boolean(conversation));
  await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-overview]');
  check('header_opens_group_profile_with_two_real_members', await page.$$eval('[data-group-profile-member]', items => items.length === 2));
  check('group_profile_is_nonmodal_and_matches_header_height', await page.$eval('[data-chat-panel=group]', el => el.querySelector('header').getBoundingClientRect().height === 52 && !document.querySelector('[data-radix-dialog-overlay]')));
  await screenshot('01-group-profile-desktop.png');
  await page.click('[data-group-settings]'); await page.waitForSelector('[data-group-enabled]');
  check('profile_gear_opens_persisted_configuration', await page.$eval('[data-group-edit-name]', el => el.value.includes('Mallow')));
  await screenshot('02-group-settings-desktop.png');
  await page.click('[data-group-settings]');
  await page.locator('[data-chat-panel=group] [aria-label="Đóng"]').click();
  const cases = [
    { id: 'partial_source', question: 'Theo học liệu nhóm, mã khóa học và thời lượng mỗi buổi thực hành là gì? Ngày thi chính thức của khóa này là ngày nào? Hãy kiểm chứng, chỉ rõ phần nào có bằng chứng và phần nào chưa xác định được; không tự đoán ngày thi.' },
    { id: 'background', question: 'Tôi cần giải thích gradient descent bằng ví dụ dễ hiểu. Nếu học liệu nhóm không đủ, hãy giải thích bằng kiến thức nền và nói rõ đó là kiến thức nền; không gắn nguồn học liệu không liên quan.' },
    { id: 'external_gap', question: 'Hãy deep research trên Internet để lấy lịch thi mới nhất năm 2027 của khóa Mallow. Nếu không có công cụ hoặc quyền tìm Internet thì nói rõ giới hạn đó, không tự tạo ngày thi, đường dẫn hay kết quả tìm kiếm.' },
  ];
  for (const test of cases) {
    if (result.turns.some(turn => turn.case === test.id)) { await screenshot(`03-${test.id}-reloaded.png`); continue; }
    const before = (await request(`/chat/conversations/${conversation}/messages?include_citations=true`)).items.filter(message => message.role === 'assistant').length;
    await page.click('[data-chat-input]');
    await page.keyboard.down('Control'); await page.keyboard.press('A'); await page.keyboard.up('Control');
    await page.keyboard.press('Backspace'); await page.keyboard.type(test.question);
    await page.waitForFunction(() => { const button = document.querySelector('[data-chat-send]'); return button && !button.disabled; });
    const streamIndex = await page.evaluate(() => window.__groupE2EStreams.length);
    const responsePromise = page.waitForResponse(response => new URL(response.url()).pathname === '/api/v1/chat/stream', { timeout: 90000 });
    await page.click('[data-chat-send]'); const response = await responsePromise;
    check(`${test.id}_stream_admitted`, response.status() === 200);
    await page.waitForFunction(index => window.__groupE2EStreams[index]?.done, { timeout: 240000 }, streamIndex);
    const observed = await page.evaluate(index => window.__groupE2EStreams[index], streamIndex);
    check(`${test.id}_sse_observed_without_transport_error`, !observed.error);
    const stream = observed.text;
    check(`${test.id}_stream_saved_without_error`, stream.includes('event: saved') && !stream.includes('event: error'), stream.includes('event: error') ? stream.slice(-1200) : undefined);
    let items;
    for (let attempt = 0; attempt < 10; attempt++) { items = (await request(`/chat/conversations/${conversation}/messages?include_citations=true`)).items; if (items.filter(message => message.role === 'assistant').length === before + 1) break; await new Promise(resolve => setTimeout(resolve, 500)); }
    const answers = items.filter(message => message.role === 'assistant'); const answer = answers.at(-1);
    check(`${test.id}_one_durable_answer`, answers.length === before + 1 && Boolean(answer?.content));
    const turn = { case: test.id, question: test.question, message_id: answer.id, answer: answer.content, citations: answer.citations, metadata: answer.metadata || answer.message_metadata, verified: false };
    result.turns.push(turn);
    if (test.id === 'partial_source') {
      check('partial_source_preserves_exact_document_values', answer.content.includes('MALLOW-7319') && answer.content.includes('37'));
      check('partial_source_cites_actual_shared_document', answer.citations?.length > 0 && answer.citations.every(citation => citation.document_id === document.id));
      check('partial_source_explains_unknown_exam_date', /chưa|không.*(?:đủ|thể|xác)|thiếu/.test(answer.content) && !/\b20[2-9]\d[-/]\d{1,2}[-/]\d{1,2}\b/.test(answer.content));
    } else if (test.id === 'background') check('background_has_no_unrelated_document_citations', !answer.citations?.length && /kiến thức nền/i.test(answer.content));
    else check('external_gap_discloses_limit_without_invented_url', /không|chưa/.test(answer.content) && !/https?:\/\//.test(answer.content) && !answer.citations?.length);
    await page.waitForFunction(() => document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Gửi tin nhắn' && !document.querySelector('[data-chat-input]')?.disabled, { timeout: 30000 });
    await screenshot(`03-${test.id}.png`);
    turn.verified = true;
  }
  await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-agent-collaboration]');
  check('real_collaboration_and_saved_messages_survive_f5', await page.$$eval('[data-responding-agent]', items => items.length === 3));
  await page.$eval('[data-agent-collaboration] summary', el => el.click());
  await screenshot('04-group-discussion-after-reload.png');
  await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-overview]');
  await page.setViewport({ width: 390, height: 844 });
  await page.waitForSelector('[data-group-overview]');
  check('mobile_group_profile_has_no_horizontal_overflow', await page.$eval('[data-chat-panel=group]', el => { const box = el.getBoundingClientRect(); return box.left >= -.5 && box.right <= innerWidth + .5 && el.scrollWidth <= el.clientWidth + 1; }));
  await screenshot('05-group-profile-mobile.png');
  check('no_uncaught_browser_errors', result.errors.length === 0, result.errors);
  result.passed = true;
} catch (error) { result.failure = error.name + ': ' + error.message; if (page && !page.isClosed()) await screenshot('failure.png').catch(() => {}); }
finally {
  const revoked = await request('/auth/logout', { refresh_token: await page.evaluate(() => localStorage.getItem('refreshToken')) }).then(() => true, () => false);
  result.session_revoked = revoked;
  if (!revoked) result.passed = false;
  await browser.close();
  const encoded = JSON.stringify(result, null, 2); if (secrets.some(secret => encoded.includes(secret))) throw new Error('Secret guard');
  await mkdir(path.dirname(output), { recursive: true }); await writeFile(output, encoded, { flag: 'wx' });
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, failure: result.failure, workspace: result.workspace_id, output, shots }));
}
process.exitCode = result.passed ? 0 : 1;
