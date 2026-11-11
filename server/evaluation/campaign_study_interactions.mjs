import './legacy_frontend_guard.mjs';
// Actual Học ngay interactions on labelled manual lifecycle fixtures, no generation.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
const extraOnly = process.argv[3] === '--extra-progress-only';
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const root = 'server/evaluation/results/final_verification_campaign';
const output = path.resolve(root, label);
await mkdir(output);
const prior = JSON.parse(await readFile(root + '/20261025_study_lifecycle/api.json', 'utf8'));
if (prior.error_type || !prior.fixture.quiz_id) throw new Error('Completed owned lifecycle fixture required');
const fixture = prior.fixture, uid = fixture.user_ids.UO, wid = fixture.workspace_id;
const origin = 'http://127.0.0.1:5173', api = 'http://127.0.0.1:8000/api/v1';
const secrets = [], result = { checks: [], views: [], errors: [], requests: [], blocked_writes: [], error_type: null,
  fixture, scope: 'Real browser rendering/interactions on API-created manual artifacts and explicitly seeded quiz/deck. No generation, independent content judgment, playback/audio fidelity, notebook enrichment or research claim.' };
const check = (name, passed, cases, facts = {}) => { result.checks.push({ name, passed: Boolean(passed), case_ids: cases, ...facts }); console.log(name, passed ? 'PASS' : 'FAIL'); };
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
let browser, page, access, phase = 'setup';
async function fingerprint() {
  const hash = createHash('sha256');
  for (const file of ['frontend/src/routes/Transformations.tsx', 'frontend/src/components/study/ArtifactViewer.tsx', 'frontend/src/lib/api.ts']) {
    hash.update(file); hash.update(await readFile(file));
  }
  return hash.digest('hex');
}
async function get(route) {
  const response = await fetch(api + route, { headers: { Authorization: 'Bearer ' + access }, signal: AbortSignal.timeout(15000) });
  if (!response.ok) throw new Error('Owned fixture read failed');
  return response.json();
}
async function clickText(text, exact = true) {
  await page.$$eval('[role="dialog"] button', (buttons, { text, exact }) => {
    const button = buttons.find(el => exact ? el.textContent.trim() === text : el.textContent.includes(text));
    if (!button) throw new Error('Expected control not present: ' + text);
    button.click();
  }, { text, exact });
}
async function open(title) {
  await page.waitForFunction(title => [...document.querySelectorAll('p')].some(el => el.textContent === title), { timeout: 25000 }, title);
  await page.$$eval('p', (items, title) => {
    const el = items.find(el => el.textContent === title)?.closest('button');
    if (!el) throw new Error('Expected owned result not found');
    el.click();
  }, title);
  await page.waitForSelector('[role="dialog"]', { visible: true, timeout: 10000 });
  await sleep(150);
}
async function close() {
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => !document.querySelector('[role="dialog"]'), { timeout: 5000 });
}
async function fill(text) {
  await page.$eval('[role="dialog"] textarea', (el, value) => {
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  }, text);
}
async function saveProgress(text, aid, predicate) {
  const response = page.waitForResponse(res => new URL(res.url()).pathname === `/api/v1/study/artifacts/${aid}/progress` && res.request().method() === 'PATCH', { timeout: 10000 });
  await clickText(text);
  const status = (await response).status();
  const loaded = await get(`/study/artifacts/${aid}`);
  return { passed: status === 200 && predicate(loaded.meta.learning_progress), progress: loaded.meta.learning_progress };
}
result.source_before = await fingerprint();
try {
  const code = `import asyncio; from uuid import UUID; from evaluation.upload_chat_e2e import _auth; from app.db.session import async_engine\nasync def main():\n print(await _auth(UUID('${uid}')))\n await async_engine.dispose()\nasyncio.run(main())`;
  access = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000 }).trim();
  secrets.push(access);
  result.labelled_fixture_progress_reset = [];
  for (const kind of extraOnly ? ['study_plan', 'exam_outline'] : ['faq', 'case_study', 'mock_exam']) {
    const aid = fixture.artifacts[kind].id;
    const before = await get(`/study/artifacts/${aid}`);
    const response = await fetch(api + `/study/artifacts/${aid}/progress`, { method: 'PATCH',
      headers: { Authorization: 'Bearer ' + access, 'Content-Type': 'application/json' }, body: JSON.stringify({ progress: {} }) });
    if (!response.ok) throw new Error('Owned manual fixture reset unavailable');
    result.labelled_fixture_progress_reset.push({ kind, artifact_id: aid, prior_progress: before.meta.learning_progress || {} });
  }
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage();
  page.on('pageerror', error => result.errors.push({ phase, type: error.name }));
  await page.evaluateOnNewDocument(({ access, uid, wid }) => {
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, name: 'Disposable Study interaction', role: 'user' }, accessToken: access }));
    localStorage.setItem('currentWorkspaceId', wid);
    if (!localStorage.getItem('ocr_ink_language')) localStorage.setItem('ocr_ink_language', 'en');
  }, { access, uid, wid });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    const local = [origin, 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    const allowed = req.method() === 'PATCH' && /^\/api\/v1\/study\/(artifacts\/[\w-]+\/progress|quizzes\/[\w-]+\/attempt|flashcards\/[\w-]+\/cards\/[^/]+)$/.test(url.pathname)
      || extraOnly && req.method() === 'POST' && ['study_plan', 'exam_outline'].some(kind => url.pathname === `/api/v1/study/artifacts/${fixture.artifacts[kind].id}/export`);
    if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method()) && !allowed) {
      result.blocked_writes.push({ phase, method: req.method(), path: url.pathname }); void req.abort('blockedbyclient');
    } else if (local || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  page.on('response', response => {
    if (!['GET', 'OPTIONS'].includes(response.request().method())) result.requests.push({ phase, method: response.request().method(), path: new URL(response.url()).pathname, status: response.status() });
  });
  if (!extraOnly) for (const [device, width, height, locale, theme] of [['desktop', 1440, 900, 'en', 'light'], ['mobile', 390, 844, 'vi', 'dark']]) {
    await page.setViewport({ width, height });
    await page.goto(origin + '/transformations', { waitUntil: 'networkidle2', timeout: 60000 });
    await page.evaluate(({ locale, theme }) => { localStorage.setItem('ocr_ink_language', locale); localStorage.setItem('theme', theme); }, { locale, theme });
    await page.reload({ waitUntil: 'networkidle2', timeout: 60000 });
    for (const [kind, item] of Object.entries(fixture.artifacts)) {
      phase = device + '_' + kind;
      try {
        await open(item.title);
        const geometry = await page.evaluate(() => {
          const el = document.querySelector('[role="dialog"]'), r = el.getBoundingClientRect();
          return { fits: r.left >= 0 && r.right <= innerWidth+1 && r.top >= 0 && r.bottom <= innerHeight+1,
            centered: Math.abs((r.left+r.right)/2-innerWidth/2) < 2 && Math.abs((r.top+r.bottom)/2-innerHeight/2) < 2,
            text_length: el.innerText.length, tables: el.querySelectorAll('table').length, svg: el.querySelectorAll('svg[role="img"]').length,
            video_tab: [...el.querySelectorAll('button,[role="tab"]')].some(button => button.textContent.trim().toLowerCase() === 'video'),
            raw_markdown: /\*\*Alfa\*\*/.test(el.innerText) };
        });
        result.views.push({ device, kind, ...geometry });
        check(phase + '_modal_fits_and_content', geometry.fits && geometry.centered && geometry.text_length > 75, ['STUDY-15', 'FE-09']);
        if (['study_plan', 'exam_outline'].includes(kind)) check(phase + '_no_video_tab', !geometry.video_tab, ['STUDY-15', kind === 'study_plan' ? 'TASK-PLAN-03' : 'TASK-OUTLINE-03']);
        if (['key_concepts', 'compare_sources'].includes(kind)) check(phase + '_has_real_table', geometry.tables > 0, [kind === 'key_concepts' ? 'TASK-CONCEPT-03' : 'TASK-COMPARE-03']);
        if (kind === 'summary') check(phase + '_markdown_formatted', !geometry.raw_markdown && await page.$('[role="dialog"] strong') !== null, ['TASK-SUM-03']);
        if (kind === 'mind_map') {
          check(phase + '_diagram_nonblank', geometry.svg > 0, ['TASK-MAP-02']);
          const zoomIn = locale === 'en' ? 'Zoom in mind map' : 'Phóng to mind map';
          const reset = locale === 'en' ? 'Reset zoom' : 'Đặt lại độ thu phóng';
          await page.click(`[role="dialog"] button[aria-label="${zoomIn}"]`);
          check(phase + '_zoom_changes_then_resets', await page.$eval(`[role="dialog"] button[aria-label="${reset}"]`, el => el.textContent.trim() === '115%'), ['TASK-MAP-02']);
          await page.click(`[role="dialog"] button[aria-label="${reset}"]`);
        }
        await page.screenshot({ path: path.join(output, phase + '.png') });
        await close();
        check(phase + '_escape_closes', true, ['STUDY-15', 'FE-10']);
      } catch (error) {
        check(phase + '_interaction_completed', false, ['STUDY-15'], { error_type: error.name, message: String(error.message).slice(0, 150) });
        await page.keyboard.press('Escape').catch(() => {});
      }
    }
  }
  await page.setViewport({ width: 1440, height: 900 });
  if (extraOnly) await page.goto(origin + '/transformations', { waitUntil: 'networkidle2', timeout: 60000 });
  await page.evaluate(() => { localStorage.setItem('ocr_ink_language', 'en'); localStorage.setItem('theme', 'light'); });
  await page.reload({ waitUntil: 'networkidle2' });
  if (!extraOnly) {
  phase = 'faq_interaction';
  await open(fixture.artifacts.faq.title);
  check('faq_answer_hidden_before_reveal', !await page.$eval('[role="dialog"]', el => el.innerText.includes('Reference answer')), ['TASK-FAQ-02']);
  await fill('Synthetic answer: three steps.');
  await clickText('Show hint');
  check('faq_hint_before_answer', await page.$eval('[role="dialog"]', el => el.innerText.includes('Đếm số bước') && !el.innerText.includes('Reference answer')), ['TASK-FAQ-02']);
  await clickText('Compare answer');
  check('faq_reveal_answer', await page.$eval('[role="dialog"]', el => el.innerText.includes('Ba bước.')), ['TASK-FAQ-02']);
  let saved = await saveProgress('Save progress', fixture.artifacts.faq.id, progress => progress.answers?.['faq-0'] === 'Synthetic answer: three steps.' && progress.revealed_answers?.['faq-0']);
  check('faq_progress_saved', saved.passed, ['TASK-FAQ-04']);
  await close(); await page.reload({ waitUntil: 'networkidle2' }); await open(fixture.artifacts.faq.title);
  check('faq_draft_reload', await page.$eval('[role="dialog"] textarea', el => el.value === 'Synthetic answer: three steps.'), ['TASK-FAQ-04']);
  await close();
  phase = 'case_interaction'; await open(fixture.artifacts.case_study.title);
  await fill('Synthetic decision: read source before comparing the three steps.');
  await clickText('Show hints');
  saved = await saveProgress('Save response', fixture.artifacts.case_study.id, progress => progress.response?.startsWith('Synthetic decision:'));
  check('case_response_persisted', saved.passed, ['TASK-CASE-03', 'TASK-CASE-04']);
  await close();
  phase = 'exam_interaction'; await open(fixture.artifacts.mock_exam.title);
  check('exam_two_sections_and_hidden_answers', await page.$eval('[role="dialog"]', el => /phần i\b/i.test(el.innerText) && /phần ii\b/i.test(el.innerText) && !el.innerText.includes('Answers and grading guide')), ['TASK-EXAM-02']);
  await clickText('B', false);
  await fill('Synthetic essay response: read the source and compare.');
  saved = await saveProgress('Submit and view answers', fixture.artifacts.mock_exam.id, progress => progress.submitted === true && Object.values(progress.answers || {}).includes('Synthetic essay response: read the source and compare.'));
  check('exam_submit_and_persist_all_answers', saved.passed, ['TASK-EXAM-02', 'TASK-EXAM-04']);
  check('exam_complete_answer_key_visible', await page.$eval('[role="dialog"]', el => el.innerText.includes('Answers and grading guide') && el.querySelectorAll('table').length > 0), ['TASK-EXAM-02', 'TASK-EXAM-04']);
  await close();
  phase = 'quiz_interaction'; await open('Labelled lifecycle quiz');
  const submit = await page.$$eval('[role="dialog"] button', buttons => buttons.find(el => el.textContent.includes('questions unanswered'))?.disabled);
  check('quiz_unanswered_cannot_submit', submit === true, ['TASK-QUIZ-02']);
  await page.$$eval('[role="dialog"] button', buttons => buttons.filter(el => el.textContent.trim() === 'BThree').forEach(el => el.click()));
  const attempt = page.waitForResponse(res => new URL(res.url()).pathname === `/api/v1/study/quizzes/${fixture.quiz_id}/attempt` && res.request().method() === 'PATCH', { timeout: 10000 });
  await clickText('Submit');
  check('quiz_live_submission_success', (await attempt).status() === 200, ['TASK-QUIZ-02']);
  const quiz = await get(`/study/quizzes/${fixture.quiz_id}`);
  check('quiz_server_saved_three_of_three', quiz.last_score === 3 && quiz.last_total === 3, ['TASK-QUIZ-02', 'TASK-QUIZ-04']);
  await close();
  phase = 'cards_interaction'; await open('Labelled lifecycle cards');
  await clickText('Click to reveal', false);
  check('flashcard_flip_reveals_back', await page.$eval('[role="dialog"]', el => el.innerText.includes('Synthetic answer 0')), ['TASK-CARD-02']);
  const review = page.waitForResponse(res => res.request().method() === 'PATCH' && /\/study\/flashcards\/.*\/cards\//.test(new URL(res.url()).pathname), { timeout: 10000 });
  await clickText('Remembered');
  check('flashcard_live_review_success', (await review).status() === 200, ['TASK-CARD-02', 'TASK-CARD-04']);
  await clickText('Next');
  check('flashcard_next_preserves_new_front', await page.$eval('[role="dialog"]', el => el.innerText.includes('Alfa question 1') && !el.innerText.includes('Synthetic answer 0')), ['TASK-CARD-02']);
  await close();
  } else {
    const cdp = await page.createCDPSession();
    const downloadDir = path.join(output, 'downloads');
    await mkdir(downloadDir);
    await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: downloadDir, eventsEnabled: true });
    for (const kind of ['study_plan', 'exam_outline']) {
      phase = kind + '_progress_and_download';
      const item = fixture.artifacts[kind];
      await open(item.title);
      if (kind === 'study_plan') await clickText('Read the source.');
      else await page.click('[role="dialog"] button[aria-label="Mark as mastered"]');
      const saved = await saveProgress('Save progress', item.id, progress => kind === 'study_plan'
        ? progress.completed_tasks?.['0-0'] === true : progress.mastered_topics?.['topic-0'] === true);
      check(kind+'_tick_save_matches_server', saved.passed, [kind === 'study_plan' ? 'TASK-PLAN-04' : 'TASK-OUTLINE-04']);
      await close(); await page.reload({ waitUntil: 'networkidle2' }); await open(item.title);
      const persisted = await page.$eval('[role="dialog"]', (el, kind) => kind === 'study_plan'
        ? [...el.querySelectorAll('button')].some(button => button.textContent.includes('Read the source.') && button.querySelector('span.line-through'))
        : el.querySelector('button[aria-label="Unmark as mastered"]') !== null, kind);
      check(kind+'_progress_survives_browser_reload', persisted, [kind === 'study_plan' ? 'TASK-PLAN-04' : 'TASK-OUTLINE-04']);
      let escaped = false;
      for (let index=0; index<14; index++) {
        await page.keyboard.press('Tab');
        if (!await page.evaluate(() => !!document.activeElement?.closest('[role="dialog"]'))) escaped = true;
      }
      check(kind+'_tab_focus_remains_in_modal', !escaped, ['FE-10', 'STUDY-15']);
      const priorFiles = new Set(await readdir(downloadDir));
      const completed = new Promise((resolve,reject) => {
        const timer = setTimeout(() => reject(new Error('Browser download timed out')), 15000);
        cdp.on('Browser.downloadProgress', event => { if (event.state === 'completed') {clearTimeout(timer); resolve();} });
      });
      await page.click('[role="dialog"] button[aria-label="Download result"]');
      await completed;
      const newFiles = (await readdir(downloadDir)).filter(file => !priorFiles.has(file) && file.endsWith('.md'));
      if (newFiles.length !== 1) throw new Error('Exactly one new Markdown browser download expected');
      const data = await readFile(path.join(downloadDir, newFiles[0]));
      check(kind+'_browser_download_matches_original', createHash('sha256').update(data).digest('hex') === item.content_sha256,
        [kind === 'study_plan' ? 'TASK-PLAN-04' : 'TASK-OUTLINE-04', 'MEDIA-15'], { downloaded_filename: newFiles[0] });
      await close();
    }
  }
} catch (error) {
  result.error_type = error.name;
  result.error_message = String(error.message).slice(0, 200);
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
} finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.source_before === result.source_after && result.checks.every(row => row.passed);
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret output guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
  console.log(JSON.stringify({ checks: result.checks.length, failures: result.checks.filter(row => !row.passed).length, error_type: result.error_type, views: result.views.length }));
}
process.exitCode = result.passed ? 0 : 1;
