"""Single launcher for the corrected scope; no serving-container restart."""
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE / "results" / "multimodel_20261203_v6_scoped1"
SCRIPT = HERE / "scoped_multimodel_20261203.py"
ROOT.mkdir(exist_ok=True)
preflight = json.loads((ROOT / 'half_scope_preflight.json').read_text(encoding='utf-8'))
if preflight.get('planned_qa_pairs') != 260 or preflight.get('provider_calls') != 0:
    raise RuntimeError('REFUSE_LAUNCH_WITHOUT_VERIFIED_HALF_SCOPE')
with (ROOT / "launch.lock").open("a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    receipt = ROOT / "job.json"
    if receipt.exists():
        previous = json.loads(receipt.read_text())
        command = Path("/proc") / str(previous["pid"]) / "cmdline"
        if command.exists() and str(SCRIPT).encode() in command.read_bytes():
            print(json.dumps({"status": "already_running", "pid": previous["pid"]}), flush=True)
            sys.exit(0)
        raise RuntimeError("PRIOR_SCOPED_JOB_EXITED_INSPECT_BEFORE_RESUME")
    environment = dict(os.environ)
    for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        environment[key] = "2"
    with (ROOT / "stdout.log").open("ab", buffering=0) as out, (ROOT / "stderr.log").open("ab", buffering=0) as err:
        process = subprocess.Popen([sys.executable, "-u", str(SCRIPT), "full"], cwd="/app", env=environment,
            stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
    record = {"pid": process.pid, "started_at_utc": datetime.now(timezone.utc).isoformat(),
              "status": "launched_not_completed", "maximum_total_sends": 12000,
              "runner_sha256": hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),
              "scope": "one_model_per_independent_experiment", "model_fallback": False}
    receipt.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)
