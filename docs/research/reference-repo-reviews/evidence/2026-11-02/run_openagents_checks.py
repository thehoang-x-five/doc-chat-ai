"""Run selected upstream tests with no production configuration or credentials."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(r"C:\Users\THINKPAD\Documents\GitHub\openagents")
BASE = Path(os.environ.get("REFERENCE_REVIEW_WORK_DIR", str(Path(tempfile.gettempdir()) / "reference-repos-review-20261102")))
home = BASE / "python-home"
home.mkdir(exist_ok=True)
env = os.environ.copy()
for key in list(env):
    if key.startswith(("OPENAI_", "ANTHROPIC_", "GEMINI_", "FIREBASE_", "AWS_", "S3_", "LLM_", "ROUTER_", "MESSAGE_ROUTER_")):
        env.pop(key, None)
env.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
env.update({
    "HOME": str(home), "USERPROFILE": str(home), "PYTHONUTF8": "1",
    "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    "PYTHON_DOTENV_DISABLED": "1", "DATABASE_URL": "sqlite://",
    "REDIS_URL": "", "AUTH_MODE": "workspace_token", "ANALYTICS_ENABLED": "false",
    "ROUTER_LLM_ENABLED": "false", "THREAD_COLLABORATION_ENABLED": "false",
    "COMPLETION_ROUTING_ENABLED": "false", "AUTOMATIC_REVIEW_HANDOFF_ENABLED": "false",
    "FILE_STORAGE_BACKEND": "local", "FILE_STORAGE_PATH": str(BASE / "files"),
})
kind = sys.argv[1]
if kind == "sdk":
    cwd = ROOT
    env["PYTHONPATH"] = str(ROOT / "sdk/src")
    modules = ["test_onm_addressing.py", "test_onm_events.py", "test_onm_pipeline.py"]
    files = [str(ROOT / "tests" / name) for name in modules]
else:
    cwd = ROOT / "workspace/backend"
    env["PYTHONPATH"] = str(cwd)
    modules = [
        "test_workflow_engine.py", "test_completion_routing.py", "test_thread_collaboration.py",
        "test_message_delivery.py", "test_lifecycle_auth.py", "test_access_model.py",
        "test_approvals.py", "test_cloud_agent_transaction_lifetime.py", "test_cloud_agent_context.py",
    ]
    files = [str(cwd / "tests" / name) for name in modules]
command = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "pytest_asyncio.plugin", *files,
           "--junitxml=" + str(BASE / f"openagents-{kind}-tests.xml")]
result = subprocess.run(command, cwd=cwd, env=env, timeout=240)
sys.exit(result.returncode)
