// Real generated outline: mastery toggles, API save, reload and desktop/mobile layout.
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[A-Za-z0-9_-]+$/.test(label)) throw new Error('New evidence label required');
const root = 'server/evaluation/results/final_verification_campaign';
const output = path.resolve(root, label); await mkdir(output);
const generationPath = process.argv[3] || root + '/20261026_all_tasks_live_v1.json';
const generation = JSON.parse(await readFile(generationPath, 'utf8'));
const retry = generation.final;
const run = generation.results?.exam_outline || (retry?.artifact_type === 'exam_outline' ? {
  run_id: generation.run_id, output_id: retry.result?.output_id, status: retry.status,
  verified: generation.output_verified === true,
} : null);
if (!generation.source_unchanged || !run?.verified || run.status !== 'DONE' || !run.output_id) throw new Error('Stable generated outline required');
const uid = '01ddb1f6-3c93-49d9-9fc2-c21b152561fb', wid = generation.workspace_id || retry?.workspace_id, aid = run.output_id;
const origin = 'http://127.0.0.1:5173', api = 'http://127.0.0.1:8000/api/v1';
const result = { scope: 'Generated outline browser progress/save/reload on a synthetic learner. Not expert content assessment or all playback controls.',
  fixture: { artifact_id: aid, run_id: run.run_id, workspace_id: wid }, generation_receipt: generationPath, checks: [], errors: [], blocked_writes: [] };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, Boolean(passed)); };
let browser, first, access;
const get = async () => { const res = await fetch(`${api}/study/artifacts/${aid}`, { headers: { Authorization: 'Bearer ' + access } }); if (!res.ok) throw new Error('Owned outline read failed'); return res.json(); };
try {
  const code = `import asyncio;from uuid import UUID;from evaluation.upload_chat_e2e import _auth;from app.db.session import async_engine\nasync def main():\n print(await _auth(UUID('${uid}')))\n await async_engine.dispose()\nasyncio.run(main())`;
  access = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 45000 }).trim();
  first = await get();
  const topics = first.meta.render_payload.exam_outline.topics;
  if (!topics.length) throw new Error('Structured outline topics required');
  result.outline_snapshot = { artifact_type: first.artifact_type, topics: topics.map(topic => ({ title: topic.title,
    priority: topic.priority, weight_percent: topic.weight_percent,
    complete_fields: ['knowledge', 'question_types', 'common_errors', 'review_method', 'mastery_check'].every(key => typeof topic[key] === 'string' && topic[key].trim()) })) };
  check('structured_outline_has_prioritized_topics_not_an_exam', first.artifact_type === 'exam_outline' && topics.length >= 5 && topics.length <= 10
    && result.outline_snapshot.topics.every(topic => topic.title && topic.priority && Number.isFinite(topic.weight_percent) && topic.complete_fields)
    && !first.meta.render_payload.lesson_video && !/^#{1,4}\s*(?:Câu|Question)\s+\d+/im.test(first.content_markdown));
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  for (const view of [{ name: 'desktop', width: 1440, height: 900, locale: 'en' }, { name: 'mobile', width: 390, height: 844, locale: 'vi' }]) {
    const page = await browser.newPage(); await page.setViewport(view);
    page.on('pageerror', error => result.errors.push(error.name));
    await page.evaluateOnNewDocument(({ uid, wid, access, view }) => {
      localStorage.setItem('accessToken', access); localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, role: 'user', name: 'Synthetic outline review' }, accessToken: access }));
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
    const open = async () => { await page.goto(`${origin}/transformations?tab=exam_outline&run=${run.run_id}`, { waitUntil: 'networkidle2', timeout: 60000 }); await page.waitForSelector('[role="dialog"] article header button', { visible: true, timeout: 30000 }); };
    await open();
    check(view.name + '_all_topic_titles_without_video_tab', await page.$eval('[role="dialog"]', (el, titles) => titles.every(title => [...el.querySelectorAll('h3')].some(h => h.textContent.trim() === title)) && ![...el.querySelectorAll('[role="tab"]')].some(tab => /video/i.test(tab.textContent)), topics.map(t => t.title)));
    check(view.name + '_bullets_and_labels_not_raw_or_repeated', await page.$$eval('[role="dialog"] article', (articles, expected) =>
      articles.length === expected && articles.every(article => {
        const bullets = [...article.querySelectorAll('li')];
        return bullets.length > 0 && bullets.every(li => {
          const text = li.innerText.trim();
          return text.length > 0 && !/\*\*|^\s*#{1,6}\s|^\s*-\s*\[[ x]\]/im.test(text)
            && !/^(?:Kiến thức cần làm chủ|Dạng câu hỏi|Lỗi thường gặp|Cách ôn|Tự xác nhận|Knowledge(?: to master)?|Question types|Common errors|Review method|Mastery check)\s*:/i.test(text);
        });
      }), topics.length));
    const firstTopicHasMath = Object.values(topics[0]).some(value => typeof value === 'string' && /\$[^$\n]+\$/.test(value));
    check(view.name + '_source_math_is_rendered_without_literal_delimiters', await page.$eval('[role="dialog"] article', (el, hasMath) =>
      (!hasMath || el.querySelectorAll('.katex').length > 0) && !/\$[xy](?:\^|\$)/.test(el.innerText), firstTopicHasMath));
    check(view.name + '_rendered_math_fits_its_topic_list', await page.$eval('[role="dialog"] article', el =>
      [...el.querySelectorAll('li .katex')].every(math => { const box = math.getBoundingClientRect(), parent = math.closest('li').getBoundingClientRect(); return box.left >= parent.left - 1 && box.right <= parent.right + 1; })));
    check(view.name + '_last_topic_last_bullet_is_reachable', await page.$$eval('[role="dialog"] article', articles => {
      const article = articles.at(-1), list = article?.querySelector('div.overflow-y-auto'), bullet = article?.querySelector('li:last-child');
      if (!article || !list || !bullet) return false;
      article.scrollIntoView({ block: 'center' }); list.scrollTop = list.scrollHeight;
      const last = [...list.querySelectorAll('li')].at(-1), box = last?.getBoundingClientRect(), viewport = list.getBoundingClientRect();
      return box && last.textContent.trim().length > 10 && box.bottom <= viewport.bottom + 1 && box.bottom > viewport.top;
    }));
    const previous = Boolean((await get()).meta.learning_progress?.mastered_topics?.['topic-0']);
    await page.click('[role="dialog"] article header button');
    check(view.name + '_local_toggle_does_not_save_implicitly', Boolean((await get()).meta.learning_progress?.mastered_topics?.['topic-0']) === previous);
    const saving = page.waitForResponse(res => res.request().method() === 'PATCH' && new URL(res.url()).pathname === `/api/v1/study/artifacts/${aid}/progress`, { timeout: 15000 });
    await page.$$eval('[role="dialog"] button', (buttons, locale) => { const button = buttons.find(el => el.textContent.trim() === (locale === 'en' ? 'Save progress' : 'Lưu tiến độ')); if (!button) throw new Error('Save absent'); button.click(); }, view.locale);
    check(view.name + '_progress_saved_through_real_api', (await saving).status() === 200);
    const saved = await get();
    check(view.name + '_exact_mastery_map_and_content_persisted', saved.meta.learning_progress.kind === 'exam_outline' && Boolean(saved.meta.learning_progress.mastered_topics['topic-0']) === !previous && saved.content_markdown === first.content_markdown);
    await open();
    check(view.name + '_reload_restores_mastery_toggle', await page.$eval('[role="dialog"] article header button', (button, expected) => button.getAttribute('aria-label') === expected, view.locale === 'en' ? (!previous ? 'Unmark as mastered' : 'Mark as mastered') : (!previous ? 'Bỏ đánh dấu đã làm chủ' : 'Đánh dấu đã làm chủ')));
    await page.screenshot({ path: path.join(output, view.name + '.png') }); await page.close();
  }
} catch (error) { result.error_type = error.name; console.log(error.name, error.message.slice(0, 150)); }
finally {
  if (browser) await browser.close();
  if (first && access) {
    const restore = await fetch(`${api}/study/artifacts/${aid}/progress`, { method: 'PATCH', headers: { Authorization: 'Bearer ' + access, 'Content-Type': 'application/json' }, body: JSON.stringify({ progress: first.meta.learning_progress || {} }) });
    check('original_progress_restored', restore.ok && JSON.stringify((await get()).meta.learning_progress) === JSON.stringify(first.meta.learning_progress || {}));
  }
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.checks.length === 20 && result.checks.every(c => c.passed);
  await writeFile(path.join(output, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length }));
}
process.exitCode = result.passed ? 0 : 1;
