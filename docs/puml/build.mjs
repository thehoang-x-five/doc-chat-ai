import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { buildVietnameseTheoryNotes } from './node-theory.vi.mjs';

const directory = dirname(fileURLToPath(import.meta.url));
const archifyRoot = process.env.ARCHIFY_ROOT || resolve(directory, '../../../archify');
const cli = join(archifyRoot, 'archify', 'bin', 'archify.mjs');
if (!existsSync(cli)) {
  throw new Error(`Không tìm thấy Archify CLI tại ${cli}. Đặt ARCHIFY_ROOT tới thư mục repo archify.`);
}

const sources = readdirSync(directory)
  .filter(name => /\.(architecture|workflow)\.json$/.test(name))
  .sort();
if (!sources.length) throw new Error('Không có sơ đồ JSON để render.');

const mobileStyle = `<style id="thedocai-mobile-layout">
@media (max-width: 700px) {
  html, body { max-width: 100vw; overflow-x: hidden; }
  .container { width: 100% !important; max-width: 100% !important; }
  .toolbar { position: relative; top: auto; right: auto; width: calc(100vw - 2rem); max-width: calc(100vw - 2rem); flex-wrap: wrap; justify-content: flex-start; margin: 0 0 1rem; }
  .header, html[data-preset="signal-flow"] .header,
  html[data-preset="blueprint"] .header, html[data-preset="editorial"] .header { padding-right: 0; }
  .header-row { flex-wrap: wrap; }
  .header-row::after { margin-left: 0; }
  h1 { max-width: calc(100vw - 4rem); white-space: normal; overflow-wrap: anywhere; }
  .diagram-container { overflow-x: auto; }
}
</style>`;

function safeInlineJson(value) {
  return JSON.stringify(value).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026');
}

const vietnameseNotesStyle = `<style id="thedocai-node-notes-style">
.thedocai-node-note { margin-top:.7rem; padding:.72rem .8rem; border:1px solid color-mix(in srgb,var(--backend-stroke) 45%,transparent); background:color-mix(in srgb,var(--panel-bg,#101923) 88%,var(--backend-stroke) 12%); border-radius:.4rem; display:grid; gap:.45rem; max-height:55vh; overflow-y:auto; }
.thedocai-node-note[hidden] { display:none; }
.thedocai-node-note-eyebrow { color:var(--backend-stroke); font-size:.67rem; font-weight:700; text-transform:uppercase; letter-spacing:.06em; }
.thedocai-node-note p { margin:0; color:var(--text-primary,#e8eef4); font-size:.78rem; line-height:1.55; }
.thedocai-node-note-detail { color:var(--text-muted,#a8b5c2) !important; }
.thedocai-node-note dl { display:grid; grid-template-columns:1fr; gap:.12rem; margin:0; font-size:.74rem; line-height:1.5; }
.thedocai-node-note dt { margin-top:.36rem; color:var(--text-muted,#a8b5c2); font-weight:700; }
.thedocai-node-note dd { margin:0 0 .22rem; color:var(--text-primary,#e8eef4); overflow-wrap:anywhere; }
</style>`;

function vietnameseNotesScript(notes) {
  return `<script id="thedocai-node-notes-data" type="application/json">${safeInlineJson(notes)}</script>
<script id="thedocai-node-notes-runtime">
(function () {
  var source = document.getElementById('thedocai-node-notes-data');
  var semanticId = document.getElementById('focus-id');
  var passportMeta = document.getElementById('focus-passport-meta');
  if (!source || !semanticId || !passportMeta) return;
  var notes = JSON.parse(source.textContent || '{}');
  var section = document.createElement('section');
  section.className = 'thedocai-node-note';
  section.hidden = true;
  section.setAttribute('aria-live', 'polite');
  section.innerHTML = '<span class="thedocai-node-note-eyebrow">Giải thích lý thuyết và logic</span>' +
    '<dl><dt>Node làm gì?</dt><dd data-note="purpose"></dd>' +
    '<dt>Cơ chế</dt><dd data-note="mechanism"></dd>' +
    '<dt>Vì sao cần?</dt><dd data-note="why"></dd>' +
    '<dt>Bảo đảm / rủi ro</dt><dd data-note="guarantee"></dd>' +
    '<dt>Thuộc khu vực</dt><dd data-note="area"></dd>' +
    '<dt>Nhận từ</dt><dd data-note="inputs"></dd><dt>Chuyển đến</dt><dd data-note="outputs"></dd>' +
    '<dt>Chế độ xem</dt><dd data-note="views"></dd></dl>';
  passportMeta.insertAdjacentElement('afterend', section);

  function setValue(name, value) {
    var target = section.querySelector('[data-note="' + name + '"]');
    if (target) target.textContent = value || 'Không có thông tin.';
  }
  function updateNote() {
    var id = (semanticId.textContent || '').trim();
    var note = notes[id];
    section.hidden = !note;
    if (!note) return;
    ['purpose', 'mechanism', 'why', 'guarantee', 'area', 'inputs', 'outputs', 'views'].forEach(function (name) {
      setValue(name, note[name]);
    });
  }
  new MutationObserver(updateNote).observe(semanticId, { childList: true, characterData: true, subtree: true });
  document.addEventListener('click', function (event) {
    if (event.target.closest && event.target.closest('[data-node-id]')) setTimeout(updateNote, 0);
  }, true);
  document.addEventListener('keydown', function (event) {
    if ((event.key === 'Enter' || event.key === ' ') && event.target.closest && event.target.closest('[data-node-id]')) setTimeout(updateNote, 0);
  }, true);
  updateNote();
})();
</script>`;
}

for (const name of sources) {
  const type = name.endsWith('.architecture.json') ? 'architecture' : 'workflow';
  const output = join(directory, name.replace(/\.(architecture|workflow)\.json$/, '.html'));
  const source = join(directory, name);
  const result = spawnSync(process.execPath, [cli, 'render', type, source, output, '--quality', 'showcase'], {
    encoding: 'utf8',
    stdio: 'pipe',
    timeout: 120000,
  });
  if (result.status !== 0) {
    throw new Error(`${name}:\n${result.stderr || result.stdout || result.error}`);
  }
  const diagram = JSON.parse(readFileSync(source, 'utf8'));
  const nodeNotes = buildVietnameseTheoryNotes(diagram, type, name);
  const missingTheory = Object.entries(nodeNotes).filter(([, note]) => note.theoryLevel !== 'node');
  if (missingTheory.length) {
    const missingIds = missingTheory.map(([id]) => id).join(', ');
    throw new Error(`${name}: thiếu giải thích lý thuyết riêng cho node: ${missingIds}`);
  }
  const rendered = readFileSync(output, 'utf8');
  if (!rendered.includes('</head>') || !rendered.includes('</body>')) throw new Error(`${name}: Archify HTML thiếu head/body đóng.`);
  const enriched = rendered
    .replace('</head>', `${mobileStyle}\n${vietnameseNotesStyle}\n</head>`)
    .replace('</body>', `${vietnameseNotesScript(nodeNotes)}\n</body>`);
  writeFileSync(output, enriched, 'utf8');
  const check = spawnSync(process.execPath, [cli, 'check', output], { encoding: 'utf8', stdio: 'pipe', timeout: 120000 });
  if (check.status !== 0) {
    throw new Error(`${output}:\n${check.stderr || check.stdout || check.error}`);
  }
  process.stdout.write(`${name} -> ${output}\n`);
}
