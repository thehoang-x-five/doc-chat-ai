"""Start one durable evaluation job, with a PID receipt and inspectable logs."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'results' / 'multimodel_20261203_v6'
ROOT.mkdir(parents=True, exist_ok=True)
SCRIPT = HERE / 'multimodel_20261203.py'

with (ROOT / 'launch.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    destination = ROOT / 'job.json'
    if destination.exists():
        previous = json.loads(destination.read_text(encoding='utf-8'))
        command_path = Path('/proc') / str(previous['pid']) / 'cmdline'
        if command_path.exists() and str(SCRIPT).encode() in command_path.read_bytes():
            print(json.dumps({'status': 'already_running', 'pid': previous['pid']}), flush=True)
            sys.exit(0)
        raise RuntimeError('PRIOR_JOB_EXITED_INSPECT_CHECKPOINT_BEFORE_EXPLICIT_RESUME')
    environment = dict(os.environ)
    for key in ['OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS']:
        environment[key] = '2'
    with (ROOT / 'stdout.log').open('ab', buffering=0) as out, (ROOT / 'stderr.log').open('ab', buffering=0) as err:
        process = subprocess.Popen([sys.executable, '-u', str(SCRIPT), 'full'], cwd='/app', env=environment,
            stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
    receipt = {'status': 'launched_not_completed', 'pid': process.pid,
        'started_at_utc': datetime.now(timezone.utc).isoformat(),
        'runner_sha256': hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),
        'root': str(ROOT), 'stdout': 'stdout.log', 'stderr': 'stderr.log',
        'progress': 'progress.json', 'physical_requests': 'physical_sends.jsonl',
        'maximum_generation_sends_including_prior_pilots': 12000,
        'retries': 'bounded HTTP 503 only; never model/account fallback',
        'background_job_not_all_experiments_finished': True}
    destination.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(json.dumps(receipt), flush=True)
