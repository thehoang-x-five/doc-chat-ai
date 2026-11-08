// Real generated study-plan checklist and persistence; deliberately synthetic practice.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[A-Za-z0-9_-]+$/.test(label)) throw new Error('New label required');
const root = 'server/evaluation/results/final_verification_campaign';
const output = path.resolve(root, label); await mkdir(output);
const generation = JSON.parse(await readFile(root + '/20261026_remaining_tasks_live_v3.json', 'utf8'));
const run = generation.results.study_plan;
if (!generation.source_unchanged || !run.verified) throw new Error('Generated plan required');
const uid = '01ddb1f6-3c93-49d9-9fc2-c21b152561fb', wid = generation.workspace_id, aid = run.output_id;
const origin = 'http://127.0.0.1:5173', api = 'http://127.0.0.1:8000/api/v1';
const result = { scope: 'Actual generated plan, browser checklist/save/reload and API persistence. Synthetic learner; no mastery gain or independent educational utility claim.',
  checks: [], errors: [], blocked_writes: [], fixture: { user_id: uid, artifact_id: aid, run_id: run.run_id } };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, Boolean(passed)); };
let browser;
try {
  const code = `import asyncio;from uuid import UUID;from evaluation.upload_chat_e2e import _auth;from app.db.session import async_engine\nasync def main():\n print(await _auth(UUID('${uid}')))\n await async_engine.dispose()\nasyncio.run(main())`;
  const access = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 45000 }).trim();
  const get = async () => { const res = await fetch(`${api}/study/artifacts/${aid}`, { headers: { Authorization: 'Bearer ' + access } }); if (!res.ok) throw new Error('Owned plan read failed'); return res.json(); };
  const first = await get(), days = first.meta.render_payload.study_schedule.days;
  const tasks = days.flatMap(day => day.tasks.filter(task => task.kind !== 'reference'));
  const activityKeys = days.flatMap((day, di) => day.tasks.flatMap((task, ti) => task.text && task.kind !== 'reference' ? [`${di}-${ti}`] : []));
  const taskText = days[0].tasks[0].text;
  result.plan_snapshot = { artifact_type: first.artifact_type, content_sha256: createHash('sha256').update(first.content_markdown).digest('hex'),
    days: days.map(day => ({ title: day.title, duration_minutes: day.duration_minutes, activity_count: day.tasks.filter(task => task.kind !== 'reference' && task.text).length,
      reference_count: day.tasks.filter(task => task.kind === 'reference').length, deliverable_count: day.tasks.filter(task => task.kind === 'deliverable' && task.text).length })) };
  check('seven_structured_days_with_objective_duration_activities_deliverable_not_video', first.artifact_type === 'study_plan'
    && !first.meta.render_payload.lesson_video && days.length === 7 && days.every(day => day.title && day.objective && day.duration_minutes > 0
      && day.duration_minutes <= 60 && day.tasks.some(task => task.kind === 'deliverable' && task.text)));
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  for (const view of [{ name: 'desktop', width: 1440, height: 900, locale: 'en' }, { name: 'mobile', width: 390, height: 844, locale: 'vi' }]) {
    const page = await browser.newPage();
    page.on('pageerror', error => result.errors.push(error.name));
    await page.setViewport(view);
    await page.evaluateOnNewDocument(({ uid, wid, access, view }) => {
      localStorage.setItem('accessToken', access);
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, role: 'user', name: 'Synthetic plan review' }, accessToken: access }));
      localStorage.setItem('currentWorkspaceId', wid); localStorage.setItem('ocr_ink_language', view.locale);
    }, { uid, wid, access, view });
    await page.setRequestInterception(true);
    page.on('request', req => {
      const url = new URL(req.url());
      if (!['GET', 'HEAD', 'OPTIONS'].includes(req.method()) && !(req.method() === 'PATCH' && url.pathname === `/api/v1/study/artifacts/${aid}/progress`)) {
        result.blocked_writes.push({ method: req.method(), path: url.pathname }); void req.abort('blockedbyclient');
      } else if ([origin, 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin) || ['blob:', 'data:'].includes(url.protocol)) void req.continue();
      else void req.abort('blockedbyclient');
    });
    const open = async () => { await page.goto(`${origin}/transformations?tab=study_plan&run=${run.run_id}`, { waitUntil: 'networkidle2', timeout: 60000 }); await page.waitForSelector('[role="dialog"]', { visible: true, timeout: 30000 }); };
    const progressMatches = async () => {
      const completed = (await get()).meta.learning_progress?.completed_tasks || {};
      const expected = Math.round(100 * activityKeys.filter(key => completed[key]).length / activityKeys.length);
      return page.$eval('[role="dialog"]', (el, expected) => {
        const section = [...el.querySelectorAll('section')].find(section => [...section.querySelectorAll('p')].some(p => ['Plan progress', 'Tiến độ kế hoạch'].includes(p.textContent.trim())));
        const percent = section && [...section.querySelectorAll('span')].find(span => /^\d+%$/.test(span.textContent.trim()));
        return percent?.textContent.trim() === `${expected}%`;
      }, expected);
    };
    await open();
    check(view.name + '_all_activity_buttons_present_without_video_tab', await page.$eval('[role="dialog"]', (el, tasks) => {
      const buttons = [...el.querySelectorAll('button')];
      return tasks.every(task => buttons.some(button => button.textContent.trim() === task.text)) && ![...el.querySelectorAll('[role="tab"]')].some(tab => /video/i.test(tab.textContent));
    }, tasks));
    check(view.name + '_source_answers_are_not_progress_buttons', await page.$eval('[role="dialog"]', (el, references) =>
      references.every(text => ![...el.querySelectorAll('button')].some(button => button.textContent.trim() === text)),
    days.flatMap(day => day.tasks.filter(task => task.kind === 'reference').map(task => task.text))));
    const previous = Boolean((await get()).meta.learning_progress?.completed_tasks?.['0-0']);
    await page.$$eval('[role="dialog"] button', (buttons, text) => { const button = buttons.find(el => el.textContent.trim() === text); if (!button) throw new Error('Expected task absent'); button.click(); }, taskText);
    const saving = page.waitForResponse(res => res.request().method() === 'PATCH' && new URL(res.url()).pathname === `/api/v1/study/artifacts/${aid}/progress`, { timeout: 15000 });
    await page.$$eval('[role="dialog"] button', (buttons, locale) => { const button = buttons.find(el => el.textContent.trim() === (locale === 'en' ? 'Save progress' : 'Lưu tiến độ')); if (!button) throw new Error('Expected save absent'); button.click(); }, view.locale);
    check(view.name + '_real_progress_api_accepts', (await saving).status() === 200);
    check(view.name + '_exact_task_state_persisted', Boolean((await get()).meta.learning_progress.completed_tasks['0-0']) === !previous);
    check(view.name + '_progress_denominator_counts_only_nonempty_activities', await progressMatches());
    await open();
    check(view.name + '_reload_keeps_checkbox_state', await page.$$eval('[role="dialog"] button', (buttons, { text, expected }) => {
      const button = buttons.find(el => el.textContent.trim() === text); return Boolean(button?.querySelector('span.line-through')) === expected;
    }, { text: taskText, expected: !previous }));
    check(view.name + '_reload_keeps_server_progress_percentage', await progressMatches());
    await page.screenshot({ path: path.join(output, view.name + '.png') });
    await page.close();
  }
} catch (error) { result.error_type = error.name; console.log(error.name, error.message.slice(0, 150)); }
finally {
  if (browser) await browser.close();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.checks.length === 15 && result.checks.every(c => c.passed);
  await writeFile(path.join(output, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, failures: result.checks.filter(c => !c.passed).length }));
}
process.exitCode = result.passed ? 0 : 1;
