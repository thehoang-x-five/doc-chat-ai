"""Scan an immutable candidate image and frontend production dependencies."""
from __future__ import annotations

import argparse
import hashlib
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"


def run(args):
    out = BASE / args.label
    out.mkdir(exist_ok=False)
    image_id = json.loads(subprocess.check_output(["docker", "image", "inspect", args.image], text=True))[0]["Id"]
    program = '''
import os,subprocess,sys
from pathlib import Path
out=Path('/evidence')
with (out/'audit_tools.log').open('w') as log:
 subprocess.run([sys.executable,'-m','pip','install','--no-cache-dir','--target','/tmp/audit-tools','pip-audit'],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
env=dict(os.environ,PYTHONPATH='/tmp/audit-tools')
with (out/'audit.log').open('w') as log:
 code=subprocess.run([sys.executable,'-m','pip_audit','--path','/usr/local/lib/python3.10/site-packages','--format=json','--output',str(out/'python.json')],stdout=log,stderr=subprocess.STDOUT,env=env,timeout=300).returncode
sys.exit(code)
'''
    with (out / "container.log").open("w", encoding="utf-8") as log:
        python_code = subprocess.run(["docker", "run", "--rm", "--entrypoint", "python", "-v",
            str(out.resolve()) + ":/evidence", image_id, "-c", program], cwd=ROOT,
            stdout=log, stderr=subprocess.STDOUT, timeout=600).returncode
    with (out / "npm.json").open("w", encoding="utf-8") as log, (out / "npm.log").open("w") as errors:
        npm_code = subprocess.run(["docker", "run", "--rm", "-v", str((ROOT / "fe/package.json").resolve()) + ":/scan/package.json:ro",
            "-v", str((ROOT / "fe/package-lock.json").resolve()) + ":/scan/package-lock.json:ro", "-w", "/scan",
            "node:22-alpine", "npm", "audit", "--package-lock-only", "--omit=dev", "--json"],
            stdout=log, stderr=errors, timeout=180).returncode
    deps = json.loads((out / "python.json").read_text())["dependencies"]
    vulnerable = [{"name": d["name"], "version": d["version"], "advisory_records": len(d["vulns"])}
                  for d in deps if d.get("vulns")]
    result = {"measured_at": datetime.now(timezone.utc).isoformat(), "image_id": image_id,
              "frontend_lock_sha256": hashlib.sha256((ROOT / "fe/package-lock.json").read_bytes()).hexdigest(),
              "python_exit_code": python_code, "npm_exit_code": npm_code, "vulnerable_packages": vulnerable,
              "python_advisory_records": sum(d["advisory_records"] for d in vulnerable),
              "scan_clean": python_code == npm_code == 0,
              "scope": "Installed Python candidate packages plus fe/package-lock.json production dependencies in an isolated Node container; static Nginx has no npm runtime. Not a frontend image/OS scan, source security analysis or certification."}
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)
    return 0 if result["scan_clean"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True)
    parser.add_argument("--label", required=True)
    raise SystemExit(run(parser.parse_args()))
