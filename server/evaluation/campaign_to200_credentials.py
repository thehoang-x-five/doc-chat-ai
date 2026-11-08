"""Concurrent real credential-store processes on private temporary files only."""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def writer(directory, user, ready, start):
    os.environ["STORAGE_DIR"] = directory
    from app.services.auth import user_api_key_store as store
    ready.put(user)
    if not start.wait(30):
        raise RuntimeError("Timed out before concurrent store test")
    for i in range(8):
        store.save_user_api_key(user, "groq", f"synthetic-{user}-{i}")
        store.save_user_api_key(user, "gemini", f"synthetic-secondary-{user}")
        store.delete_user_api_key(user, "gemini")


def run(output):
    output.mkdir(exist_ok=False)
    ctx = multiprocessing.get_context("spawn")
    checks = []
    with TemporaryDirectory(prefix="thedocai-credentials-to200-") as temporary:
        ready, start = ctx.Queue(), ctx.Event()
        children = [ctx.Process(target=writer, args=(temporary, f"actor-{i}", ready, start)) for i in range(4)]
        try:
            for child in children:
                child.start()
            actors = [ready.get(timeout=45) for _ in children]
            start.set()
            for child in children:
                child.join(60)
            checks.append({"name": "four_independent_writers_complete", "passed":
                len(set(actors)) == 4 and all(c.exitcode == 0 for c in children)})
            os.environ["STORAGE_DIR"] = temporary
            from app.services.auth import user_api_key_store as store
            data = json.loads((Path(temporary) / "api_keys.json").read_text())
            checks.append({"name": "users_and_encrypted_rotation_preserved", "passed":
                set(data) == set(actors) and all(
                    set(store.get_user_api_key(user, "groq", require_valid=False).split(",")) ==
                    {f"synthetic-{user}-{i}" for i in range(8)}
                    and set(data[user]) == {"groq"}
                    and "synthetic-" not in data[user]["groq"]["api_key"] for user in actors)})
            checks.append({"name": "no_incomplete_atomic_replacement", "passed":
                not (Path(temporary) / "api_keys.json.tmp").exists()})
        finally:
            start.set()
            for child in children:
                if child.is_alive():
                    child.terminate()
                child.join(5)
            ready.close()
    result = {"passed": len(checks) == 3 and all(c["passed"] for c in checks), "checks": checks,
        "temporary_store_removed": not Path(temporary).exists(),
        "scope": "Four independent local processes, 32 saves plus 32 secondary saves/deletes, encrypted temporary JSON only. No real-user store, provider calls, keys, OAuth or browser mutation."}
    (output / "probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    raise SystemExit(run(parser.parse_args().output_dir))
