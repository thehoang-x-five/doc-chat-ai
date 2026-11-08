"""Record reviewed source identities and syntax-only checks without importing apps."""

import ast
import hashlib
import json
from pathlib import Path
import subprocess

BASE = Path(__file__).resolve().parent
GITHUB = Path(r"C:\Users\THINKPAD\Documents\GitHub")
result = {}
for name in ("xiajiao", "openagents"):
    root = GITHUB / name
    tracked = subprocess.check_output(["git", "ls-files"], cwd=root, text=True).splitlines()
    if name == "xiajiao":
        selected = [p for p in tracked if p.startswith("server/") and p.endswith(".js")]
    else:
        selected = [p for p in tracked if p.endswith((".py", ".js")) and p.startswith((
            "sdk/src/openagents/agents/", "sdk/src/openagents/sdk/", "sdk/src/openagents/models/",
            "workspace/backend/app/", "workspace/backend/openagents/core/", "packages/agent-connector/src/"))]
    errors = []
    hashes = {}
    for relative in selected:
        path = root / relative
        raw = path.read_bytes()
        hashes[relative] = hashlib.sha256(raw).hexdigest()
        try:
            if path.suffix == ".py":
                ast.parse(raw.decode("utf-8-sig"), filename=relative)
            elif name == "xiajiao":
                check = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
                if check.returncode:
                    errors.append({"file": relative, "error": check.stderr[:2000]})
        except Exception as exc:
            errors.append({"file": relative, "error": str(exc)})
    result[name] = {
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
        "source_hashes": hashes, "syntax_errors": errors,
        "syntax_scope": "Python AST; Xiajiao server JS node --check. Connector JS hashed but not syntax-checked here.",
    }
    if name == "xiajiao":
        result[name]["copy_identical"] = all(hashlib.sha256((BASE / name / p).read_bytes()).hexdigest() == h for p, h in hashes.items())
(BASE / "source-audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps({name: {"files_hashed": len(value["source_hashes"]), "syntax_errors": value["syntax_errors"],
                         "copy_identical": value.get("copy_identical")} for name, value in result.items()}, indent=2))
