// Additive team task/attempt rollout only; no backfill, replay or business-data reset.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFile, writeFile, lstat } from 'node:fs/promises';

const label = process.argv[2];
assert.match(label || '', /^[a-z0-9-]+$/);
const output = 'server/evaluation/results/team-task-schema-rollout-' + label + '.json';
try { await lstat(output); throw new Error('Receipt already exists'); } catch (error) { if (error.code !== 'ENOENT') throw error; }
const run = (command, args) => execFileSync(command, args, { encoding: 'utf8', maxBuffer: 16 * 1024 * 1024 });
const py = code => run('docker', ['exec', '-e', 'AI_EXECUTION_STORE_ENABLED=false', '-w', '/app', 'thedocai-backend', 'python', '-c', code]);
const snapshot = () => JSON.parse(py(`import json,hashlib
from sqlalchemy import create_engine,text
from sqlalchemy.engine import make_url
from app.core.config import settings
engine=create_engine(make_url(settings.database_url).set(drivername='postgresql+psycopg2'))
rows={}
with engine.connect() as db:
 assert db.scalar(text('SELECT current_database()'))=='thedocai'
 names=list(db.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")))
 for name in names:
  if name=='alembic_version' or name.startswith('ai_execution_'): continue
  quoted=engine.dialect.identifier_preparer.quote(name)
  count,digest=db.execute(text("SELECT count(*),md5(coalesce(string_agg(md5(row_to_json(t)::text),'' ORDER BY md5(row_to_json(t)::text)),'')) FROM "+quoted+" t")).one()
  rows[name]={'count':count,'sha256':hashlib.sha256(digest.encode()).hexdigest()}
 head=db.scalar(text('SELECT version_num FROM alembic_version'))
engine.dispose()
print(json.dumps({'head':head,'tables':rows},sort_keys=True))`));
const receipt = { scope: 'Additive two task/attempt tables and revision only; no historical backfill or durable actor resumption.', passed: false, label };
try {
 const idle = JSON.parse(await readFile('server/evaluation/results/context-idle-' + label + '.json'));
 assert.equal(idle.idle, true, 'An idle serving guard with this exact label is required');
 receipt.before = snapshot();
 assert.equal(receipt.before.head, 'execution_store_v1', 'Never rerun this migration on an unexpected version');
 const backup = '/tmp/thedocai-team-task-revision-' + label + '.dump';
 run('docker', ['exec', 'thedocai-postgres', 'pg_dump', '-U', 'postgres', '-d', 'thedocai', '-Fc', '-t', 'public.alembic_version', '-f', backup]);
 const toc = run('docker', ['exec', 'thedocai-postgres', 'pg_restore', '--list', backup]);
 assert.ok(toc.includes('alembic_version'));
 const digest = run('docker', ['exec', 'thedocai-postgres', 'sha256sum', backup]).split(/\s/)[0];
 receipt.backup = { container: 'thedocai-postgres', path: backup, sha256: digest, scope: 'Alembic revision table only; new task/attempt tables did not exist.' };
 receipt.migration_sha256 = createHash('sha256').update(await readFile('server/alembic/versions/add_agent_team_task_store.py')).digest('hex');
 receipt.migration_output = py(`import sys,importlib.util
from importlib.metadata import distribution
p=str(distribution('alembic').locate_file('alembic'))
spec=importlib.util.spec_from_file_location('alembic',p+'/__init__.py',submodule_search_locations=[p])
module=importlib.util.module_from_spec(spec); sys.modules['alembic']=module; spec.loader.exec_module(module)
from alembic import command
from alembic.config import Config
command.upgrade(Config('alembic.ini'),'team_task_store_v1')`).trim();
 receipt.after = snapshot();
 assert.equal(receipt.after.head, 'team_task_store_v1');
 const additions = Object.keys(receipt.after.tables).filter(name => !(name in receipt.before.tables));
 assert.deepEqual(additions.sort(), ['agent_team_task_attempts', 'agent_team_tasks']);
 for (const name of additions) assert.equal(receipt.after.tables[name].count, 0, 'No historical backfill');
 receipt.protected_unchanged = Object.entries(receipt.before.tables).every(([name, value]) =>
  JSON.stringify(value) === JSON.stringify(receipt.after.tables[name]));
 assert.ok(receipt.protected_unchanged, 'Unexpected business-data changes: never reset or undo user writes');
 receipt.passed = true;
} catch (error) { receipt.failure = error.message; throw error; }
finally { await writeFile(output, JSON.stringify(receipt, null, 2), { flag: 'wx' }); console.log(output); }
