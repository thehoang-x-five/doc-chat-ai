"""Run the current backend tests in a disposable container without product fixes."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "server/evaluation/results/final_verification_campaign"


def fingerprint():
    digest = hashlib.sha256()
    for folder in ("server/app", "server/tests"):
        for source in sorted((ROOT / folder).rglob("*.py")):
            digest.update(source.relative_to(ROOT).as_posix().encode())
            digest.update(source.read_bytes())
    return digest.hexdigest()


def run(label, suite="backend"):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", label):
        raise ValueError("Use a new simple evidence label")
    directory = CAMPAIGN / label
    directory.mkdir(exist_ok=False)
    ledger = json.loads((CAMPAIGN / "20261025_three_batches/case_ledger.json").read_text(encoding="utf-8"))
    pending = [row for row in ledger["case_records"] if row["status"] == "NOT_RUN"]
    before = fingerprint()
    dependencies = ["pytest==8.4.2", "pytest-asyncio==1.2.0"]
    targets = ["tests"]
    scope = "All current backend tests, isolated acceptance DB/Redis14 and labelled provider doubles. Not every pending live flow or a research benchmark. No product fixes, restarts, email or intentional paid provider calls."
    if suite == "official-scorer":
        dependencies.append("word2number==1.1")
        targets = ["tests/test_research_audit.py::test_official_adapter_uses_upstream_alignment_and_numeric_rules"]
        scope = "Previously skipped official MultiModalQA scorer adapter unit case only, with evaluation-only word2number in the disposable test process. No new benchmark, provider generation or product dependency changes."
    elif suite == "graph":
        targets = ["tests/test_graph_source_identity.py", "tests/test_document_upload_conflicts.py", "tests/test_native_multimodal_rag.py"]
        scope = "Graph source identity adapter, ingestion fences and canonical native evidence regressions. Provider/storage doubles are labelled; not live enrichment or a benchmark."
    elif suite == "agent":
        targets = ["tests/agentic"]
        scope = "Focused Agent registry, DAG, workflow, persistence and recovery regression with labelled provider doubles. Not a live-provider or research acceptance claim."
    elif suite == "practice":
        targets = ["tests/test_quiz_server_grading.py", "tests/test_personal_surface_acceptance.py", "tests/agentic", "tests/test_study_export_recovery.py"]
        scope = "Quiz server grading, assessment persistence, learner decisions, workflow and export regressions in isolated DB/Redis. No proctored assessment or learning-gain claim."
    elif suite == "study":
        targets = ["tests/test_study_artifact_render_contract.py", "tests/test_study_quality_service.py",
                   "tests/test_study_lesson_video.py", "tests/test_study_visual_concurrency.py",
                   "tests/test_study_export_recovery.py", "tests/test_study_asset_authorization.py",
                   "tests/test_study_notebook_atomicity.py",
                   "tests/test_study_lesson_slide.py", "tests/test_study_lesson_shots.py", "tests/test_offline_tokenizers.py", "tests/test_rag_shutdown_lifecycle.py",
                   "tests/test_cloudcode_generation_config.py", "tests/test_cloudcode_upstream_compat.py"]
        scope = "Study structure, original-source review, bounded storyboard batches and media/asset contracts with labelled provider doubles. Not a real media export or research benchmark."
    elif suite == "storyboard":
        targets = ["tests/test_study_lesson_video.py", "tests/test_study_lesson_slide.py", "tests/test_study_lesson_shots.py", "-k", "visual_plan or slide or narration_parts"]
        scope = "Focused storyboard prompt, correction feedback, source label and typography regressions with provider doubles. Excludes the slow synthetic MP4 encoder and does not certify a live video export."
    elif suite == "image":
        targets = ["tests/test_study_lesson_video.py", "-k", "image_text or native_reference or reference_edit"]
        scope = "Focused image OCR and bounded native-edit reference fidelity regressions with labelled provider doubles. Not a complete live image/video or expert visual review."
    elif suite == "export":
        targets = ["tests/test_study_export_recovery.py", "tests/test_study_visual_concurrency.py"]
        scope = "Focused export cache policy, recovery and concurrent image manifest regressions with labelled storage/provider doubles. No new live MP4 export."
    elif suite == "media-contracts":
        targets = ["tests/test_study_lesson_video.py", "tests/test_study_lesson_slide.py",
                   "tests/test_study_lesson_shots.py", "tests/test_study_export_recovery.py",
                   "tests/test_study_visual_concurrency.py", "tests/test_study_asset_authorization.py",
                   "-k", "not produce_playable_mp4 and not real_fifteen_shot_export and not real_mp4_boundary_correction"]
        scope = "Storyboard, OCR/native edit, image manifest concurrency, export cache/recovery and asset authorization regressions with labelled doubles. Excludes three slow synthetic MP4 encoder cases; their preceding full-suite results are separate, not a live media claim."
    elif suite == "to255":
        targets = ["tests/agentic", "tests/test_document_preprocessing.py",
                   "tests/test_study_request_idempotency.py",
                   "tests/test_document_upload_conflicts.py", "tests/test_native_multimodal_rag.py",
                   "tests/test_graph_source_identity.py", "tests/test_graph_processing_status.py",
                   "tests/test_hybrid_retriever_graph.py", "tests/test_chat_modes_matrix.py",
                   "tests/test_product_security_contracts.py", "tests/test_tool_product_contracts.py",
                   "tests/test_auth_identity_acceptance.py", "tests/test_email_transport.py",
                   "tests/test_otp_atomicity.py", "tests/test_cloudcode_account_access.py",
                   "tests/test_cloudcode_auto_router.py", "tests/test_cloudcode_usage_tracking.py",
                   "tests/test_model_availability.py", "tests/test_01_dedup.py",
                   "tests/test_06_rag_stream.py", "tests/test_e2e_pipeline.py",
                   "tests/test_notifications_product.py", "tests/test_study_evaluation_provenance.py",
                   "tests/test_study_artifact_render_contract.py", "tests/test_study_quality_service.py",
                   "tests/test_study_notebook_atomicity.py", "tests/test_learning_decision_benchmark.py",
                   "tests/test_public_dataset_pilot.py", "tests/test_ragtruth_locked_check.py"]
        scope = "Fresh focused acceptance contracts: actual isolated PostgreSQL/Redis and labelled provider/broker/parser doubles. Original criteria are reviewed separately; no real email/Google consent, generated media, held-out benchmark or production certification."
    elif suite == "to200":
        targets = ["tests/test_cloudcode_auto_router.py", "tests/test_cloudcode_usage_tracking.py",
                   "tests/test_provider_availability.py", "tests/test_model_availability.py",
                   "tests/test_product_security_contracts.py", "tests/test_document_preprocessing.py",
                   "tests/test_native_multimodal_rag.py", "tests/test_tool_product_contracts.py",
                   "tests/test_video_upload_policy.py", "tests/agentic/test_persistence.py",
                   "tests/test_05_memory.py", "tests/test_05d_orchestration.py",
                   "tests/test_context_and_transcript_boundaries.py"]
        scope = "Candidate model/cleaning/chunk/retrieval/Memory contracts in isolated DB/Redis14. Passing tests alone do not accept broad criteria. Provider/queue/parser doubles are labelled; no production faults, mail, new Study generation or research inference."
    elif suite == "to170":
        targets = ["tests/agentic", "tests/test_workspace_membership_acceptance.py",
                   "tests/test_personal_surface_acceptance.py", "tests/test_quiz_server_grading.py",
                   "tests/test_08_postprocess.py::test_conversation_fact_requires_approval",
                   "tests/test_08_postprocess.py::test_reject_conversation_fact_removes_candidate",
                   "tests/test_08_postprocess.py::test_fact_graph_evidence_keeps_shared_edge_until_last_fact_is_removed"]
        scope = "Scoped Agent/Tool, workspace and personal memory/practice contracts in isolated acceptance DB/Redis; labelled providers. Three exact memory service cases only; no cloud-dependent postprocess suite, product edits or new research claims."
    elif suite == "to145":
        targets = ["tests/agentic", "tests/test_tool_product_contracts.py",
                   "tests/test_chat_modes_matrix.py", "tests/test_acceptance_decision_boundaries.py"]
        scope = "Twenty preselected contract criteria: scoped learner/routing/verification/tool tests, isolated PostgreSQL/Redis and explicitly labelled provider doubles. No new cloud generation, browser acceptance, independent semantic grading or research comparison."
    elif suite == "translation":
        targets = ["tests/test_study_quality_service.py", "-k", "fallback or translation or outline"]
        scope = "Focused source-translation and lesson fallback regressions with labelled provider doubles. Not a live translation or video export."
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "scope": scope,
        "pending_case_count": len(pending), "pending_cases": pending,
        "source_before": before,
        "database": "thedocai_acceptance_20261024_r1", "redis_db": 14,
        "test_dependencies": {"pytest": "8.4.2", "pytest-asyncio": "1.2.0"},
        "timeout_seconds": 1800,
        "suite": suite, "test_targets": targets, "temporary_pip_specs": dependencies,
    }
    (directory / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    child = f"""
import os, subprocess, sys
from pathlib import Path
out = Path('/app/evaluation/results/final_verification_campaign/{label}')
assert 'acceptance' in os.environ['DATABASE_URL'] and os.environ['TEST_REDIS_URL'].endswith('/14')
with (out / 'install.log').open('w') as log:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-cache-dir', '--target', '/tmp/acceptance-test-deps', *{dependencies!r}], stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
env = dict(os.environ, PYTHONPATH='/tmp/acceptance-test-deps:/app')
with (out / 'pytest.log').open('w') as log:
    completed = subprocess.run([sys.executable, '-m', 'pytest', '-q', *{targets!r}, '--junitxml=' + str(out / 'tests.xml')], stdout=log, stderr=subprocess.STDOUT, env=env, timeout=1500)
sys.exit(completed.returncode)
"""
    encoded = base64.b64encode(child.encode()).decode()
    database = "postgresql+asyncpg://postgres:postgres@postgres:5432/thedocai_acceptance_20261024_r1"
    command = ["docker", "compose", "run", "--rm", "--no-deps", "-T"]
    for key, value in {
        "DATABASE_URL": database, "TEST_DATABASE_URL": database,
        "REDIS_URL": "redis://redis:6379/14", "CACHE_REDIS_URL": "redis://redis:6379/14",
        "TEST_REDIS_URL": "redis://redis:6379/14", "STORAGE_DIR": "/tmp/remaining-acceptance-storage",
        "TEST_STORAGE_DIR": "/tmp/remaining-acceptance-storage", "USE_TF": "0", "DEBUG": "false",
    }.items():
        command += ["-e", f"{key}={value}"]
    command += ["backend", "python", "-c", f"import base64; exec(base64.b64decode('{encoded}'))"]
    exit_code, error_type = None, None
    try:
        with (directory / "container.log").open("w", encoding="utf-8") as log:
            completed = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=1800)
        exit_code = completed.returncode
    except subprocess.TimeoutExpired:
        error_type = "TimeoutExpired"
    finally:
        receipt = {"exit_code": exit_code, "error_type": error_type,
            "source_before": before, "source_after": fingerprint(),
            "scope": manifest["scope"], "finished_at": datetime.now(timezone.utc).isoformat()}
        (directory / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(receipt), flush=True)
    return 0 if exit_code == 0 and receipt["source_after"] == before else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--suite", choices=("backend", "official-scorer", "graph", "agent", "practice", "study", "storyboard", "image", "export", "media-contracts", "translation", "to145", "to170", "to200", "to255"), default="backend")
    args = parser.parse_args()
    raise SystemExit(run(args.label, args.suite))
