"""CLI runner for fair B0-B3/P0-P3 execution on one locked JSONL dataset."""

from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import platform
import random
import re
import subprocess
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from evaluation.metrics import aggregate_metrics
from evaluation.schema import (
    BenchmarkCase,
    BenchmarkPrediction,
    EvaluationRunProvenance,
    PredictionCitation,
)


CONFIGURATIONS = ("B0", "B1", "B2", "B3", "P0", "P1", "P2", "P3")
AGENTIC_CONFIGURATIONS = frozenset({"P0", "P1", "P2", "P3"})

_REFUSAL_PATTERNS = (
    re.compile(r"\b(?:khong du|chua du) (?:thong tin|bang chung|ngu canh|du lieu)\b"),
    re.compile(r"\bkhong tim thay (?:thong tin|bang chung|tai lieu|noi dung)\b"),
    re.compile(r"\bkhong the tra loi (?:dua tren|tu)\b"),
    re.compile(r"\b(?:ngoai|vuot) pham vi (?:tai lieu|nguon|thong tin)\b"),
    re.compile(r"\b(?:not enough|insufficient) (?:information|evidence|context|data)\b"),
    re.compile(r"\b(?:cannot|can't|unable to) answer (?:from|with|based on)\b"),
    re.compile(r"\b(?:no|could not find|couldn't find) relevant (?:information|evidence|document|content)\b"),
)


def _is_refusal(answer: str, *, no_evidence: bool = False) -> bool:
    """Classify explicit evidence-grounded refusals consistently across baselines."""
    if no_evidence:
        return True
    normalized = unicodedata.normalize("NFKD", answer or "").replace("đ", "d").replace("Đ", "D")
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    normalized = " ".join(normalized.casefold().split())
    return any(pattern.search(normalized) for pattern in _REFUSAL_PATTERNS)


def _cited_source_numbers(answer: str) -> set[int]:
    return {int(value) for value in re.findall(r"\[(\d+)\]", answer or "")}


def _select_numbered_citations(
    answer: str,
    citations: list[tuple[int, PredictionCitation]],
) -> list[PredictionCitation]:
    cited_numbers = _cited_source_numbers(answer)
    return [citation for number, citation in citations if number in cited_numbers]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "working-tree"


def _source_fingerprint(root: Path | None = None) -> str:
    root = root or Path(__file__).resolve().parents[1]
    digest = hashlib.sha256()
    paths = [*sorted((root / "app").rglob("*.py")), root / "evaluation" / "runner.py"]
    for path in paths:
        digest.update(str(path.relative_to(root)).encode("utf-8"))
        digest.update(bytes.fromhex(_sha256(path)))
    return digest.hexdigest()


def _workflow_version(configuration: str) -> str:
    from app.services.agentic.contracts import (
        P0_P1_WORKFLOW_VERSION, P3_WORKFLOW_VERSION, WORKFLOW_VERSION,
    )

    return {
        "P0": P0_P1_WORKFLOW_VERSION, "P1": P0_P1_WORKFLOW_VERSION,
        "P2": WORKFLOW_VERSION, "P3": P3_WORKFLOW_VERSION,
    }.get(configuration, "baseline:v1")


def _agentic_budget():
    from app.core.config import settings
    from app.services.agentic.contracts import RunBudget

    return RunBudget(
        max_steps=settings.AGENTIC_MAX_STEPS,
        max_replans=settings.AGENTIC_MAX_REPLANS,
        max_tool_calls=settings.AGENTIC_MAX_TOOL_CALLS,
        max_input_tokens=settings.AGENTIC_MAX_INPUT_TOKENS,
        max_output_tokens=settings.AGENTIC_MAX_OUTPUT_TOKENS,
        timeout_seconds=settings.AGENTIC_TIMEOUT_SECONDS,
    )


def _load_cases(path: Path, split: str) -> list[BenchmarkCase]:
    cases = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                case = BenchmarkCase.model_validate_json(line)
            except Exception as exc:
                raise ValueError(f"Invalid benchmark row {line_number}: {exc}") from exc
            if case.split == split:
                cases.append(case)
    return cases


def _validated_cases(
    path: Path,
    split: str,
    *,
    allow_test: bool = False,
    configurations: list[str] | None = None,
    expected_checksum: str | None = None,
) -> list[BenchmarkCase]:
    if split == "test" and not allow_test:
        raise ValueError("Test split is locked. Pass --allow-test only for a pre-registered final run.")
    if split == "test" and not expected_checksum:
        raise ValueError("Test split requires --expected-dataset-sha256 from the reviewed dataset manifest.")
    if expected_checksum is not None:
        if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_checksum):
            raise ValueError("Expected dataset SHA-256 must contain exactly 64 hexadecimal characters")
        if _sha256(path) != expected_checksum.lower():
            raise ValueError("Dataset checksum does not match the reviewed snapshot")
    cases = _load_cases(path, split)
    if not cases:
        raise ValueError(f"No {split!r} cases found in {path}")

    case_ids = [case.case_id for case in cases]
    duplicate_ids = sorted({case_id for case_id in case_ids if case_ids.count(case_id) > 1})
    if duplicate_ids:
        raise ValueError(f"Duplicate case_id values in selected split: {', '.join(duplicate_ids)}")
    datasets = {(case.dataset, case.dataset_version) for case in cases}
    if len(datasets) != 1:
        raise ValueError("Selected split must use one dataset and one dataset_version")

    template_cases = [
        case.case_id
        for case in cases
        if "template only" in (case.notes or "").casefold()
        or any(
            str(item.source_id).casefold().startswith("replace-")
            for item in case.required_evidence
        )
    ]
    if template_cases:
        raise ValueError(f"Template benchmark cases must be replaced before execution: {', '.join(template_cases)}")

    if configurations:
        missing_user = [case.case_id for case in cases if case.user_id is None]
        if missing_user:
            raise ValueError(f"Selected configurations require user_id: {', '.join(missing_user)}")
        if any(configuration != "B0" for configuration in configurations):
            missing_workspace = [case.case_id for case in cases if case.workspace_id is None]
            if missing_workspace:
                raise ValueError(
                    f"Selected configurations require workspace_id: {', '.join(missing_workspace)}"
                )
    return cases


def _citation(item) -> PredictionCitation:
    return PredictionCitation(
        evidence_id=item.id,
        document_id=item.document_id,
        chunk_id=item.chunk_id,
        modality=item.modality,
        locator=item.locator.model_dump(mode="json", exclude_none=True),
        score=item.rerank_score or item.retrieval_score,
    )


async def _set_provider_scope(session, user_id: UUID):
    from app.db.models import User
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        current_cloudcode_account_ids,
        get_cloudcode_manager,
    )
    from app.services.infrastructure.ai_providers.user_scope import visible_cloudcode_accounts

    user = await session.get(User, user_id)
    if user is None:
        raise ValueError(f"Benchmark user does not exist: {user_id}")
    manager = get_cloudcode_manager()
    if not manager.list_accounts():
        await manager.load_accounts()
    visible, _, _ = await visible_cloudcode_accounts(manager.list_accounts(), user, session)
    return current_cloudcode_account_ids.set(frozenset(item.id for item in visible))


async def _generate_baseline(
    case: BenchmarkCase,
    configuration: str,
    model: str | None,
    top_k: int,
) -> BenchmarkPrediction:
    from sqlalchemy import delete

    from app.db.models import Conversation
    from app.db.session import AsyncSessionLocal
    from app.services.agentic.adapters.retrieval_tools import _result_to_evidence
    from app.services.agentic.contracts import ExecutionContext
    from app.services.agentic.prompts import DRAFT_SYSTEM_PROMPT
    from app.services.agentic.token_usage import estimate_tokens, generation_usage
    from app.services.agentic.workflow_engine import select_cited_evidence
    from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        current_cloudcode_account_ids,
    )
    from app.services.infrastructure.ai_providers.manager import current_user_id, get_ai_provider_manager
    from app.services.search.hybrid_retriever_service import HybridRetriever

    started = time.perf_counter()
    run_id = uuid4()
    if case.user_id is None:
        raise ValueError(f"{configuration} requires user_id in case {case.case_id}")
    user_token = current_user_id.set(str(case.user_id))
    async with AsyncSessionLocal() as session:
        cloudcode_token = await _set_provider_scope(session, case.user_id)
        try:
            if configuration == "B0":
                prompt = case.question
                estimated_input_tokens = estimate_tokens(prompt)
                answer, provider, model_used = await get_ai_provider_manager().generate_completion(
                    [{"role": "user", "content": prompt}],
                    model=model,
                    user_id=str(case.user_id),
                    temperature=0.0,
                )
                prompt_tokens, completion_tokens, _usage_source = generation_usage(
                    estimated_input_tokens=estimated_input_tokens,
                    output=answer,
                )
                return BenchmarkPrediction(
                    run_id=run_id,
                    case_id=case.case_id,
                    configuration="B0",
                    answer=answer,
                    refused=_is_refusal(answer),
                    latency_ms=round((time.perf_counter() - started) * 1000),
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    provider=provider,
                    model=model_used,
                )

            if configuration == "B3":
                if case.workspace_id is None:
                    raise ValueError("B3 requires workspace_id")
                benchmark_conversation = Conversation(
                    workspace_id=case.workspace_id,
                    created_by=case.user_id,
                    title=f"[evaluation] {configuration} {case.case_id}",
                )
                session.add(benchmark_conversation)
                await session.commit()
                await session.refresh(benchmark_conversation)
                benchmark_conversation_id = benchmark_conversation.id
                pipeline = ChatPipeline(session)
                answer_parts: list[str] = []
                numbered_citations: list[tuple[int, PredictionCitation]] = []
                metadata = {}
                saw_error = False
                try:
                    async for event in pipeline.stream_response(
                        query=case.question,
                        workspace_id=case.workspace_id,
                        conversation_id=benchmark_conversation_id,
                        document_ids=case.document_ids or None,
                        top_k=top_k,
                        model=model,
                        request_user_id=case.user_id,
                        execution_mode="rag",
                        evaluation_mode=True,
                    ):
                        if event.type == StreamEventType.TOKEN:
                            answer_parts.append(str((event.data or {}).get("content") or ""))
                        elif event.type == StreamEventType.CITATIONS:
                            numbered_citations = [
                                (
                                    int(item.get("display_index") or position),
                                    PredictionCitation(
                                        document_id=UUID(item["document_id"]) if item.get("document_id") else None,
                                        chunk_id=UUID(item["chunk_id"]) if item.get("chunk_id") else None,
                                        modality=str(item.get("modality") or "text"),
                                        locator={
                                            "page_start": item.get("page"),
                                            "page_end": item.get("page_end") or item.get("page"),
                                            **(item.get("locator") or {}),
                                        },
                                        score=float(item.get("score") or 0),
                                    ),
                                )
                                for position, item in enumerate(
                                    (event.data or {}).get("citations", []),
                                    start=1,
                                )
                            ]
                        elif event.type == StreamEventType.METADATA:
                            metadata = event.data or {}
                        elif event.type == StreamEventType.ERROR:
                            saw_error = True
                    answer = "".join(answer_parts)
                    return BenchmarkPrediction(
                        run_id=run_id,
                        case_id=case.case_id,
                        configuration="B3",
                        answer=answer,
                        refused=_is_refusal(answer),
                        citations=_select_numbered_citations(answer, numbered_citations),
                        latency_ms=round((time.perf_counter() - started) * 1000),
                        prompt_tokens=int(metadata.get("prompt_tokens") or 0),
                        completion_tokens=int(metadata.get("completion_tokens") or 0),
                        provider=metadata.get("provider"),
                        model=metadata.get("model"),
                        error_code="B3_STREAM_ERROR" if saw_error else None,
                    )
                finally:
                    await session.rollback()
                    await session.execute(
                        delete(Conversation).where(Conversation.id == benchmark_conversation_id)
                    )
                    await session.commit()

            if case.workspace_id is None:
                raise ValueError(f"{configuration} requires workspace_id")
            retriever = HybridRetriever(session=session, enable_hyde=False)
            results = await retriever.retrieve(
                query=case.question,
                workspace_id=case.workspace_id,
                top_k=top_k,
                document_ids=case.document_ids or None,
                use_graph=False,
                use_vector=configuration == "B2",
                use_bm25=configuration == "B1",
                use_hyde=False,
                use_visual=False,
                use_table=False,
            )
            context = ExecutionContext(
                user_id=case.user_id,
                workspace_id=case.workspace_id,
                chat_mode="hybrid",
            )
            evidence = [_result_to_evidence(item, context) for item in results]
            evidence_text = "\n\n".join(
                f"[Source {index}] {item.excerpt}" for index, item in enumerate(evidence, start=1)
            )
            prompt = f"Question:\n{case.question}\n\nEvidence:\n{evidence_text}"
            estimated_input_tokens = estimate_tokens(
                [
                    {"role": "system", "content": DRAFT_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ]
            )
            answer, provider, model_used = await get_ai_provider_manager().generate_completion(
                [
                    {"role": "system", "content": DRAFT_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                model=model,
                user_id=str(case.user_id),
                temperature=0.0,
            )
            prompt_tokens, completion_tokens, _usage_source = generation_usage(
                estimated_input_tokens=estimated_input_tokens,
                output=answer,
            )
            return BenchmarkPrediction(
                run_id=run_id,
                case_id=case.case_id,
                configuration=configuration,
                answer=answer,
                refused=_is_refusal(answer, no_evidence=not evidence),
                citations=[
                    _citation(item)
                    for _, item in select_cited_evidence(answer, evidence)
                ],
                latency_ms=round((time.perf_counter() - started) * 1000),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                provider=provider,
                model=model_used,
            )
        finally:
            current_cloudcode_account_ids.reset(cloudcode_token)
            current_user_id.reset(user_token)


async def _run_agentic(
    case: BenchmarkCase,
    configuration: str,
    model: str | None,
    top_k: int,
) -> BenchmarkPrediction:
    from app.db.session import AsyncSessionLocal
    from app.services.agentic.contracts import ExecutionContext, WorkflowVariant
    from app.services.agentic.workflow_engine import AgenticWorkflowExecution, select_cited_evidence
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        current_cloudcode_account_ids,
    )
    from app.services.infrastructure.ai_providers.manager import current_user_id

    if not case.user_id or not case.workspace_id:
        raise ValueError(f"{configuration} requires user_id and workspace_id")
    user_token = current_user_id.set(str(case.user_id))
    async with AsyncSessionLocal() as session:
        cloudcode_token = await _set_provider_scope(session, case.user_id)
        try:
            workflow_variants = {
                "P0": WorkflowVariant.P0,
                "P1": WorkflowVariant.P1,
                "P2": WorkflowVariant.P2,
                "P3": WorkflowVariant.P3,
            }
            context = ExecutionContext(
                user_id=case.user_id,
                workspace_id=case.workspace_id,
                conversation_id=case.conversation_id,
                chat_mode="hybrid",
                model_requested=model,
                document_ids=case.document_ids,
                workflow_variant=workflow_variants[configuration],
            )
            execution = AgenticWorkflowExecution(
                session,
                context=context,
                question=case.question,
                budget=_agentic_budget(),
                top_k=top_k,
                trace_id=f"eval-{case.case_id}",
            )
            events = []
            async for event in execution.stream():
                events.append(event.model_dump(mode="json"))
            result = execution.result
            if result is None:
                raise RuntimeError("Agentic workflow produced no result")
            return BenchmarkPrediction(
                run_id=result.run_id,
                case_id=case.case_id,
                configuration=configuration,
                answer=result.answer,
                refused=result.status == "refused",
                citations=[_citation(item) for _, item in select_cited_evidence(result.answer, result.evidence)],
                verification=result.verification.model_dump(mode="json") if result.verification else None,
                trace=events,
                latency_ms=result.latency_ms,
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
                provider=result.provider,
                model=result.model,
                error_code="AGENT_FAILED" if result.status == "failed" else None,
            )
        finally:
            current_cloudcode_account_ids.reset(cloudcode_token)
            current_user_id.reset(user_token)


async def run(args) -> Path:
    dataset_path = Path(args.dataset).resolve()
    if args.split == "test" and (not args.model or args.model.casefold() == "auto"):
        raise ValueError("Final test runs require an explicit model ID, not Auto")
    configurations = list(CONFIGURATIONS) if args.configuration == "all" else [args.configuration]
    cases = _validated_cases(
        dataset_path,
        args.split,
        allow_test=args.allow_test,
        configurations=configurations,
        expected_checksum=getattr(args, "expected_dataset_sha256", None),
    )
    from app.services.agentic.prompts import CRITIC_SYSTEM_PROMPT, DRAFT_SYSTEM_PROMPT

    random.seed(args.seed)
    output_dir = Path(args.output_dir) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_dir.mkdir(parents=True, exist_ok=False)
    source_at_start = _source_fingerprint()

    all_predictions: list[BenchmarkPrediction] = []
    for configuration in configurations:
        config = {
            "configuration": configuration,
            "model": args.model,
            "top_k": args.top_k,
            "seed": args.seed,
            "split": args.split,
            "allow_run_errors": args.allow_run_errors,
            "expected_dataset_sha256": getattr(args, "expected_dataset_sha256", None),
            "agentic_run_budget": _agentic_budget().model_dump(mode="json")
            if configuration in AGENTIC_CONFIGURATIONS else None,
        }
        config_hash = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
        provenance = EvaluationRunProvenance(
            dataset=cases[0].dataset,
            dataset_version=cases[0].dataset_version,
            split=args.split,
            dataset_checksum=_sha256(dataset_path),
            configuration=configuration,
            seed=args.seed,
            model_requested=args.model,
            workflow_version=_workflow_version(configuration),
            tool_versions={"hybrid_retriever": "current", "search_multimodal_evidence": "v1"},
            retrieval_version="hybrid-retrieval:v1",
            prompt_hashes={
                "draft": hashlib.sha256(DRAFT_SYSTEM_PROMPT.encode()).hexdigest(),
                "critic": hashlib.sha256(CRITIC_SYSTEM_PROMPT.encode()).hexdigest(),
            },
            config=config,
            config_hash=config_hash,
            commit_hash=_git_commit(),
            environment={
                "python": platform.python_version(), "platform": platform.platform(),
                "application_runner_sha256": source_at_start,
                "corpus_index_frozen": False,
            },
        )
        predictions = []
        for case in cases:
            try:
                prediction = (
                    await _run_agentic(case, configuration, args.model, args.top_k)
                    if configuration in AGENTIC_CONFIGURATIONS
                    else await _generate_baseline(case, configuration, args.model, args.top_k)
                )
            except Exception as exc:
                prediction = BenchmarkPrediction(
                    run_id=uuid4(),
                    case_id=case.case_id,
                    configuration=configuration,
                    answer="",
                    refused=False,
                    latency_ms=0,
                    error_code=f"{type(exc).__name__}: {str(exc)[:300]}",
                )
            predictions.append(prediction)
            all_predictions.append(prediction)
        provenance.completed_at = datetime.now(timezone.utc)
        (output_dir / f"{configuration.lower()}_provenance.json").write_text(
            provenance.model_dump_json(indent=2), encoding="utf-8"
        )
        with (output_dir / f"{configuration.lower()}_predictions.jsonl").open("w", encoding="utf-8") as handle:
            for prediction in predictions:
                handle.write(prediction.model_dump_json() + "\n")
        metrics = aggregate_metrics(cases, predictions)
        (output_dir / f"{configuration.lower()}_metrics.json").write_text(
            metrics.model_dump_json(indent=2), encoding="utf-8"
        )

    with (output_dir / "summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["configuration", "case_id", "latency_ms", "prompt_tokens", "completion_tokens", "cost_usd", "refused", "error_code"],
        )
        writer.writeheader()
        for item in all_predictions:
            writer.writerow({name: getattr(item, name) for name in writer.fieldnames})
    failed_predictions = [item for item in all_predictions if item.error_code]
    source_unchanged = source_at_start == _source_fingerprint()
    model_honored = not args.model or args.model.casefold() == "auto" or all(
        item.model == args.model for item in all_predictions if not item.error_code
    )
    (output_dir / "run_manifest.json").write_text(
        json.dumps({
            "valid": not failed_predictions and source_unchanged and model_honored,
            "runtime_source_unchanged": source_unchanged,
            "requested_model_honored": model_honored,
            "scientific_benchmark_certified": False,
            "prediction_count": len(all_predictions),
            "error_count": len(failed_predictions),
            "failed_cases": [
                {"configuration": item.configuration, "case_id": item.case_id, "error_code": item.error_code}
                for item in failed_predictions
            ],
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if failed_predictions and not args.allow_run_errors:
        raise RuntimeError(
            f"Evaluation completed with {len(failed_predictions)} failed prediction(s). "
            f"Diagnostic outputs: {output_dir}"
        )
    if not source_unchanged or not model_honored:
        raise RuntimeError(f"Evaluation source/model changed; diagnostic outputs: {output_dir}")
    return output_dir


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--split", choices=("train", "dev", "test"), default="dev")
    parser.add_argument("--configuration", choices=(*CONFIGURATIONS, "all"), default="all")
    parser.add_argument("--model", default=None)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20260914)
    parser.add_argument("--output-dir", default="evaluation/results")
    parser.add_argument("--allow-test", action="store_true")
    parser.add_argument("--expected-dataset-sha256", help="Reviewed JSONL SHA-256; mandatory for test split")
    parser.add_argument(
        "--allow-run-errors",
        action="store_true",
        help="Return success despite failed predictions; never use for reported experiment results",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate the selected benchmark split without loading DB or model services",
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    try:
        if arguments.validate_only:
            selected_cases = _validated_cases(
                Path(arguments.dataset).resolve(),
                arguments.split,
                allow_test=arguments.allow_test,
                expected_checksum=arguments.expected_dataset_sha256,
                configurations=(
                    list(CONFIGURATIONS)
                    if arguments.configuration == "all"
                    else [arguments.configuration]
                ),
            )
            print(json.dumps({
                "valid": True,
                "dataset": selected_cases[0].dataset,
                "dataset_version": selected_cases[0].dataset_version,
                "split": arguments.split,
                "case_count": len(selected_cases),
            }, ensure_ascii=False))
        else:
            print(asyncio.run(run(arguments)))
    except (ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
