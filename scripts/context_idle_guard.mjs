// Read-only deployment guard. Never prints task arguments, credentials or model prompts.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { writeFile } from 'node:fs/promises';

const label = process.argv[2];
assert.match(label || '', /^[a-z0-9-]+$/);
const code = `import asyncio,json,logging
from sqlalchemy import text
from app.db.session import AsyncSessionLocal,async_engine
from app.queue.celery_app import celery_app
logging.disable(logging.CRITICAL)
async def counts():
 async with AsyncSessionLocal() as db:
  runs=await db.scalar(text("SELECT count(*) FROM agent_runs WHERE status IN ('running','resume_queued')"))
  waits=await db.scalar(text("SELECT count(*) FROM agent_runs WHERE status='waiting_human' AND state_json->'actor_wait'->>'version'='actor-wait:v1' AND state_json->'actor_wait'->>'status'='pending'"))
  jobs=await db.scalar(text("SELECT count(*) FROM jobs WHERE status::text IN ('RUNNING','PROCESSING','QUEUED','PENDING','running','processing','queued','pending')"))
 await async_engine.dispose()
 return {'active_runs':runs,'active_jobs':jobs,'pending_actor_waits':waits}
value=asyncio.run(counts())
inspection=celery_app.control.inspect(timeout=3)
for kind in ['active','reserved','scheduled']:
 replies=getattr(inspection,kind)() or {}
 value[kind]={'workers':len(replies),'tasks':sum(len(rows) for rows in replies.values())}
value['idle']=value['active_runs']==0 and value['active_jobs']==0 and value['pending_actor_waits']==0 and all(value[key]['workers']==6 and value[key]['tasks']==0 for key in ['active','reserved','scheduled'])
print(json.dumps(value))`;
const output = execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', maxBuffer: 1024 * 1024 });
const receipt = JSON.parse(output.trim().split('\n').at(-1));
await writeFile(`server/evaluation/results/context-idle-${label}.json`, JSON.stringify(receipt, null, 2), { flag: 'wx' });
console.log(JSON.stringify(receipt));
assert.ok(receipt.idle, 'Do not restart while work is active or a worker did not answer');
