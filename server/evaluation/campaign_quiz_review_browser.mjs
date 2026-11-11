import './legacy_frontend_guard.mjs';
// Analytics practice panel against an actual generated quiz, synthetic learner only.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[A-Za-z0-9_-]+$/.test(label)) throw new Error('New label required');
const base = 'server/evaluation/results/final_verification_campaign', out = path.join(base, label);
await mkdir(out);
const generated = JSON.parse(await readFile(base + '/20261026_learning_generation.json', 'utf8'));
const uid = '01ddb1f6-3c93-49d9-9fc2-c21b152561fb', wid = generated.workspace_id, qid = generated.results.quiz.output_id;
const result = { checks: [], errors: [], blocked_writes: [],
  scope: 'Analytics practice panel: actual generated owned quiz, intentional wrong answers, labelled one-shot HTTP 503 and bounded delayed retry. Synthetic learner, not proctoring or independent content review.' };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, Boolean(passed)); };
async function fingerprint() {
  const hash = createHash('sha256');
  for (const name of ['components/study/LearningReviewPanel.tsx', 'routes/Analytics.tsx', 'lib/api.ts']) {
    hash.update(name); hash.update(await readFile('frontend/src/' + name));
  }
  return hash.digest('hex');
}
result.source_before = await fingerprint();
let browser, fault = true;
const requests = [];
try {
  const code = `import asyncio;from uuid import UUID;from evaluation.upload_chat_e2e import _auth;from app.db.session import async_engine\nasync def main():\n print(await _auth(UUID('${uid}')))\n await async_engine.dispose()\nasyncio.run(main())`;
  const access = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
  const get = async () => {
    const response = await fetch(`http://127.0.0.1:8000/api/v1/study/quizzes/${qid}`, { headers: { Authorization: 'Bearer ' + access }, signal: AbortSignal.timeout(20000) });
    if (!response.ok) throw new Error('Owned quiz unavailable');
    return response.json();
  };
  const quiz = await get();
  const baseline = quiz.meta.attempts?.length || 0;
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA,
    'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const page = await browser.newPage();
  page.on('pageerror', err => result.errors.push(err.name));
  await page.setViewport({ width: 1440, height: 1000 });
  await page.evaluateOnNewDocument(({ uid, wid, access }) => {
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, name: 'Synthetic learner', role: 'user' }, accessToken: access }));
    localStorage.setItem('currentWorkspaceId', wid);
    localStorage.setItem('ocr_ink_language', 'en');
    localStorage.setItem('theme', 'light');
  }, { uid, wid, access });
  await page.setRequestInterception(true);
  page.on('request', async req => {
    const url = new URL(req.url()), local = ['http://127.0.0.1:5173', 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    const attempt = req.method() === 'PATCH' && url.pathname === `/api/v1/study/quizzes/${qid}/attempt`;
    if (attempt) {
      requests.push(JSON.parse(req.postData()));
      if (fault) await req.respond({ status: 503, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': 'http://127.0.0.1:5173' }, body: JSON.stringify({ detail: 'Labelled practice save failure' }) });
      else { await new Promise(resolve => setTimeout(resolve, 1200)); await req.continue(); }
    } else if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
      result.blocked_writes.push({ method: req.method(), path: url.pathname }); await req.abort('blockedbyclient');
    } else if (local || ['data:', 'blob:'].includes(url.protocol)) await req.continue();
    else await req.abort('blockedbyclient');
  });
  const click = async text => page.$$eval('#learning-review button', (items, text) => {
    const button = items.find(el => el.textContent.trim() === text);
    if (!button || button.disabled) throw new Error('Enabled practice control missing: ' + text);
    button.click();
  }, text);
  await page.goto('http://127.0.0.1:5173/analytics', { waitUntil: 'networkidle2', timeout: 60000 });
  await page.waitForSelector('#learning-review', { visible: true, timeout: 30000 });
  await click('Quizzes');
  await page.click('#learning-review button[aria-label="Choose a quiz"]');
  await page.$$eval('[data-radix-popper-content-wrapper] button', (items, title) => {
    const option = items.find(el => el.textContent.trim() === title);
    if (!option) throw new Error('Generated quiz option missing');
    option.click();
  }, quiz.title);
  for (let i = 0; i < quiz.questions.length; i++) {
    await page.$$eval('#learning-review button', (items, choice) => {
      const button = items.find(el => el.querySelector('span')?.textContent === String.fromCharCode(65 + choice));
      if (!button) throw new Error('Question option missing');
      button.click();
    }, (quiz.questions[i].correct_index + 1) % 4);
    if (i < quiz.questions.length - 1) await click('Next');
  }
  let reply = page.waitForResponse(r => r.request().method() === 'PATCH' && r.url().endsWith(`/quizzes/${qid}/attempt`));
  await click('Grade quiz');
  check('labelled_503_does_not_show_result', (await reply).status() === 503);
  await page.waitForFunction(() => !document.querySelector('#learning-review')?.innerText.includes('Result for this attempt')
    && [...document.querySelectorAll('#learning-review button')].some(el => el.textContent.trim() === 'Grade quiz' && !el.disabled));
  check('failed_attempt_not_persisted', (await get()).meta.attempts.length === baseline);
  fault = false;
  reply = page.waitForResponse(r => r.request().method() === 'PATCH' && r.url().endsWith(`/quizzes/${qid}/attempt`));
  await click('Grade quiz');
  check('answer_and_quiz_controls_lock_while_saving', await page.$eval('#learning-review', el =>
    el.querySelector('button[aria-label="Choose a quiz"]').disabled
    && [...el.querySelectorAll('button')].filter(button => /^[ABCD]$/.test(button.querySelector('span')?.textContent || '')).every(button => button.disabled)));
  check('retry_saved_by_real_api', (await reply).status() === 200);
  await page.waitForFunction(() => document.querySelector('#learning-review')?.innerText.includes('Result for this attempt'));
  const saved = await get(), last = saved.meta.attempts.at(-1);
  check('retry_retains_same_key_and_sends_answers_not_score', requests.length === 2 && requests[0].idempotency_key === requests[1].idempotency_key
    && requests.every(row => !('score' in row) && !('total' in row) && row.answers.length === 3));
  check('one_server_graded_attempt_and_answer_history', saved.last_score === 0 && saved.last_total === 3
    && saved.meta.attempts.length === baseline + 1 && last.grading_version === 'server-quiz-grading:v1');
  check('panel_displays_returned_score', await page.$eval('#learning-review', el => el.innerText.includes('0/3')));
  await page.screenshot({ path: path.join(out, 'analytics-server-grade.png') });
  await page.reload({ waitUntil: 'networkidle2' });
  check('score_persists_after_analytics_reload', (await get()).last_score === 0);
} catch (error) { result.error_type = error.name; console.log('Review browser stopped', error.name, String(error.message).slice(0, 130)); }
finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length
    && result.checks.length === 8 && result.checks.every(row => row.passed) && result.source_before === result.source_after;
  await writeFile(path.join(out, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error_type: result.error_type }));
}
process.exitCode = result.passed ? 0 : 1;
