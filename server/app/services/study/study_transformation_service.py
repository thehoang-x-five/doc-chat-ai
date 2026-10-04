"""Durable orchestration for source-grounded study transformations."""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable
from uuid import UUID, uuid4

from sqlalchemy import desc, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document, Job, JobStatus, JobType, StudyArtifact, StudyFlashcardDeck, StudyQuizSet
from app.services.study.study_practice_service import PROMPT_CONTRACT_VERSION, READY_STATUSES, StudyPracticeService
from app.services.study.study_quality_service import StudyArtifactQualityService, StudyQualityReport
from app.services.study.study_visual_service import StudyVisualService

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[str, int, dict[str, Any] | None], Awaitable[None]]


class StudyRunCapacityError(ValueError):
    """Raised when durable study work exceeds per-user/workspace capacity."""


class StudyTransformationService:
    """Own the lifecycle of a transformation run from queue to persisted output."""

    SUPPORTED_TYPES = {
        "summary",
        "study_guide",
        "key_concepts",
        "faq",
        "quiz",
        "flashcards",
        "compare_sources",
        "mind_map",
        "audio_script",
        "mock_exam",
        "study_plan",
        "annotated_reading",
        "canvas_board",
        "case_study",
        "exam_outline",
        "five_min_lesson",
    }

    TERMINAL_STATUSES = {JobStatus.DONE, JobStatus.ERROR, JobStatus.CANCELED}
    ACTIVE_STATUSES = {JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING}
    MAX_ACTIVE_RUNS_PER_USER = 4
    MAX_ACTIVE_RUNS_PER_WORKSPACE = 20

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_run(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        config: dict[str, Any],
        idempotency_key: str,
        commit: bool = True,
    ) -> tuple[Job, bool]:
        config = dict(config)
        artifact_type = str(config.get("artifact_type") or "").strip()
        if artifact_type not in self.SUPPORTED_TYPES:
            raise ValueError(f"Unsupported transformation type: {artifact_type}")
        if not (
            str(config.get("source_text") or "").strip()
            or config.get("document_ids")
        ):
            ready_result = await self.db.execute(
                select(Document.id)
                .where(
                    Document.workspace_id == workspace_id,
                    Document.status.in_(READY_STATUSES),
                )
                .order_by(desc(Document.created_at))
                .limit(100)
            )
            ready_document_ids = list(ready_result.scalars().all())
            if not ready_document_ids:
                raise ValueError("Select at least one learning source or provide manual content.")
            # Empty Chat source selection means all ready workspace materials. Snapshot it
            # so retries remain reproducible even if the library changes later.
            config["document_ids"] = [str(value) for value in ready_document_ids]
        await self._validate_documents(workspace_id, config.get("document_ids") or [])

        existing = await self._find_idempotent(workspace_id, user_id, idempotency_key)
        if existing:
            return existing, False
        await self._enforce_capacity(workspace_id, user_id)

        trace_id = uuid4().hex[:12]
        job = Job(
            workspace_id=workspace_id,
            created_by=user_id,
            type=JobType.TRANSFORMATION,
            status=JobStatus.QUEUED,
            progress=0,
            step="queued",
            config_json=config,
            result_json={},
            runtime_metadata_json={
                "trace_id": trace_id,
                "origin": config.get("origin") or "transformations",
                "parent_trace_id": config.get("parent_trace_id"),
                "conversation_id": config.get("conversation_id"),
                "quality": {},
                "dispatch": {
                    "status": "pending",
                    "attempts": 0,
                    "available_at": datetime.now(timezone.utc).isoformat(),
                },
                "events": [{"stage": "queued", "at": datetime.now(timezone.utc).isoformat()}],
            },
            idempotency_key=idempotency_key,
            attempt=0,
            max_attempts=2,
        )
        try:
            async with self.db.begin_nested():
                self.db.add(job)
                await self.db.flush()
        except IntegrityError:
            existing = await self._find_idempotent(workspace_id, user_id, idempotency_key)
            if existing:
                return existing, False
            raise
        if commit:
            await self.db.commit()
            await self.db.refresh(job)
        return job, True

    async def enqueue(self, job: Job) -> Job:
        # Broker delivery is retried from the durable pending row. A temporary
        # broker outage must not turn an accepted transformation into ERROR.
        await self.dispatch_pending(run_ids=[job.id])
        refreshed = await self._get_any_run(job.id)
        return refreshed or job

    async def dispatch_pending(
        self,
        *,
        run_ids: list[UUID] | None = None,
        limit: int = 20,
        raise_on_error: bool = False,
    ) -> int:
        """Publish committed transformation jobs to Celery with DB-backed retry state."""
        from app.queue.tasks.study import process_study_transformation

        now = datetime.now(timezone.utc)
        query = (
            select(Job)
            .where(
                Job.type == JobType.TRANSFORMATION,
                Job.status == JobStatus.QUEUED,
                Job.celery_task_id.is_(None),
            )
            .order_by(Job.created_at.asc())
            .limit(max(1, min(limit, 100)))
            .with_for_update(skip_locked=True)
        )
        if run_ids is not None:
            if not run_ids:
                return 0
            query = query.where(Job.id.in_(run_ids))
        jobs = list((await self.db.execute(query)).scalars().all())
        published = 0
        first_error: Exception | None = None
        for queued in jobs:
            metadata = dict(queued.runtime_metadata_json or {})
            dispatch = dict(metadata.get("dispatch") or {})
            available_at = dispatch.get("available_at")
            if available_at:
                try:
                    if datetime.fromisoformat(str(available_at)) > now:
                        continue
                except ValueError:
                    pass
            try:
                task = process_study_transformation.apply_async(
                    args=[str(queued.id)],
                    queue="study",
                )
            except Exception as exc:
                attempts = int(dispatch.get("attempts") or 0) + 1
                dispatch.update({
                    "status": "pending",
                    "attempts": attempts,
                    "last_error": str(exc)[:1000],
                    "available_at": (
                        now + timedelta(seconds=min(300, 2 ** min(attempts, 8)))
                    ).isoformat(),
                })
                metadata["dispatch"] = dispatch
                queued.runtime_metadata_json = metadata
                first_error = first_error or exc
                continue

            queued.celery_task_id = task.id
            dispatch.update({
                "status": "published",
                "attempts": int(dispatch.get("attempts") or 0) + 1,
                "published_at": now.isoformat(),
                "available_at": None,
                "last_error": None,
            })
            metadata["dispatch"] = dispatch
            queued.runtime_metadata_json = metadata
            published += 1
        if jobs:
            await self.db.commit()
        if first_error is not None and raise_on_error:
            raise first_error
        return published

    async def get_run(self, run_id: UUID, user_id: UUID) -> Job | None:
        result = await self.db.execute(
            select(Job).where(
                Job.id == run_id,
                Job.type == JobType.TRANSFORMATION,
                Job.created_by == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_runs(
        self,
        workspace_id: UUID,
        user_id: UUID,
        *,
        active_only: bool = False,
        limit: int = 30,
    ) -> list[Job]:
        query = select(Job).where(
            Job.workspace_id == workspace_id,
            Job.created_by == user_id,
            Job.type == JobType.TRANSFORMATION,
        )
        if active_only:
            query = query.where(Job.status.in_([JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING]))
        result = await self.db.execute(query.order_by(desc(Job.created_at)).limit(max(1, min(limit, 100))))
        return list(result.scalars().all())

    async def cancel(self, run: Job) -> Job:
        if run.status in self.TERMINAL_STATUSES:
            return run
        if run.celery_task_id:
            from app.queue.celery_app import celery_app

            try:
                celery_app.control.revoke(run.celery_task_id, terminate=False)
            except Exception as exc:
                # DB state is authoritative. The worker rechecks it between stages.
                logger.warning("Could not revoke study task %s: %s", run.celery_task_id, exc)
        run.status = JobStatus.CANCELED
        run.step = "canceled"
        run.finished_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(run)
        return run

    async def retry(self, run: Job) -> Job:
        if run.status != JobStatus.ERROR:
            raise ValueError("Only failed transformation runs can be retried.")
        if run.attempt >= run.max_attempts:
            raise ValueError("This transformation has reached its retry limit.")
        await self._enforce_capacity(run.workspace_id, run.created_by)
        # QUEUED + no Celery id is the durable dispatch contract. RETRYING is
        # reserved for a worker-owned retry and is intentionally not polled by
        # dispatch_pending(), otherwise two publishers could race the worker.
        run.status = JobStatus.QUEUED
        run.step = "retry_queued"
        run.progress = 0
        run.error_message = None
        run.finished_at = None
        run.celery_task_id = None
        metadata = dict(run.runtime_metadata_json or {})
        metadata["dispatch"] = {
            "status": "pending",
            "attempts": 0,
            "available_at": None,
            "last_error": None,
        }
        run.runtime_metadata_json = metadata
        await self.db.commit()
        return await self.enqueue(run)

    async def delete_run(self, run: Job) -> None:
        if run.status not in self.TERMINAL_STATUSES:
            raise ValueError("Cancel the active transformation before deleting it.")
        await self.db.delete(run)
        await self.db.commit()

    async def execute(self, run_id: UUID) -> dict[str, Any]:
        run = await self._get_any_run(run_id)
        if not run:
            raise ValueError("Transformation run not found")
        if run.status == JobStatus.CANCELED:
            return {}

        run.status = JobStatus.RUNNING
        run.step = "initializing"
        run.progress = 5
        run.attempt = int(run.attempt or 0) + 1
        run.started_at = run.started_at or datetime.now(timezone.utc)
        run.error_message = None
        await self._record_event(run, "initializing", 5)

        config = dict(run.config_json or {})
        artifact_type = str(config["artifact_type"])
        generated: StudyQuizSet | StudyFlashcardDeck | StudyArtifact | None = None
        try:
            await self._check_not_canceled(run)
            generated = await self._load_checkpoint(run, artifact_type)
            if generated is None:
                await self._record_event(run, "retrieving", 18)
                generated = await self._generate(run, config)
                await self._store_checkpoint(run, artifact_type, generated)
            else:
                await self._record_event(run, "resuming", 65, {"checkpoint": "generated"})

            await self._check_not_canceled(run)
            await self._record_event(run, "validating", 72)
            report = StudyArtifactQualityService.validate(
                artifact_type,
                generated,
                list(generated.source_chunks_json or []),
                int(config.get("count") or 8),
            )
            semantic_quality = await self._run_semantic_quality(generated)
            semantic_failures = self._semantic_failures(semantic_quality)

            if report.status == "fail" or semantic_failures:
                await self._delete_generated(generated)
                await self._clear_checkpoint(run)
                corrective_config = dict(config)
                violations = [*report.failures, *semantic_failures]
                corrective_config["repair_violations"] = violations
                await self._record_event(run, "correcting", 78, {"validation_failures": violations})
                generated = await self._generate(run, corrective_config)
                await self._store_checkpoint(run, artifact_type, generated)
                report = StudyArtifactQualityService.validate(
                    artifact_type,
                    generated,
                    list(generated.source_chunks_json or []),
                    int(config.get("count") or 8),
                )
                semantic_quality = await self._run_semantic_quality(generated)
                final_failures = self._semantic_failures(semantic_quality, final=True)
                if (
                    (report.status == "fail" or final_failures)
                    and artifact_type == "five_min_lesson"
                    and isinstance(generated, StudyArtifact)
                ):
                    await self._record_event(
                        run,
                        "structural_fallback",
                        80,
                        {"validation_failures": [*report.failures, *final_failures]},
                    )
                    await self._repair_five_min_lesson(generated)
                    await self._store_checkpoint(run, artifact_type, generated)
                    report = StudyArtifactQualityService.validate(
                        artifact_type,
                        generated,
                        list(generated.source_chunks_json or []),
                        int(config.get("count") or 8),
                    )
                    semantic_quality = await self._run_semantic_quality(generated)
                    final_failures = self._semantic_failures(semantic_quality, final=True)
                if report.status == "fail" or final_failures:
                    await self._delete_generated(generated)
                    await self._clear_checkpoint(run)
                    generated = None
                    raise ValueError("Generated output did not pass its quality contract after correction.")

            await self._attach_runtime_metadata(run, generated, report, semantic_quality, config)

            if artifact_type == "five_min_lesson" and isinstance(generated, StudyArtifact):
                await self._record_event(run, "rendering_media", 82)
                payload = dict((generated.meta_json or {}).get("render_payload") or {})
                lesson = payload.get("lesson_video") or {}
                scenes = lesson.get("scenes") or lesson.get("slides") or []
                visual_errors: list[dict[str, Any]] = []
                visual_service = StudyVisualService(self.db)
                for scene_index in range(len(scenes)):
                    await self._check_not_canceled(run)
                    try:
                        await visual_service.generate_lesson_scene(generated, scene_index, model=None)
                    except Exception as exc:
                        logger.warning(
                            "Visual generation failed for study run %s scene %s: %s",
                            run.id,
                            scene_index,
                            exc,
                        )
                        visual_errors.append(
                            {"scene_index": scene_index, "error": self._safe_error(exc)}
                        )
                    progress = 82 + int(14 * (scene_index + 1) / max(1, len(scenes)))
                    await self._record_event(run, "rendering_media", progress)
                meta = dict(generated.meta_json or {})
                completed_visuals = len((meta.get("visual_assets") or {}))
                meta["visual_status"] = (
                    "ready" if completed_visuals == len(scenes)
                    else "partial" if completed_visuals
                    else "unavailable"
                )
                meta["visual_count"] = completed_visuals
                meta["visual_errors"] = visual_errors
                generated.meta_json = meta
                await self.db.commit()

            result = self._result_reference(artifact_type, generated)
            run.result_json = result
            run.status = JobStatus.DONE
            run.step = "completed"
            run.progress = 100
            run.finished_at = datetime.now(timezone.utc)
            await self._record_event(run, "completed", 100)
            return result
        except Exception:
            if generated is not None and run.status == JobStatus.CANCELED:
                await self._delete_generated(generated)
            raise

    async def mark_failed(self, run_id: UUID, error: Exception) -> None:
        run = await self._get_any_run(run_id)
        if not run or run.status == JobStatus.CANCELED:
            return
        logger.exception("Study transformation %s failed", run_id, exc_info=error)
        run.status = JobStatus.ERROR
        run.step = "failed"
        run.error_message = self._safe_error(error)
        run.finished_at = datetime.now(timezone.utc)
        metadata = dict(run.runtime_metadata_json or {})
        metadata["error_type"] = type(error).__name__
        run.runtime_metadata_json = metadata
        await self._record_event(run, "failed", run.progress or 0)

    async def _generate(self, run: Job, config: dict[str, Any]):
        service = StudyPracticeService(self.db)
        common = {
            "workspace_id": run.workspace_id,
            "user_id": run.created_by,
            "title": config.get("title"),
            "source_text": config.get("source_text"),
            "instruction": config.get("instruction"),
            "document_ids": [UUID(value) for value in config.get("document_ids") or []],
            "model": config.get("model") or None,
            "output_language": config.get("output_language") or "vi",
            "repair_violations": config.get("repair_violations") or None,
        }
        artifact_type = str(config["artifact_type"])
        if artifact_type == "quiz":
            await self._record_event(run, "generating", 35)
            return await service.create_quiz(count=int(config.get("count") or 8), **common)
        if artifact_type == "flashcards":
            await self._record_event(run, "generating", 35)
            return await service.create_flashcards(count=int(config.get("count") or 12), **common)
        await self._record_event(run, "generating", 35)
        return await service.generate_artifact(
            artifact_type=artifact_type,
            artifact_options={
                "multiple_choice_count": config.get("multiple_choice_count"),
                "essay_count": config.get("essay_count"),
                "summary_level": config.get("summary_level"),
            },
            **common,
        )

    async def _attach_runtime_metadata(
        self,
        run: Job,
        generated: StudyQuizSet | StudyFlashcardDeck | StudyArtifact,
        report: StudyQualityReport,
        semantic_quality: dict[str, Any],
        config: dict[str, Any],
    ) -> None:
        meta = dict(generated.meta_json or {})
        run_meta = dict(run.runtime_metadata_json or {})
        quality = report.to_dict()
        quality["semantic"] = semantic_quality
        run_meta["quality"] = quality
        run_meta["provider"] = meta.get("provider")
        run_meta["model_used"] = meta.get("model_used")
        run_meta["model_requested"] = config.get("model") or "auto"
        run_meta["prompt_contract_version"] = PROMPT_CONTRACT_VERSION
        run_meta["output_language"] = config.get("output_language") or "vi"
        run.runtime_metadata_json = run_meta
        meta.update(
            {
                "transformation_run_id": str(run.id),
                "trace_id": run_meta.get("trace_id"),
                "model_requested": config.get("model") or "auto",
                "quality": quality,
                "evidence_map": report.evidence_map,
                "citation_map": self._citation_map(report.evidence_map),
            }
        )
        generated.meta_json = meta
        await self.db.commit()
        await self.db.refresh(generated)

    async def _repair_five_min_lesson(self, artifact: StudyArtifact) -> None:
        """Build a deterministic, source-bound scene script after format failures."""
        source_chunks = list(artifact.source_chunks_json or [])
        source_sentences: list[str] = []
        for chunk in source_chunks:
            content = re.sub(r"\s+", " ", str(chunk.get("content") or "")).strip()
            if not content:
                continue
            candidates = re.split(r"(?<=[.!?])\s+", content)
            source_sentences.extend(
                sentence.strip()
                for sentence in candidates
                if len(sentence.strip()) >= 35
            )
        if not source_sentences:
            raise ValueError("Source material is insufficient for a structured five-minute lesson.")

        while len(source_sentences) < 7:
            source_sentences.extend(source_sentences[: 7 - len(source_sentences)])
        scenes: list[str] = []
        for index, sentence in enumerate(source_sentences[:7], start=1):
            excerpt = sentence[:700].strip()
            short_message = excerpt[:240].rstrip(" ,;:")
            scenes.append(
                "\n".join(
                    [
                        f"## Cảnh {index} - Ý chính {index}",
                        "**Thời lượng:** 40 giây",
                        f"**Thông điệp:** {short_message}",
                        "**Nội dung minh họa:**",
                        f"- {excerpt}",
                        "- Liên hệ ý này với nội dung đã học ở cảnh trước.",
                        f"**Lời dẫn:** {excerpt}",
                        "**Hình minh họa:** Sơ đồ trực quan hóa các thành phần và quan hệ được nêu trong thông điệp.",
                    ]
                )
            )
        content = f"# {artifact.title}\n\n" + "\n\n".join(scenes)
        meta = dict(artifact.meta_json or {})
        meta.update(
            {
                "generation": "deterministic_structural_fallback",
                "render_payload": StudyPracticeService._build_render_payload(
                    "five_min_lesson",
                    artifact.title,
                    content,
                ),
            }
        )
        artifact.content_markdown = content
        artifact.meta_json = meta
        await self.db.commit()
        await self.db.refresh(artifact)

    async def _record_event(
        self,
        run: Job,
        stage: str,
        progress: int,
        details: dict[str, Any] | None = None,
    ) -> None:
        run.step = stage
        run.progress = max(0, min(100, progress))
        metadata = dict(run.runtime_metadata_json or {})
        events = list(metadata.get("events") or [])
        event: dict[str, Any] = {"stage": stage, "progress": run.progress, "at": datetime.now(timezone.utc).isoformat()}
        if details:
            event["details"] = details
        events.append(event)
        metadata["events"] = events[-50:]
        run.runtime_metadata_json = metadata
        await self.db.commit()
        await self.db.refresh(run)

    async def _check_not_canceled(self, run: Job) -> None:
        await self.db.refresh(run)
        if run.status == JobStatus.CANCELED:
            raise RuntimeError("Transformation was canceled")

    async def _delete_generated(self, generated: Any) -> None:
        await self.db.delete(generated)
        await self.db.commit()

    async def _store_checkpoint(self, run: Job, artifact_type: str, generated: Any) -> None:
        run.result_json = {
            "checkpoint": {
                "stage": "generated",
                **self._result_reference(artifact_type, generated),
            }
        }
        await self.db.commit()
        await self.db.refresh(run)

    async def _clear_checkpoint(self, run: Job) -> None:
        run.result_json = {}
        await self.db.commit()
        await self.db.refresh(run)

    async def _load_checkpoint(
        self,
        run: Job,
        artifact_type: str,
    ) -> StudyQuizSet | StudyFlashcardDeck | StudyArtifact | None:
        checkpoint = dict((run.result_json or {}).get("checkpoint") or {})
        output_id = checkpoint.get("output_id")
        if checkpoint.get("stage") != "generated" or not output_id:
            return None
        model = (
            StudyQuizSet if artifact_type == "quiz"
            else StudyFlashcardDeck if artifact_type == "flashcards"
            else StudyArtifact
        )
        result = await self.db.execute(
            select(model).where(
                model.id == UUID(str(output_id)),
                model.workspace_id == run.workspace_id,
                model.created_by == run.created_by,
            )
        )
        generated = result.scalar_one_or_none()
        if generated is None:
            await self._clear_checkpoint(run)
        return generated

    @staticmethod
    def _generated_text(generated: StudyQuizSet | StudyFlashcardDeck | StudyArtifact) -> str:
        if isinstance(generated, StudyQuizSet):
            return "\n".join(
                " ".join(
                    [
                        str(item.get("question") or ""),
                        *(str(option) for option in item.get("options") or []),
                        str(item.get("explanation") or ""),
                    ]
                )
                for item in generated.questions_json or []
            )
        if isinstance(generated, StudyFlashcardDeck):
            return "\n".join(
                f"{item.get('front') or ''} {item.get('back') or ''}"
                for item in generated.cards_json or []
            )
        return generated.content_markdown or ""

    async def _run_semantic_quality(
        self,
        generated: StudyQuizSet | StudyFlashcardDeck | StudyArtifact,
    ) -> dict[str, Any]:
        # Keep heavyweight optional quality dependencies out of API/worker startup.
        from app.services.quality.fact_checker import FactChecker
        from app.services.quality.grounding_verifier_service import GroundingVerifier
        from app.services.quality.hallucination_checker import HallucinationChecker

        answer = self._generated_text(generated)
        context = "\n\n".join(
            str(chunk.get("content") or "").strip()
            for chunk in generated.source_chunks_json or []
            if str(chunk.get("content") or "").strip()
        )
        if not context:
            return {"status": "skipped", "reason": "no_source_context"}

        hallucination_task = HallucinationChecker(use_llm=False).check_faithfulness(answer, context)
        grounding_task = asyncio.to_thread(GroundingVerifier().verify, answer, context)
        fact_task = asyncio.to_thread(FactChecker().verify_numerical_claims, answer)
        hallucination, grounding, fact = await asyncio.gather(
            hallucination_task,
            grounding_task,
            fact_task,
        )
        return {
            "status": "pass" if hallucination.is_faithful and grounding.is_grounded and fact.passed else "warning",
            "faithfulness": hallucination.to_dict(),
            "grounding": {
                "is_grounded": grounding.is_grounded,
                "confidence": round(float(grounding.confidence), 4),
                "reason": grounding.reason,
            },
            "fact_check": fact.to_dict(),
        }

    @staticmethod
    def _semantic_failures(quality: dict[str, Any], *, final: bool = False) -> list[str]:
        if quality.get("status") == "skipped":
            return []
        faithfulness = float((quality.get("faithfulness") or {}).get("faithfulness_score") or 0.0)
        grounding = float((quality.get("grounding") or {}).get("confidence") or 0.0)
        fact_passed = bool((quality.get("fact_check") or {}).get("passed", True))
        threshold = 0.12 if final else 0.2
        failures: list[str] = []
        if faithfulness < threshold:
            failures.append("Source faithfulness is critically low.")
        if grounding < threshold:
            failures.append("Source grounding is critically low.")
        if not fact_passed:
            failures.append("One or more numerical claims are inconsistent.")
        return failures

    @staticmethod
    def _citation_map(evidence_map: list[dict[str, Any]]) -> dict[str, Any]:
        citations: list[dict[str, Any]] = []
        unit_map: dict[str, list[int]] = {}
        citation_indexes: dict[tuple[Any, ...], int] = {}
        for evidence in evidence_map:
            if not evidence.get("supported") or not evidence.get("chunk_id"):
                continue
            key = (
                evidence.get("chunk_id"),
                evidence.get("document_id"),
                evidence.get("page"),
            )
            citation_index = citation_indexes.get(key)
            if citation_index is None:
                citation_index = len(citations) + 1
                citation_indexes[key] = citation_index
                citations.append(
                    {
                        "index": citation_index,
                        "chunk_id": evidence.get("chunk_id"),
                        "document_id": evidence.get("document_id"),
                        "document_title": evidence.get("document_title"),
                        "page": evidence.get("page"),
                        "score": evidence.get("overlap"),
                    }
                )
            unit_map[str(evidence.get("section_index", 0))] = [citation_index]
        return {"citations": citations, "units": unit_map}

    async def _validate_documents(self, workspace_id: UUID, document_ids: list[Any]) -> None:
        if not document_ids:
            return
        ids = [UUID(str(value)) for value in document_ids]
        result = await self.db.execute(
            select(Document.id).where(
                Document.id.in_(ids),
                Document.workspace_id == workspace_id,
                Document.status.in_(READY_STATUSES),
            )
        )
        found = set(result.scalars().all())
        if found != set(ids):
            raise ValueError("One or more selected learning sources are unavailable or not ready.")

    async def _find_idempotent(self, workspace_id: UUID, user_id: UUID, key: str) -> Job | None:
        result = await self.db.execute(
            select(Job).where(
                Job.workspace_id == workspace_id,
                Job.created_by == user_id,
                Job.idempotency_key == key,
                Job.type == JobType.TRANSFORMATION,
            )
        )
        return result.scalar_one_or_none()

    async def _enforce_capacity(self, workspace_id: UUID, user_id: UUID) -> None:
        user_count = await self.db.scalar(
            select(func.count(Job.id)).where(
                Job.type == JobType.TRANSFORMATION,
                Job.created_by == user_id,
                Job.status.in_(self.ACTIVE_STATUSES),
            )
        )
        if int(user_count or 0) >= self.MAX_ACTIVE_RUNS_PER_USER:
            raise StudyRunCapacityError(
                f"You already have {self.MAX_ACTIVE_RUNS_PER_USER} study tasks running. Wait or cancel one."
            )

        workspace_count = await self.db.scalar(
            select(func.count(Job.id)).where(
                Job.type == JobType.TRANSFORMATION,
                Job.workspace_id == workspace_id,
                Job.status.in_(self.ACTIVE_STATUSES),
            )
        )
        if int(workspace_count or 0) >= self.MAX_ACTIVE_RUNS_PER_WORKSPACE:
            raise StudyRunCapacityError("This workspace study queue is temporarily full.")

    async def _get_any_run(self, run_id: UUID) -> Job | None:
        result = await self.db.execute(
            select(Job).where(Job.id == run_id, Job.type == JobType.TRANSFORMATION)
        )
        return result.scalar_one_or_none()

    @staticmethod
    def _result_reference(artifact_type: str, generated: Any) -> dict[str, Any]:
        if artifact_type == "quiz":
            kind = "quiz"
        elif artifact_type == "flashcards":
            kind = "flashcards"
        else:
            kind = "artifact"
        return {"kind": kind, "output_id": str(generated.id), "artifact_type": artifact_type}

    @staticmethod
    def _safe_error(error: Exception) -> str:
        if isinstance(error, ValueError):
            return str(error)[:1000]
        name = type(error).__name__
        if "Quota" in name or "RateLimit" in name:
            return "The selected AI model is temporarily unavailable or out of quota."
        return "The transformation could not be completed. Check the selected model and source content."


def transformation_run_payload(run: Job) -> dict[str, Any]:
    """Normalize a generic Job into the stable study-run API contract."""
    config = dict(run.config_json or {})
    metadata = dict(run.runtime_metadata_json or {})
    return {
        "id": run.id,
        "workspace_id": run.workspace_id,
        "created_by": run.created_by,
        "artifact_type": config.get("artifact_type") or "unknown",
        "title": config.get("title") or "Transformation",
        "status": run.status,
        "stage": run.step,
        "progress": run.progress or 0,
        "error": run.error_message,
        "trace_id": metadata.get("trace_id") or "",
        "attempt": run.attempt or 0,
        "max_attempts": run.max_attempts or 2,
        "result": dict(run.result_json or {}),
        "quality": dict(metadata.get("quality") or {}),
        "created_at": run.created_at,
        "updated_at": run.updated_at,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
    }
