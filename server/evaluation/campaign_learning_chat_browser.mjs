import './legacy_frontend_guard.mjs';
// Read-only rendering of the actual post-practice Agent response, not a login test.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[A-Za-z0-9_-]+$/.test(label)) throw new Error('New receipt label required');
const root = 'server/evaluation/results/final_verification_campaign';
const output = path.join(root, label);
await mkdir(output);
const live = JSON.parse(await readFile(root + '/20261026_learning_agent_live_v2/summary.json', 'utf8'));
const manifest = JSON.parse(await readFile(root + '/20261026_learning_agent_live_v2/manifest.json', 'utf8'));
if (!live.protocol_passed || !live.decision_contract_passed) throw new Error('Verified actual Agent response required');
const result = { checks: [], errors: [], blocked_writes: [], views: [],
  scope: 'Read-only actual learner-only Agent output after synthetic browser practice. Authorized session issued in memory; not login, independent judgment or learning gain.' };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, Boolean(passed)); };
async function fingerprint() {
  const hash = createHash('sha256');
  for (const name of ['routes/Chat.tsx', 'components/chat/LearningDecisionCard.tsx', 'components/chat/AgentTracePanel.tsx',
    'lib/api.ts', 'lib/i18n/translations/en.ts', 'lib/i18n/translations/vi.ts']) {
    hash.update(name); hash.update(await readFile('frontend/src/' + name));
  }
  return hash.digest('hex');
}
result.source_before = await fingerprint();
let browser;
try {
  const uid = manifest.user_id, wid = manifest.workspace_id;
  const code = `import asyncio;from uuid import UUID;from evaluation.upload_chat_e2e import _auth;from app.db.session import async_engine\nasync def main():\n print(await _auth(UUID('${uid}')))\n await async_engine.dispose()\nasyncio.run(main())`;
  const access = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code],
    { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000 }).trim();
  if (!/^[\w-]+\.[\w-]+\.[\w-]+$/.test(access)) throw new Error('In-memory session unavailable');
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA,
    'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const page = await browser.newPage();
  page.on('pageerror', error => result.errors.push(error.name));
  await page.evaluateOnNewDocument(({ access, uid, wid }) => {
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, name: 'Synthetic learner', role: 'user' }, accessToken: access }));
    localStorage.setItem('currentWorkspaceId', wid);
  }, { access, uid, wid });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    const local = ['http://127.0.0.1:5173', 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
      result.blocked_writes.push({ method: req.method(), path: url.pathname }); void req.abort('blockedbyclient');
    } else if (local || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  const url = `http://127.0.0.1:5173/chat?workspace_id=${wid}&conversation_id=${live.result.conversation_id}`;
  const expected = live.result.metadata.learning_decision;
  for (const [name, width, height, locale, theme] of [
    ['desktop_en_light', 1440, 900, 'en', 'light'], ['desktop_vi_dark', 1440, 900, 'vi', 'dark'],
    ['mobile_en_dark', 390, 844, 'en', 'dark'], ['narrow_vi_light', 320, 640, 'vi', 'light'],
  ]) {
    await page.setViewport({ width, height });
    await page.goto(url, { waitUntil: 'networkidle2', timeout: 60000 });
    await page.evaluate(({ locale, theme }) => {
      localStorage.setItem('ocr_ink_language', locale); localStorage.setItem('theme', theme);
    }, { locale, theme });
    await page.reload({ waitUntil: 'networkidle2', timeout: 60000 });
    await page.waitForFunction(() => [...document.querySelectorAll('[data-chat-main] section')]
      .some(el => el.querySelector('details summary')), { timeout: 30000 });
    const state = await page.evaluate(expected => {
      const sections = [...document.querySelectorAll('[data-chat-main] section')].filter(el => el.querySelector('details summary'));
      const section = sections.at(-1);
      section.scrollIntoView({ block: 'center' });
      const bounds = section.getBoundingClientRect();
      section.querySelector('details').open = true;
      const text = section.innerText;
      const messages = [...document.querySelectorAll('[data-chat-main] .chat-markdown')];
      return { section_count: sections.length, text, answer_present: messages.some(el => el.innerText.trim().length > 40),
        citation_buttons: document.querySelectorAll('[data-chat-main] .chat-markdown button[aria-label]').length,
        width: bounds.width, left: bounds.left, right: bounds.right,
        horizontally_visible: bounds.width > 150 && bounds.left >= 0 && bounds.right <= innerWidth + 1,
        time_preserved: text.includes(String(expected.primary_action.estimated_minutes)),
        profile_preserved: text.includes('30/100'), approval_buttons: section.querySelectorAll('button').length,
        overflow: document.documentElement.scrollWidth > innerWidth + 1 };
    }, expected);
    result.views.push({ name, ...state });
    check(name + '_one_reloaded_decision', state.section_count === 1);
    check(name + '_answer_and_citations_render', state.answer_present && state.citation_buttons >= 1);
    check(name + '_five_minutes_and_original_confidence', state.time_preserved && state.profile_preserved);
    check(name + '_no_approval_for_read_only_advice', state.approval_buttons === 0);
    check(name + '_decision_not_clipped', state.horizontally_visible && !state.overflow);
    await page.screenshot({ path: path.join(output, name + '.png') });
  }
} catch (error) {
  result.error_type = error.name;
} finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length
    && result.checks.length === 20 && result.checks.every(row => row.passed) && result.source_before === result.source_after;
  await writeFile(path.join(output, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error_type: result.error_type }));
}
process.exitCode = result.passed ? 0 : 1;
