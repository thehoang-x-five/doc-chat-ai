"""Bounded liveness samples after a guarded deployment, not a load/SLO test."""
import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import time

import httpx

from evaluation.runner import _source_fingerprint


async def run(args):
    directory = Path(args.output_dir)
    directory.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    samples = []
    async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
        for index in range(15):
            started = time.monotonic()
            sample = {"at": datetime.now(timezone.utc).isoformat()}
            try:
                response = await client.get("http://127.0.0.1:8000/api/health")
                sample.update(status=response.status_code, passed=response.status_code == 200 and response.json().get("ok") is True)
            except httpx.HTTPError as exc:
                sample.update(passed=False, error_type=type(exc).__name__)
            sample["seconds"] = round(time.monotonic() - started, 3)
            samples.append(sample)
            print(index, sample["passed"], sample["seconds"], flush=True)
            if index < 14:
                await asyncio.sleep(3)
    result = {"scope": "Fifteen real liveness requests over about 45 seconds after deployment. Not generation readiness, long-running soak, latency SLO or every endpoint.",
              "samples": samples, "source_before": before, "source_after": _source_fingerprint()}
    result["passed"] = before == result["source_after"] and all(item["passed"] for item in samples)
    (directory / "health.json").write_text(json.dumps(result, indent=2) + "\n")
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
