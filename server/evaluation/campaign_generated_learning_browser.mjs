import './legacy_frontend_guard.mjs';
// Real generated outputs and browser submissions; explicitly synthetic learner.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2], failureOnly = process.argv.includes('--failure-only');
if (!label || !/^[A-Za-z0-9_-]+$/.test(label)) throw new Error('New evidence label required');
const root = 'server/evaluation/results/final_verification_campaign', output = path.resolve(root, label);
await mkdir(output);
const generation = JSON.parse(await readFile(root + '/20261026_learning_generation.json', 'utf8'));
if (!generation.source_unchanged || !['quiz', 'flashcards'].every(kind => generation.results[kind]?.verified)) throw new Error('Complete generated outputs required');
const uid = '01ddb1f6-3c93-49d9-9fc2-c21b152561fb', wid = generation.workspace_id;
const qid = generation.results.quiz.output_id, did = generation.results.flashcards.output_id;
const origin = 'http://127.0.0.1:5173', api = 'http://127.0.0.1:8000/api/v1';
const result = { checks: [], errors: [], error_type: null, blocked_writes: [],
  scope: 'Actual generated quiz/cards, real browser and owned workspace. Correct-index fields are used only to intentionally simulate wrong/correct learner submissions. Not real learner performance, independent content grading or a login test.',
  fixture: { user_id: uid, workspace_id: wid, quiz_id: qid, deck_id: did }, failure_only: failureOnly };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, Boolean(passed)); };
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
let browser, page, access, fault = true;
const attemptKeys = [];
async function fingerprint() {
  const hash = createHash('sha256');
  for (const file of ['frontend/src/routes/Transformations.tsx', 'frontend/src/lib/api.ts']) {
    hash.update(file); hash.update(await readFile(file));
  }
  return hash.digest('hex');
}
async function get(route) {
  const response = await fetch(api + route, { headers: { Authorization: 'Bearer ' + access }, signal: AbortSignal.timeout(20000) });
  if (!response.ok) throw new Error('Owned output unavailable');
  return response.json();
}
async function click(text, exact = true) {
  await page.$$eval('[role="dialog"] button', (buttons, { text, exact }) => {
    const button = buttons.find(el => exact ? el.textContent.trim() === text : el.textContent.includes(text));
    if (!button || button.disabled) throw new Error('Expected enabled control missing: ' + text);
    button.click();
  }, { text, exact });
}
async function open(title) {
  await page.waitForFunction(title => [...document.querySelectorAll('p')].some(el => el.textContent === title), { timeout: 25000 }, title);
  await page.$$eval('p', (items, title) => items.find(el => el.textContent === title).closest('button').click(), title);
  await page.waitForSelector('[role="dialog"]', { visible: true });
}
async function answer(quiz, correct) {
  for (let index = 0; index < quiz.questions.length; index++) {
    await page.$$eval('[role="dialog"] p', (items, { index, quiz, correct }) => {
      const question = items.find(el => el.textContent.startsWith('Question ' + (index + 1) + '.'));
      if (!question) throw new Error('Generated question absent');
      const card = question.parentElement.parentElement;
      const buttons = [...card.querySelectorAll('button')];
      const choice = correct ? quiz.questions[index].correct_index : (quiz.questions[index].correct_index + 1) % 4;
      buttons[choice].click();
    }, { index, quiz, correct });
  }
}
result.source_before = await fingerprint();
try {
  const code = `import asyncio;from uuid import UUID;from evaluation.upload_chat_e2e import _auth;from app.db.session import async_engine\nasync def main():\n print(await _auth(UUID('${uid}')))\n await async_engine.dispose()\nasyncio.run(main())`;
  access = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000 }).trim();
  const quiz = await get(`/study/quizzes/${qid}`), deck = await get(`/study/flashcards/${did}`);
  result.baseline = { attempts: quiz.meta.attempts?.length || 0, last_score: quiz.last_score,
    cards: deck.cards.map(c => ({ id: c.id, review_count: c.review_count || 0 })) };
  check('generated_quiz_and_cards_have_three_items', quiz.questions.length === 3 && deck.cards.length === 3);
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage();
  page.on('pageerror', err => result.errors.push(err.name));
  await page.setViewport({ width: 1440, height: 900 });
  await page.evaluateOnNewDocument(({ access, uid, wid }) => {
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, name: 'Synthetic learner', role: 'user' }, accessToken: access }));
    localStorage.setItem('currentWorkspaceId', wid);
    localStorage.setItem('ocr_ink_language', 'en');
    localStorage.setItem('theme', 'light');
  }, { access, uid, wid });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    const attempt = req.method() === 'PATCH' && url.pathname === `/api/v1/study/quizzes/${qid}/attempt`;
    const review = req.method() === 'PATCH' && url.pathname.startsWith(`/api/v1/study/flashcards/${did}/cards/`);
    const local = [origin, 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    if (attempt) attemptKeys.push(JSON.parse(req.postData()).idempotency_key);
    if (attempt && fault) void req.respond({ status: 503, contentType: 'application/json',
      headers: { 'Access-Control-Allow-Origin': origin }, body: JSON.stringify({ detail: 'Labelled submission failure' }) });
    else if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method()) && !attempt && !review) {
      result.blocked_writes.push({ method: req.method(), path: url.pathname }); void req.abort('blockedbyclient');
    } else if (local || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  await page.goto(origin + '/transformations', { waitUntil: 'networkidle2', timeout: 60000 });
  await open(quiz.title);
  check('generated_quiz_unanswered_submit_disabled', await page.$$eval('[role="dialog"] button', items => items.some(el => /questions unanswered/.test(el.textContent) && el.disabled)));
  check('generated_quiz_options_have_separate_rows', await page.$$eval('[role="dialog"] p', items => {
    const questions = items.filter(el => /^Question \d+\./.test(el.textContent));
    return questions.length === 3 && questions.every(el => {
      const rows = [...el.parentElement.parentElement.querySelectorAll('button')].map(button => button.getBoundingClientRect());
      return rows.length === 4 && rows.every((row, index) => row.height > 20 && (!index || row.top >= rows[index - 1].bottom));
    });
  }));
  await answer(quiz, true);
  await answer(quiz, false);
  const failed = page.waitForResponse(res => new URL(res.url()).pathname.endsWith(`/quizzes/${qid}/attempt`) && res.request().method() === 'PATCH');
  await click('Submit');
  check('labelled_submission_failure_observed', (await failed).status() === 503);
  await sleep(300);
  const failedState = await get(`/study/quizzes/${qid}`);
  check('failed_submit_does_not_change_server_attempts', (failedState.meta.attempts?.length || 0) === result.baseline.attempts);
  check('failed_submit_keeps_answers_editable_and_retryable', await page.$$eval('[role="dialog"] button', items => items.some(el => el.textContent.trim() === 'Submit' && !el.disabled)));
  check('failed_submit_does_not_show_saved_result', await page.$eval('[role="dialog"]', el => !/Result:\s*0\/3/.test(el.innerText)));
  await page.screenshot({ path: path.join(output, 'submission-failure.png') });
  if (!failureOnly) {
    fault = false;
    const submitted = page.waitForResponse(res => new URL(res.url()).pathname.endsWith(`/quizzes/${qid}/attempt`) && res.request().method() === 'PATCH');
    await click('Submit');
    check('retry_submission_saved_by_real_api', (await submitted).status() === 200);
    check('retry_retains_same_attempt_idempotency_key', attemptKeys.length === 2 && attemptKeys[0] === attemptKeys[1]);
    const wrong = await get(`/study/quizzes/${qid}`);
    check('intentional_wrong_score_and_one_attempt_persist', wrong.last_score === 0 && wrong.last_total === 3 && wrong.meta.attempts.length === result.baseline.attempts + 1);
    check('server_persists_wrong_answer_vector_and_grading_version', wrong.meta.attempts.at(-1).grading_version === 'server-quiz-grading:v1'
      && JSON.stringify(wrong.meta.attempts.at(-1).answers) === JSON.stringify(quiz.questions.map(q => (q.correct_index + 1) % 4)));
    check('submitted_quiz_displays_result_and_explanations', await page.$eval('[role="dialog"]', (el, explanations) =>
      /Result:\s*0\/3/.test(el.innerText) && explanations.every(text => text && el.innerText.includes(text)), quiz.questions.map(q => q.explanation)));
    await page.screenshot({ path: path.join(output, 'server-graded-quiz.png') });
    await click('Try again');
    await answer(quiz, true);
    const improved = page.waitForResponse(res => new URL(res.url()).pathname.endsWith(`/quizzes/${qid}/attempt`) && res.request().method() === 'PATCH');
    await click('Submit');
    check('new_attempt_saved_by_real_api', (await improved).status() === 200);
    const saved = await get(`/study/quizzes/${qid}`);
    check('improved_score_best_score_and_two_attempts_persist', saved.last_score === 3 && saved.best_score === 3 && saved.meta.attempts.length === result.baseline.attempts + 2);
    check('server_persists_improved_answer_vector', saved.meta.attempts.at(-1).grading_version === 'server-quiz-grading:v1'
      && JSON.stringify(saved.meta.attempts.at(-1).answers) === JSON.stringify(quiz.questions.map(q => q.correct_index)));
    check('new_attempt_uses_new_idempotency_key', attemptKeys[2] && attemptKeys[2] !== attemptKeys[1]);
    await page.keyboard.press('Escape');
    await page.reload({ waitUntil: 'networkidle2' });
    check('score_survives_reload', (await get(`/study/quizzes/${qid}`)).last_score === 3);
    await open(deck.title);
    await click('Click to reveal', false);
    check('real_generated_card_back_is_visible', await page.$eval('[role="dialog"]', (el, back) => el.innerText.includes(back), deck.cards[0].back));
    const reviewed = page.waitForResponse(res => res.request().method() === 'PATCH' && new URL(res.url()).pathname.startsWith(`/api/v1/study/flashcards/${did}/cards/`));
    await click('Remembered');
    check('generated_card_review_saved', (await reviewed).status() === 200);
    const cards = await get(`/study/flashcards/${did}`);
    check('card_review_count_and_due_timestamp_persist', cards.cards[0].review_count === result.baseline.cards[0].review_count + 1 && Boolean(cards.cards[0].next_review_at));
    await page.screenshot({ path: path.join(output, 'generated-card-reviewed.png') });
    result.final = { quiz_attempts: saved.meta.attempts.length, last_score: saved.last_score, total: saved.last_total,
      reviewed_card_id: cards.cards[0].id, review_count: cards.cards[0].review_count };
  }
} catch (error) { result.error_type = error.name; console.log('Browser stopped', error.name, String(error.message).slice(0, 150)); }
finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.checks.every(c => c.passed) && result.source_before === result.source_after;
  await writeFile(path.join(output, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, failures: result.checks.filter(c => !c.passed).length, error_type: result.error_type }));
}
process.exitCode = result.passed ? 0 : 1;
