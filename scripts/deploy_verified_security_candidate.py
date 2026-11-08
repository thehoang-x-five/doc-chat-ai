"""Deploy an explicitly tested local image only while durable work is idle."""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time

from run_remaining_verification import fingerprint

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"
SERVICES = ["backend", "celery-worker-ocr", "celery-worker-index", "celery-worker-enrichment",
            "celery-worker-study", "celery-worker-memori", "celery-worker-agentic"]
CONTAINERS = ["thedocai-backend", "thedocai-celery-ocr", "thedocai-celery-index", "thedocai-celery-enrichment",
              "thedocai-celery-study", "thedocai-celery-memori", "thedocai-celery-agentic"]


def command(*args, timeout=240):
    return subprocess.check_output(list(args), cwd=ROOT, text=True, encoding="utf-8", timeout=timeout)


def inspect():
    rows = json.loads(command("docker", "inspect", *CONTAINERS))
    return [{"name": r["Name"].lstrip("/"), "image_id": r["Image"], "status": r["State"]["Status"],
             "health": r["State"].get("Health", {}).get("Status")} for r in rows]


def audit_sources(image, label):
    import hashlib
    out = BASE / label
    out.mkdir(exist_ok=False)
    program = "import json,hashlib;from pathlib import Path;print(json.dumps({('server/'+p.relative_to('/app').as_posix()):hashlib.sha256(p.read_bytes()).hexdigest() for f in ['app','tests'] for p in (Path('/app')/f).rglob('*.py')}))"
    actual = json.loads(command("docker", "run", "--rm", "--network", "none", "--entrypoint", "python", image, "-c", program))
    expected = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for f in ("app", "tests") for p in (ROOT / "server" / f).rglob("*.py")}
    result = {"image": image, "files": len(actual), "expected_files": len(expected),
              "extra": sorted(set(actual) - set(expected)), "missing": sorted(set(expected) - set(actual)),
              "changed": sorted(k for k in set(expected) & set(actual) if expected[k] != actual[k]),
              "source_fingerprint": fingerprint(), "scope": "Immutable image versus worktree app/test file hashes; no environment or credential contents."}
    result["passed"] = not any(result[k] for k in ("extra", "missing", "changed"))
    (out / "image_sources.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return result["passed"]


def run(args):
    out = BASE / args.label
    out.mkdir(exist_ok=False)
    candidate = BASE / args.evidence_label
    receipt = json.loads((candidate / "receipt.json").read_text())
    codes_path = candidate / "candidate_codes.json"
    codes = json.loads(codes_path.read_text()) if codes_path.exists() else {"pytest": receipt["exit_code"], "audit": 1}
    assert codes["pytest"] == 0 and receipt["exit_code"] == 0
    assert receipt["source_before"] == receipt["source_after"] == fingerprint()
    if (candidate / "pip_check.log").exists():
        assert (candidate / "pip_check.log").read_text().strip() == "No broken requirements found."
    result = {"created_at": datetime.now(timezone.utc).isoformat(), "source_before": fingerprint(),
              "before": inspect(), "candidate": args.image, "deployed": False,
              "audit_clean": codes["audit"] == 0, "scope": "Compatible security patch deployment; not overall product acceptance."}
    original = result["before"][0]["image_id"]
    program = '''
import asyncio,json
from sqlalchemy import select,func
from app.db.models import Job,AgentRun
from app.db.session import AsyncSessionLocal,async_engine
from app.queue.celery_app import celery_app
async def main():
 async with AsyncSessionLocal() as db:
  jobs=await db.scalar(select(func.count()).select_from(Job).where(Job.status.in_(['QUEUED','RUNNING','RETRYING'])))
  agents=await db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.status.in_(['running','resume_queued'])))
 await async_engine.dispose()
 return {'active_jobs':jobs,'active_agent_runs':agents}
value=asyncio.run(main())
inspector=celery_app.control.inspect(timeout=4)
for name in ['active','reserved','scheduled']:
 rows=getattr(inspector,name)()
 assert rows is not None and len(rows)>=6, 'Missing worker replies'
 value[name]=sum(len(tasks) for tasks in rows.values())
print(json.dumps(value))
'''
    changed = False
    try:
        encoded = base64.b64encode(program.encode()).decode()
        raw = command("docker", "exec", "thedocai-backend", "python", "-c",
                      f"import base64;exec(base64.b64decode('{encoded}'))", timeout=45)
        result["idle_guard"] = json.loads(raw.strip().splitlines()[-1])
        assert all(value == 0 for value in result["idle_guard"].values()), "Work is not idle; no restart allowed"
        image = json.loads(command("docker", "image", "inspect", args.image))[0]
        result["candidate_image_id"] = image["Id"]
        digest_program = "import hashlib;from pathlib import Path;h=hashlib.sha256();[(h.update(('server/'+p.relative_to('/app').as_posix()).encode()),h.update(p.read_bytes())) for folder in ['app','tests'] for p in sorted((Path('/app')/folder).rglob('*.py'))];print(h.hexdigest())"
        result["image_source_fingerprint"] = command("docker", "run", "--rm", "--network", "none", "--entrypoint", "python",
                                                       args.image, "-c", digest_program, timeout=45).strip()
        assert result["image_source_fingerprint"] == fingerprint(), "Image source differs from the tested worktree"
        result["image_pip_check"] = command("docker", "run", "--rm", "--network", "none", "--entrypoint", "python",
                                              args.image, "-m", "pip", "check", timeout=45).strip()
        assert result["image_pip_check"] == "No broken requirements found."
        smoke = "import json,torch,fastapi,starlette;from importlib.metadata import version;from docling.document_converter import DocumentConverter;assert torch.version.cuda is None;print(json.dumps({k:version(k) for k in ['fastapi','starlette','docling','torch','pillow']}))"
        result["image_smoke"] = json.loads(command("docker", "run", "--rm", "--network", "none", "--entrypoint", "python",
                                                       args.image, "-c", smoke, timeout=120).strip().splitlines()[-1])
        tokenizers = "import json,hashlib;from app.services.core.tokenizer_cache import load_encoding,ASSET_DIRECTORY,ENCODINGS;from lightrag.utils import TiktokenTokenizer;rows={k:hashlib.sha256((ASSET_DIRECTORY/(k+'.tiktoken')).read_bytes()).hexdigest() for k in ENCODINGS};assert rows==ENCODINGS;[load_encoding(k) for k in ENCODINGS];t=TiktokenTokenizer();s='Offline cache release check';assert t.decode(t.encode(s))==s;print(json.dumps(rows))"
        result["offline_tokenizers"] = json.loads(command("docker", "run", "--rm", "--network", "none", "--entrypoint", "python",
            args.image, "-c", tokenizers, timeout=45).strip().splitlines()[-1])
        command("docker", "image", "tag", args.image, "doc-chat-ai-backend:latest")
        changed = True
        result["compose_output"] = command("docker", "compose", "up", "-d", "--no-build", "--no-deps", *SERVICES)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            result["after"] = inspect()
            if all(row["health"] == "healthy" for row in result["after"]):
                assert len({row["image_id"] for row in result["after"]}) == 1
                result["deployed"] = True
                break
            time.sleep(5)
        assert result["deployed"], "New services did not become healthy"
    except Exception as exc:
        result["error_type"] = type(exc).__name__
        if changed:
            command("docker", "image", "tag", original, "doc-chat-ai-backend:latest")
            command("docker", "compose", "up", "-d", "--no-build", "--no-deps", *SERVICES)
            result["rollback_started"] = True
        raise
    finally:
        result["source_after"] = fingerprint()
        (out / "release.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: result.get(k) for k in ("deployed", "audit_clean", "error_type", "source_before", "source_after")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--evidence-label", default="20261025_security_compatible_test_v1")
    parser.add_argument("--audit-sources-only", action="store_true")
    args = parser.parse_args()
    if args.audit_sources_only:
        raise SystemExit(0 if audit_sources(args.image, args.label) else 1)
    run(args)
