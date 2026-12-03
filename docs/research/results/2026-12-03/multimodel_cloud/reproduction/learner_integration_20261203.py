"""Re-run existing authenticated learner fixtures in a rollback-only transaction."""
import ast
import asyncio
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE / "results" / "multimodel_20261203_v6" / "end_to_end"


async def main():
    source_path = HERE / "learner_integration_source.py"
    protocol_path = HERE / "learner_integration_protocol.json"
    destination = ROOT / "results.json"
    if destination.exists():
        raise RuntimeError("INTEGRATION_RESULTS_EXIST_DO_NOT_REPLAY")
    ROOT.mkdir(parents=True, exist_ok=True)
    source = source_path.read_text(encoding="utf-8")
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    tree = ast.parse(source)
    if not isinstance(tree.body[-1], ast.Expr):
        raise RuntimeError("ARCHIVED_HARNESS_MAIN_CHANGED")
    tree.body.pop()
    namespace = {"__name__": "learner_fixture_replay", "__PROTOCOL__": protocol}
    exec(compile(tree, str(source_path), "exec"), namespace)
    experiment = namespace["Experiment"]()
    with redirect_stdout(io.StringIO()):
        await experiment.run()
    result = experiment.state
    result["runner_sha256"] = hashlib.sha256(source.encode()).hexdigest()
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "source.py").write_text(source, encoding="utf-8")
    (ROOT / "protocol.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    print(json.dumps({k: result.get(k) for k in ("status", "checks_passed", "checks_total", "provider_calls", "human_participants", "learning_gain_measured", "error_type", "wall_seconds")}), flush=True)


asyncio.run(main())
