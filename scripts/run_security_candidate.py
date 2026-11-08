"""Resolve/test bounded security updates in a disposable image, never serving pip."""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess

from run_remaining_verification import fingerprint

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"
SPECS = ["fastapi==0.162.0", "starlette==1.7.0", "docling==2.142.1",
         "nltk==3.10.4", "opentelemetry-api==1.45.1"]


def run(label, action):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", label):
        raise ValueError("Unique evidence label required")
    out = BASE / label
    out.mkdir(exist_ok=False)
    before = fingerprint()
    manifest = {"specs": SPECS, "action": action, "source_before": before,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "scope": "Disposable dependency candidate only. No serving package install, environment-file edit or image deployment."}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    program = f'''
import json,os,subprocess,sys
from pathlib import Path
out=Path('/app/evaluation/results/final_verification_campaign/{label}')
specs={SPECS!r}
def command(name,args,env=None,timeout=1200):
 with (out/(name+'.log')).open('w') as log:
  result=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,env=env,timeout=timeout)
 return result.returncode
planned=command('resolve',[sys.executable,'-m','pip','install','--dry-run','--upgrade','--report',str(out/'resolve.json'),*specs],timeout=180)
assert planned==0, 'candidate dependency resolution failed'
plan=json.loads((out/'resolve.json').read_text())
changes=[{{'name':x['metadata']['name'],'version':x['metadata']['version']}} for x in plan['install']]
(out/'changes.json').write_text(json.dumps(changes,indent=2))
assert not any(x['name'].lower() in {{'torch','torchvision','paddlepaddle','paddleocr','transformers','surya-ocr'}} or x['name'].startswith('nvidia-') for x in changes), 'unexpected heavy runtime replacement'
if {action!r}=='plan':
 sys.exit(0)
assert command('install',[sys.executable,'-m','pip','install','--no-cache-dir','--upgrade',*specs],timeout=420)==0
assert command('pip_check',[sys.executable,'-m','pip','check'])==0
command('installed',[sys.executable,'-m','pip','list','--format=json'])
assert command('test_tools',[sys.executable,'-m','pip','install','--no-cache-dir','--target','/tmp/candidate-test-tools','pytest==8.4.2','pytest-asyncio==1.2.0'],timeout=180)==0
test_env=dict(os.environ,PYTHONPATH='/tmp/candidate-test-tools:/app')
code=command('pytest',[sys.executable,'-m','pytest','-q','tests','--junitxml='+str(out/'tests.xml')],env=test_env,timeout=1500)
assert command('audit_tools',[sys.executable,'-m','pip','install','--no-cache-dir','--target','/tmp/candidate-audit-tools','pip-audit'],timeout=180)==0
audit_env=dict(os.environ,PYTHONPATH='/tmp/candidate-audit-tools:/app')
audit=command('audit',[sys.executable,'-m','pip_audit','--path','/usr/local/lib/python3.10/site-packages','--format=json','--output',str(out/'python_dependency_audit.json')],env=audit_env,timeout=300)
(out/'candidate_codes.json').write_text(json.dumps({{'pytest':code,'audit':audit}}))
sys.exit(code)
'''
    env = {"DATABASE_URL": "postgresql+asyncpg://postgres:postgres@postgres:5432/thedocai_acceptance_20261024_r1",
           "TEST_DATABASE_URL": "postgresql+asyncpg://postgres:postgres@postgres:5432/thedocai_acceptance_20261024_r1",
           "REDIS_URL": "redis://redis:6379/14", "CACHE_REDIS_URL": "redis://redis:6379/14",
           "TEST_REDIS_URL": "redis://redis:6379/14", "STORAGE_DIR": "/tmp/security-candidate-storage",
           "TEST_STORAGE_DIR": "/tmp/security-candidate-storage", "USE_TF": "0", "DEBUG": "false"}
    cmd = ["docker", "compose", "run", "--rm", "--no-deps", "-T"]
    for key, value in env.items():
        cmd += ["-e", f"{key}={value}"]
    encoded = base64.b64encode(program.encode()).decode()
    cmd += ["backend", "python", "-c", f"import base64;exec(base64.b64decode('{encoded}'))"]
    error, code = None, None
    try:
        with (out / "container.log").open("w", encoding="utf-8") as log:
            code = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=2400).returncode
    except subprocess.TimeoutExpired:
        error = "TimeoutExpired"
    receipt = {"exit_code": code, "error_type": error, "source_before": before, "source_after": fingerprint(),
               "finished_at": datetime.now(timezone.utc).isoformat(), "scope": manifest["scope"]}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt), flush=True)
    return 0 if code == 0 and receipt["source_before"] == receipt["source_after"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "test"))
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.label, args.action))
