import { execFileSync } from 'node:child_process';
import { mkdir, readFile, readdir, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const result = { measured_at: new Date().toISOString(), scope: 'Legacy runtime removal and tooling/configuration boundaries only; not whole-project, live provider or production acceptance.', checks: [] };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); };
const source = file => readFile(path.join(root, file), 'utf8');
let legacyExists = true;
try { await stat(path.join(root, 'frontend')); } catch (error) { if (error.code !== 'ENOENT') throw error; legacyExists = false; }
check('legacy_frontend_directory_removed_entirely', !legacyExists);
check('environment_example_and_retirement_notice_live_in_fe', (await stat(path.join(root, 'fe/.env.example'))).isFile() && (await stat(path.join(root, 'fe/LEGACY_FRONTEND_RETIREMENT.md'))).isFile());
const ignore = await source('fe/.gitignore');
check('fe_preserves_legacy_ignore_rules', ['node_modules', 'dist', '*.tsbuildinfo', '*.local', '.vscode/*', '!.vscode/extensions.json'].every(rule => ignore.split(/\r?\n/).includes(rule)));
check('docker_excludes_fe_environment_file', (await source('fe/.dockerignore')).split(/\r?\n/).includes('.env'));
const compose = await source('docker-compose.yml');
check('compose_uses_current_static_fe_context', /context: \.\/fe\r?\n\s+dockerfile: Dockerfile\.production/.test(compose));
check('compose_no_legacy_source_mount', !compose.includes('./frontend') && compose.includes('./fe/src:/fe/src:ro'));
for (const file of ['chat_flow_contract.py', 'test_audit_2026_09_14_contracts.py', 'test_unified_chat.py']) {
  const text = await source('server/tests/' + file);
  check(`current_contract_${file}`, text.includes('fe') && !text.includes('frontend/src'));
}
const historical = [];
for (const entry of await readdir(path.join(root, 'server/evaluation'))) {
  if (!entry.endsWith('.mjs') || entry === 'legacy_frontend_guard.mjs') continue;
  const text = await source('server/evaluation/' + entry);
  if (!text.includes('frontend/src')) continue;
  historical.push(entry);
  check(`historical_probe_guard_${entry}`, text.startsWith("import './legacy_frontend_guard.mjs';"));
}
check('historical_probe_inventory_is_explicit', historical.length === 15);
let denied = false;
try { execFileSync(process.execPath, ['server/evaluation/legacy_frontend_guard.mjs'], { cwd: root, stdio: 'pipe' }); }
catch (error) { denied = error.status !== 0 && error.stderr.toString().includes('Retired frontend/ probe'); }
check('historical_browser_probe_refuses_before_work', denied);
const campaign = await source('scripts/finalize_verification_campaign.py');
check('historical_closeout_refuses_without_legacy_tree', campaign.includes('args.action == "closeout" and not') && campaign.includes('No ledger or checklist was changed'));
check('current_campaign_gate_uses_fe', campaign.includes('cwd=ROOT / "fe"') && campaign.includes('ROOT / "fe/src"'));
const workflow = await source('.github/workflows/frontend.yml');
check('ci_keeps_git_history_and_retirement_check', workflow.includes('fetch-depth: 0') && workflow.includes('npm run test:retirement'));
for (const file of ['scripts/quality_gate.ps1', 'scripts/quality_gate.sh']) {
  const text = await source(file);
  check(`quality_gate_${path.basename(file)}`, text.includes('--prefix fe') && !text.includes('exec -T frontend npm'));
}
const output = path.join(root, 'fe/test-results', `retirement-${new Date().toISOString().replaceAll(':', '-')}.json`);
await mkdir(path.dirname(output), { recursive: true });
await writeFile(output, JSON.stringify(result, null, 2) + '\n');
console.log(`Receipt: ${output}`);
if (result.checks.some(row => !row.passed)) process.exitCode = 1;
