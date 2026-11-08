"""Save per-file source hashes for explicit pre/post-fix impact review."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from review_to145_contracts import ROOT, BASE, fingerprint, runtime_fingerprint


def capture(label):
    assert re.fullmatch(r"[A-Za-z0-9_-]+", label)
    output = BASE / label
    output.mkdir(exist_ok=False)
    files = {}
    for folder in ("server/app", "server/tests"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            files[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    result = {"backend_fingerprint": fingerprint(), "runtime_fingerprint": runtime_fingerprint(),
              "runner_sha256": hashlib.sha256((ROOT / "server/evaluation/runner.py").read_bytes()).hexdigest(),
              "files": files, "scope": "Pre-fix byte inventory; no source contents or credentials."}
    (output / "snapshot.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"files": len(files), "runtime_fingerprint": result["runtime_fingerprint"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    capture(parser.parse_args().label)
