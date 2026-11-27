"""Transactional persistence, optimistic checkpoints, leases and outbox events."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

from fastapi.encoders import jsonable_encoder
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import (
    AgentDecision,
    AgentEvidence,
    AgentRun,
    AgentStep,
    AgentToolCall,
    HumanApproval,
    StudyRecommendation,
    WorkflowOutbox,
)
from app.services.agentic.contracts import (
    EVENT_SCHEMA_VERSION,
    AgentEventEnvelope,
    AgentStepPlan,
    Evidence,
    ExecutionContext,
    LearningDecision,
    RunBudget,
    RunProvenance,
    VerificationResult,
)


class StateConflict(RuntimeError):
    pass


class LeaseConflict(RuntimeError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _terminal_team_tasks(state, status):
    if not state.get("team_tasks"):
        return state
    return {**state, "team_tasks": {key: {**task, "state": status}
        if task.get("state") not in {"result_published", "needs_input", "failed", "cancelled", "deferred", "blocked", "waiting_human", "interrupted"} else task
        for key, task in state["team_tasks"].items()}}


class AgentRunRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def _locked_run(self, run_id: UUID) -> AgentRun:
        result = await self.session.execute(
            select(AgentRun).where(AgentRun.id == run_id).with_for_update()
            .execution_options(populate_existing=True)
        )
        run = result.scalar_one_or_none()
        if run is None:
            raise LookupError(f"Agent run not found: {run_id}")
        return run

    async def _event_by_idempotency_key(
        self,
        run_id: UUID,
        event_type: str,
        idempotency_key: str,
    ) -> AgentEventEnvelope | None:
        rows = list((await self.session.execute(
            select(WorkflowOutbox)
            .where(
                WorkflowOutbox.run_id == run_id,
                WorkflowOutbox.event_type == event_type,
            )
            .order_by(WorkflowOutbox.sequence)
        )).scalars().all())
        row = next(
            (
                item
                for item in rows
                if (item.payload_json or {}).get("idempotency_key")
                == idempotency_key
            ),
            None,
        )
        if row is None:
            return None
        return AgentEventEnvelope(
            event_id=row.event_id,
            run_id=run_id,
            sequence=row.sequence,
            event_type=row.event_type,
            occurred_at=row.created_at,
            payload=row.payload_json,
        )

    @staticmethod
    def _new_event(
        run: AgentRun,
        event_type: str,
        payload: dict[str, Any],
        step_id: UUID | None = None,
    ) -> tuple[AgentEventEnvelope, WorkflowOutbox]:
        run.event_sequence += 1
        envelope = AgentEventEnvelope(
            run_id=run.id,
            sequence=run.event_sequence,
            event_type=event_type,
            payload=jsonable_encoder(payload),
        )
        outbox = WorkflowOutbox(
            event_id=envelope.event_id,
            aggregate_id=run.id,
            run_id=run.id,
            step_id=step_id,
            event_type=event_type,
            schema_version=EVENT_SCHEMA_VERSION,
            sequence=envelope.sequence,
            payload_json=envelope.payload,
        )
        return envelope, outbox

    async def create_run(
        self,
        *,
        context: ExecutionContext,
        goal: str,
        plan: list[AgentStepPlan],
        budget: RunBudget,
        provenance: RunProvenance,
        trace_id: str | None,
    ) -> AgentEventEnvelope:
        run = AgentRun(
            id=context.run_id,
            workspace_id=context.workspace_id,
            user_id=context.user_id,
            conversation_id=context.conversation_id,
            request_message_id=context.request_message_id,
            goal=goal,
            route="multi_agent",
            variant=context.workflow_variant.value,
            status="running",
            workflow_version=provenance.workflow_version,
            state_version=1,
            event_sequence=0,
            state_json={
                "current_step": 0,
                "replan_count": 0,
                "status": "running",
                "evidence_scope": context.evidence_scope,
                "checkpoint_phase": "planned",
                "resume_attempts": 0,
                "execution_context": context.model_dump(mode="json"),
                **({"team_task_store": "team-task-store:v1"} if context.group_snapshot
                   and not context.parent_run_id and provenance.workflow_version in {
                       "independent-agents:v2", "independent-agents:v3"} else {}),
                **({"parent_run_id": str(context.parent_run_id)} if context.parent_run_id else {}),
            },
            plan_json=[item.model_dump(mode="json") for item in plan],
            budget_json=budget.model_dump(mode="json"),
            provenance_json=provenance.model_dump(mode="json"),
            trace_id=trace_id,
        )
        self.session.add(run)
        envelope, outbox = self._new_event(
            run,
            "run_started",
            {
                "route": run.route,
                "variant": run.variant,
                "workflow_version": run.workflow_version,
                "evidence_scope": context.evidence_scope,
                "plan": run.plan_json,
                "budget": run.budget_json,
            },
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def start_step(self, run_id: UUID, plan: AgentStepPlan) -> tuple[AgentStep, AgentEventEnvelope]:
        run = await self._locked_run(run_id)
        if run.status != "running":
            raise StateConflict("Cannot start a step on an inactive Agent run")
        latest = (
            await self.session.execute(
                select(AgentStep)
                .where(
                    AgentStep.run_id == run_id,
                    AgentStep.step_key == plan.step_key,
                )
                .order_by(AgentStep.attempt.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if (
            latest is not None
            and latest.status == "running"
            and latest.lease_expires_at is not None
            and latest.lease_expires_at > _now()
        ):
            raise LeaseConflict(
                f"Step {latest.id} already has an active execution lease"
            )
        if latest is not None and latest.status == "running":
            latest.status = "failed"
            latest.error_code = "AGENT_PROCESS_INTERRUPTED"
            latest.completed_at = _now()
            latest.lease_owner = None
            latest.lease_token = None
            latest.lease_expires_at = None
        step = AgentStep(
            run_id=run_id,
            step_key=plan.step_key,
            sequence=plan.sequence,
            agent=plan.agent,
            objective=plan.objective,
            status="running",
            attempt=(latest.attempt + 1) if latest is not None else 1,
            started_at=_now(),
            input_summary=plan.objective[:1000],
        )
        self.session.add(step)
        await self.session.flush()
        run.state_version += 1
        run.state_json = {**(run.state_json or {}), "current_step": plan.sequence, "status": "running"}
        envelope, outbox = self._new_event(
            run,
            "step_started",
            {
                "step_id": str(step.id),
                "step_key": step.step_key,
                "sequence": step.sequence,
                "agent": step.agent,
                "objective": step.objective,
            },
            step.id,
        )
        self.session.add(outbox)
        await self.session.commit()
        return step, envelope

    async def merge_checkpoint(
        self,
        run_id: UUID,
        *,
        phase: str,
        payload: dict[str, Any] | None = None,
    ) -> int:
        """Merge a restart-safe checkpoint without replacing unrelated state."""
        run = await self._locked_run(run_id)
        if run.status != "running":
            raise StateConflict("Cannot checkpoint an inactive Agent run")
        run.state_version += 1
        run.state_json = {
            **(run.state_json or {}),
            **jsonable_encoder(payload or {}),
            "checkpoint_phase": phase,
            "status": run.status,
        }
        await self.session.commit()
        return run.state_version

    async def claim_recovery_run(
        self,
        run_id: UUID,
        *,
        owner: str,
        lease_seconds: int,
    ) -> UUID | None:
        """Atomically claim one queued recovery delivery.

        ``resume_queued -> running`` is the ownership CAS. A duplicate Celery
        delivery observes zero updated rows and must not execute any Agent step.
        """
        token = uuid4()
        now = _now()
        result = await self.session.execute(
            update(AgentRun)
            .where(
                AgentRun.id == run_id,
                AgentRun.variant == "p3",
                AgentRun.status == "resume_queued",
                AgentRun.workflow_version.not_like("independent-agents:%"),
                AgentRun.workflow_version.not_like("agent-actor:%"),
                AgentRun.response_message_id.is_(None),
                or_(
                    AgentRun.recovery_lease_expires_at.is_(None),
                    AgentRun.recovery_lease_expires_at < now,
                ),
            )
            .values(
                status="running",
                recovery_lease_owner=owner,
                recovery_lease_token=token,
                recovery_lease_expires_at=now + timedelta(seconds=lease_seconds),
                recovery_heartbeat_at=now,
                updated_at=now,
            )
        )
        if result.rowcount != 1:
            await self.session.rollback()
            return None
        await self.session.commit()
        return token

    async def resume_run(
        self,
        run_id: UUID,
        *,
        recovery_lease_token: UUID,
    ) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        if run.variant != "p3":
            raise StateConflict("Only P3 runs support durable resume")
        if run.status in {"completed", "refused", "failed", "cancelled"}:
            raise StateConflict(f"Agent run {run_id} is already terminal")
        if (
            run.status != "running"
            or run.recovery_lease_token != recovery_lease_token
            or run.recovery_lease_expires_at is None
            or run.recovery_lease_expires_at <= _now()
        ):
            raise LeaseConflict(f"Recovery lease lost for run {run_id}")
        run.error_code = None
        run.completed_at = None
        run.state_version += 1
        run.state_json = {**(run.state_json or {}), "status": "running"}
        envelope, outbox = self._new_event(
            run,
            "run_resumed",
            {
                "checkpoint_phase": (run.state_json or {}).get("checkpoint_phase"),
                "resume_attempts": (run.state_json or {}).get("resume_attempts", 0),
            },
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def heartbeat_recovery_lease(
        self,
        run_id: UUID,
        token: UUID,
        *,
        lease_seconds: int,
    ) -> None:
        now = _now()
        result = await self.session.execute(
            update(AgentRun)
            .where(
                AgentRun.id == run_id,
                AgentRun.status == "running",
                AgentRun.recovery_lease_token == token,
                AgentRun.recovery_lease_expires_at > now,
            )
            .values(
                recovery_heartbeat_at=now,
                recovery_lease_expires_at=now + timedelta(seconds=lease_seconds),
                updated_at=now,
            )
        )
        if result.rowcount != 1:
            await self.session.rollback()
            raise LeaseConflict(f"Recovery lease lost for run {run_id}")
        await self.session.commit()

    async def release_recovery_lease(
        self,
        run_id: UUID,
        token: UUID,
        *,
        requeue: bool,
    ) -> bool:
        values: dict[str, Any] = {
            "recovery_lease_owner": None,
            "recovery_lease_token": None,
            "recovery_lease_expires_at": None,
            "recovery_heartbeat_at": None,
            "updated_at": _now(),
        }
        if requeue:
            values["status"] = "resume_queued"
        result = await self.session.execute(
            update(AgentRun)
            .where(
                AgentRun.id == run_id,
                AgentRun.recovery_lease_token == token,
                AgentRun.status == "running",
            )
            .values(**values)
        )
        await self.session.commit()
        return result.rowcount == 1

    async def fail_queued_recovery(self, run_id: UUID, error_code: str) -> bool:
        """Fail only an unclaimed queued recovery run.

        Locking and checking the queue state in one transaction prevents an
        exhausted delivery from terminalizing a run claimed by another worker.
        """
        run = (
            await self.session.execute(
                select(AgentRun)
                .where(
                    AgentRun.id == run_id,
                    AgentRun.status == "resume_queued",
                    AgentRun.response_message_id.is_(None),
                    AgentRun.recovery_lease_token.is_(None),
                    AgentRun.recovery_lease_owner.is_(None),
                )
                .with_for_update(skip_locked=True)
            )
        ).scalar_one_or_none()
        if run is None:
            await self.session.rollback()
            return False

        await self._close_running_steps(
            run_id,
            status="failed",
            error_code=error_code,
        )
        run.status = "failed"
        run.error_code = error_code
        run.completed_at = _now()
        run.state_version += 1
        run.state_json = {**_terminal_team_tasks(run.state_json or {}, "failed"), "status": "failed"}
        await self._close_team_execution(run,
            status="interrupted" if error_code in {"AGENT_PROCESS_INTERRUPTED", "AGENT_TEAM_LEASE_EXPIRED"} else "failed",
            reason="lease_expired" if error_code == "AGENT_TEAM_LEASE_EXPIRED" else "AGENT_PROCESS_INTERRUPTED" if error_code == "AGENT_PROCESS_INTERRUPTED" else "execution_failed")
        envelope, outbox = self._new_event(
            run,
            "failed",
            {"error_code": error_code, "retryable": False},
        )
        del envelope
        self.session.add(outbox)
        await self.session.commit()
        return True

    async def latest_step(self, run_id: UUID, step_key: str) -> AgentStep | None:
        return (
            await self.session.execute(
                select(AgentStep)
                .where(AgentStep.run_id == run_id, AgentStep.step_key == step_key)
                .order_by(AgentStep.attempt.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

    async def complete_step(
        self,
        step_id: UUID,
        *,
        output_summary: str,
        confidence: float | None = None,
        error_code: str | None = None,
        provider_used: str | None = None,
        model_used: str | None = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cost_usd: float = 0.0,
    ) -> None:
        step = await self.session.scalar(select(AgentStep).where(AgentStep.id == step_id)
            .with_for_update().execution_options(populate_existing=True))
        if step is None:
            raise LookupError(f"Agent step not found: {step_id}")
        if step.status == "cancelled":
            # Stop has already acknowledged this step. Late results are ignored.
            return
        step.status = "failed" if error_code else "completed"
        step.output_summary = output_summary[:2000]
        step.confidence = confidence
        step.error_code = error_code
        step.provider_used = provider_used
        step.model_used = model_used
        step.input_tokens = max(0, input_tokens)
        step.output_tokens = max(0, output_tokens)
        step.cost_usd = max(0.0, cost_usd)
        step.completed_at = _now()
        step.lease_owner = None
        step.lease_token = None
        step.lease_expires_at = None
        await self.session.commit()

    async def record_tool_call(
        self,
        *,
        run_id: UUID,
        step_id: UUID,
        tool_name: str,
        tool_version: str,
        risk: str,
        idempotency_key: str,
        tool_input: dict[str, Any],
        success: bool,
        output_summary: str,
        latency_ms: int,
        error_code: str | None,
    ) -> AgentToolCall:
        normalized = jsonable_encoder(tool_input)
        input_hash = hashlib.sha256(
            __import__("json").dumps(normalized, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        row = AgentToolCall(
            run_id=run_id,
            step_id=step_id,
            tool_name=tool_name,
            tool_version=tool_version,
            risk=risk,
            normalized_input_hash=input_hash,
            input_json={
                "query_summary": str(tool_input.get("query") or "")[:300],
                "top_k": tool_input.get("top_k"),
                "channels": tool_input.get("channels") or [],
                "image_hash": tool_input.get("image_hash"),
                "mime_type": tool_input.get("mime_type"),
            },
            output_summary=output_summary[:2000],
            status="completed" if success else "failed",
            latency_ms=latency_ms,
            idempotency_key=idempotency_key,
            error_code=error_code,
            completed_at=_now(),
        )
        self.session.add(row)
        try:
            await self.session.commit()
            return row
        except IntegrityError:
            await self.session.rollback()
            result = await self.session.execute(
                select(AgentToolCall).where(AgentToolCall.idempotency_key == idempotency_key)
            )
            existing = result.scalar_one_or_none()
            if existing is None:
                raise
            return existing

    async def persist_evidence(
        self,
        run_id: UUID,
        step_id: UUID,
        evidence: list[Evidence],
    ) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        step = await self.session.get(AgentStep, step_id)
        if step is None:
            raise LookupError(f"Agent step not found: {step_id}")
        operation_key = hashlib.sha256(
            f"{run_id}:{step.step_key}:evidence".encode("utf-8")
        ).hexdigest()
        existing_event = await self._event_by_idempotency_key(
            run_id, "evidence_found", operation_key
        )
        if existing_event is not None:
            return existing_event
        existing_ids = set(
            (
                await self.session.execute(
                    select(AgentEvidence.id).where(AgentEvidence.run_id == run_id)
                )
            ).scalars().all()
        )
        for item in evidence:
            if item.id in existing_ids:
                continue
            self.session.add(
                AgentEvidence(
                    id=item.id,
                    run_id=run_id,
                    source_type=item.source_type,
                    modality=item.modality,
                    document_id=item.document_id,
                    chunk_id=item.chunk_id,
                    artifact_id=item.artifact_id,
                    title=item.title,
                    excerpt=item.excerpt,
                    locator_json=item.locator.model_dump(mode="json", exclude_none=True),
                    retrieval_score=item.retrieval_score,
                    rerank_score=item.rerank_score,
                    provenance_json=item.provenance,
                    content_hash=item.content_hash,
                    access_scope=item.access_scope,
                    tool_name=item.tool_name,
                    tool_version=item.tool_version,
                )
            )
        run.state_version += 1
        envelope, outbox = self._new_event(
            run,
            "evidence_found",
            {
                "step_id": str(step_id),
                "idempotency_key": operation_key,
                "count": len(evidence),
                "evidence": [
                    {
                        "id": str(item.id),
                        "source_type": item.source_type,
                        "modality": item.modality,
                        "document_id": str(item.document_id) if item.document_id else None,
                        "chunk_id": str(item.chunk_id) if item.chunk_id else None,
                        "title": item.title,
                        "locator": item.locator.model_dump(mode="json", exclude_none=True),
                        "score": item.rerank_score or item.retrieval_score,
                    }
                    for item in evidence
                ],
            },
            step_id,
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def record_verification(
        self,
        run_id: UUID,
        step_id: UUID,
        verification: VerificationResult,
    ) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        step = await self.session.get(AgentStep, step_id)
        if step is None:
            raise LookupError(f"Agent step not found: {step_id}")
        idempotency_key = hashlib.sha256(
            f"{run_id}:{step.step_key}:verification".encode("utf-8")
        ).hexdigest()
        existing_event = await self._event_by_idempotency_key(
            run_id, "verification", idempotency_key
        )
        if existing_event is not None:
            return existing_event
        evidence_ids = list(
            dict.fromkeys(evidence_id for claim in verification.claims for evidence_id in claim.evidence_ids)
        )
        self.session.add(
            AgentDecision(
                run_id=run_id,
                step_id=step_id,
                decision_type="claim_verification",
                options_json=["accept", "retrieve_more", "revise", "refuse"],
                selected_option=verification.action.value,
                rationale_summary=verification.summary,
                confidence=verification.confidence,
                evidence_ids=evidence_ids,
                idempotency_key=idempotency_key,
            )
        )
        run.state_version += 1
        envelope, outbox = self._new_event(
            run,
            "verification",
            {
                "step_id": str(step_id),
                "idempotency_key": idempotency_key,
                "action": verification.action.value,
                "confidence": verification.confidence,
                "summary": verification.summary,
                "claims": [item.model_dump(mode="json") for item in verification.claims],
            },
            step_id,
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def record_learning_decision(
        self,
        run_id: UUID,
        step_id: UUID,
        context: ExecutionContext,
        decision: LearningDecision,
        *,
        commit: bool = True,
    ) -> list[AgentEventEnvelope]:
        run = await self._locked_run(run_id)
        idempotency_key = hashlib.sha256(
            f"{run_id}:learning_recommendation".encode("utf-8")
        ).hexdigest()
        existing_learning = await self._event_by_idempotency_key(
            run_id, "learning_decision", idempotency_key
        )
        if existing_learning is not None:
            events = [existing_learning]
            existing_approval = await self._event_by_idempotency_key(
                run_id, "approval_required", idempotency_key
            )
            if existing_approval is not None:
                events.append(existing_approval)
            return events
        primary = decision.primary_action
        decision_row = AgentDecision(
            run_id=run_id,
            step_id=step_id,
            decision_type="learning_recommendation",
            options_json=[
                primary.action_type.value,
                *[item.action_type.value for item in decision.alternatives],
            ],
            selected_option=primary.action_type.value,
            rationale_summary=decision.rationale_summary,
            confidence=decision.confidence,
            evidence_ids=primary.evidence_ids,
            approval_required=decision.approval_required,
            status="pending_approval" if decision.approval_required else "resolved",
            idempotency_key=idempotency_key,
        )
        self.session.add(decision_row)
        await self.session.flush()
        recommendation = StudyRecommendation(
            run_id=run_id,
            decision_id=decision_row.id,
            user_id=context.user_id,
            workspace_id=context.workspace_id,
            action_type=primary.action_type.value,
            title=primary.title,
            rationale_summary=decision.rationale_summary,
            confidence=decision.confidence,
            priority_score=primary.priority_score,
            expected_benefit=primary.expected_benefit,
            estimated_minutes=primary.estimated_minutes,
            difficulty=primary.difficulty,
            evidence_ids=primary.evidence_ids,
            alternatives_json=[item.model_dump(mode="json") for item in decision.alternatives],
            approval_required=decision.approval_required,
            status="pending_approval" if decision.approval_required else "proposed",
            algorithm_version=decision.algorithm_version,
        )
        self.session.add(recommendation)
        approval = None
        if decision.approval_required:
            approval = HumanApproval(
                run_id=run_id,
                decision_id=decision_row.id,
                requested_action=primary.title,
                status="pending",
            )
            self.session.add(approval)
        await self.session.flush()

        run.state_version += 1
        run.state_json = {
            **(run.state_json or {}),
            "learning_decision": {
                "recommendation_id": str(recommendation.id),
                "action_type": primary.action_type.value,
                "approval_required": decision.approval_required,
            },
        }
        if approval is not None:
            from app.services.agentic.approval_policy import bind_study_approval
            await bind_study_approval(self.session, run, approval, recommendation)
        event, outbox = self._new_event(
            run,
            "learning_decision",
            {
                "step_id": str(step_id),
                "idempotency_key": idempotency_key,
                "recommendation_id": str(recommendation.id),
                "decision": decision.model_dump(mode="json"),
            },
            step_id,
        )
        self.session.add(outbox)
        events = [event]
        if approval is not None:
            approval_event, approval_outbox = self._new_event(
                run,
                "approval_required",
                {
                    "idempotency_key": idempotency_key,
                    "approval_id": str(approval.id),
                    "decision_id": str(decision_row.id),
                    "recommendation_id": str(recommendation.id),
                    "requested_action": approval.requested_action,
                },
                step_id,
            )
            self.session.add(approval_outbox)
            events.append(approval_event)
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        return events

    async def record_replan(
        self,
        run_id: UUID,
        *,
        replan_count: int,
        added_steps: list[AgentStepPlan],
    ) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        operation_key = hashlib.sha256(
            f"{run_id}:replan:{replan_count}".encode("utf-8")
        ).hexdigest()
        existing_event = await self._event_by_idempotency_key(
            run_id, "replanned", operation_key
        )
        if existing_event is not None:
            return existing_event
        run.state_version += 1
        run.plan_json = [*(run.plan_json or []), *[item.model_dump(mode="json") for item in added_steps]]
        run.state_json = {**(run.state_json or {}), "replan_count": replan_count}
        envelope, outbox = self._new_event(
            run,
            "replanned",
            {
                "idempotency_key": operation_key,
                "replan_count": replan_count,
                "added_steps": [item.model_dump(mode="json") for item in added_steps],
            },
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def record_approval_resolution(
        self,
        run_id: UUID,
        *,
        approval_id: UUID,
        decision_id: UUID,
        status: str,
        resolved_by: UUID,
        execution_job_id: UUID | None = None,
    ) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        run.state_version += 1
        envelope, outbox = self._new_event(
            run,
            "approval_resolved",
            {
                "approval_id": str(approval_id),
                "decision_id": str(decision_id),
                "status": status,
                "resolved_by": str(resolved_by),
                "execution_job_id": (
                    str(execution_job_id) if execution_job_id else None
                ),
            },
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def complete_run(
        self,
        run_id: UUID,
        *,
        status: str,
        answer_summary: str,
        evidence_count: int,
        usage: dict[str, Any],
        models_used: dict[str, str] | None = None,
        response_message_id: UUID | None = None,
        error_code: str | None = None,
        commit: bool = True,
    ) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        terminal_event_type = "failed" if status in {"failed", "cancelled"} else "completed"
        if run.status in {"completed", "refused", "failed", "cancelled"}:
            if response_message_id is not None and run.response_message_id == response_message_id:
                existing = (
                    await self.session.execute(
                        select(WorkflowOutbox).where(
                            WorkflowOutbox.run_id == run_id,
                            WorkflowOutbox.event_type == terminal_event_type,
                        )
                    )
                ).scalar_one_or_none()
                if existing is not None:
                    return AgentEventEnvelope(
                        event_id=existing.event_id,
                        run_id=run_id,
                        sequence=existing.sequence,
                        event_type=terminal_event_type,
                        occurred_at=existing.created_at,
                        payload=existing.payload_json,
                    )
            raise StateConflict(f"Agent run {run_id} is already terminal")
        run.status = status
        run.error_code = error_code if terminal_event_type == "failed" else None
        run.response_message_id = response_message_id
        run.completed_at = _now()
        run.recovery_lease_owner = None
        run.recovery_lease_token = None
        run.recovery_lease_expires_at = None
        run.recovery_heartbeat_at = None
        run.state_version += 1
        run.state_json = {
            **(run.state_json or {}),
            "status": status,
            "evidence_count": evidence_count,
            "actor_recovery_checkpoint": None,
            "usage": jsonable_encoder(usage),
            "error_code": run.error_code,
        }
        if models_used:
            run.provenance_json = {
                **(run.provenance_json or {}),
                "model_used": dict(models_used),
            }
        await self._close_team_execution(run,
            status="cancelled" if status == "cancelled" else "failed" if status == "failed" else "deferred",
            reason="CLIENT_CANCELLED" if status == "cancelled" else "execution_failed" if status == "failed" else "turn_ended")
        if terminal_event_type == "failed":
            await self._close_running_steps(
                run_id,
                status="cancelled" if status == "cancelled" else "failed",
                error_code=error_code or "AGENT_RUN_FAILED",
            )
        envelope, outbox = self._new_event(
            run,
            terminal_event_type,
            {
                "status": status,
                "answer_summary": answer_summary[:500],
                "evidence_count": evidence_count,
                "usage": jsonable_encoder(usage),
                "error_code": run.error_code,
            },
        )
        self.session.add(outbox)
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        return envelope

    async def _close_team_execution(self, run, *, status, reason):
        from app.services.agentic.team_task_store import TeamTaskRepository, enabled
        if not enabled(run) and not (run.state_json or {}).get("actor_wait"):
            return
        children = list(await self.session.scalars(select(AgentRun).where(
            AgentRun.user_id == run.user_id, AgentRun.workspace_id == run.workspace_id,
            AgentRun.conversation_id == run.conversation_id,
            AgentRun.workflow_version == "agent-actor:v1",
            AgentRun.state_json["parent_run_id"].astext == str(run.id),
            AgentRun.status.in_(["running", "resume_queued", "waiting_human"])).order_by(AgentRun.id)
            .with_for_update().execution_options(populate_existing=True)))
        for child in children:
            await self._close_running_steps(child.id,
                status="cancelled" if status == "cancelled" else "failed",
                error_code="CLIENT_CANCELLED" if status == "cancelled" else "AGENT_PROCESS_INTERRUPTED")
            child.status = "cancelled" if status == "cancelled" else "failed"
            child.error_code = "CLIENT_CANCELLED" if status == "cancelled" else "AGENT_PROCESS_INTERRUPTED"
            child.completed_at = _now()
            child.recovery_lease_owner = child.recovery_lease_token = None
            child.recovery_lease_expires_at = child.recovery_heartbeat_at = None
            child.state_version += 1
            child.state_json = {**(child.state_json or {}), "status": child.status}
            _, outbox = self._new_event(child, "failed",
                {"status": child.status, "error_code": child.error_code, "retryable": False})
            self.session.add(outbox)
        await TeamTaskRepository(self.session).close_root(run, status, reason)

    async def _close_running_steps(self, run_id: UUID, *, status: str, error_code: str) -> None:
        await self.session.execute(
            update(AgentStep)
            .where(AgentStep.run_id == run_id, AgentStep.status == "running")
            .values(
                status=status,
                error_code=error_code,
                completed_at=_now(),
                lease_owner=None,
                lease_token=None,
                lease_expires_at=None,
            )
        )

    async def fail_run(self, run_id: UUID, error_code: str) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        if run.status in {"completed", "refused", "failed", "cancelled"}:
            return await self.terminal_event(run_id)
        await self._close_running_steps(run_id, status="failed", error_code=error_code)
        run.status = "failed"
        run.error_code = error_code
        run.completed_at = _now()
        run.recovery_lease_owner = None
        run.recovery_lease_token = None
        run.recovery_lease_expires_at = None
        run.recovery_heartbeat_at = None
        run.state_version += 1
        run.state_json = {**_terminal_team_tasks(run.state_json or {}, "failed"), "status": "failed", "actor_recovery_checkpoint": None}
        await self._close_team_execution(run,
            status="interrupted" if error_code in {"AGENT_PROCESS_INTERRUPTED", "AGENT_TEAM_LEASE_EXPIRED"} else "failed",
            reason="lease_expired" if error_code == "AGENT_TEAM_LEASE_EXPIRED" else "AGENT_PROCESS_INTERRUPTED" if error_code == "AGENT_PROCESS_INTERRUPTED" else "execution_failed")
        if (run.state_json or {}).get("actor_wait"):
            from app.services.agentic.actor_wait import close_wait
            await close_wait(self.session, run)
        envelope, outbox = self._new_event(
            run,
            "failed",
            {"error_code": error_code, "retryable": error_code not in {"POLICY_BLOCKED"}},
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def reconcile_stale_runs(
        self,
        *,
        cutoff: datetime,
        limit: int = 100,
    ) -> int:
        """Terminalize process-interrupted runs without racing active replicas."""
        from sqlalchemy import String, and_, exists
        from sqlalchemy.orm import aliased
        from app.db.models import AgentTeamTask, AgentTeamTaskAttempt
        managed_parent = aliased(AgentRun)
        managed_child = and_(AgentRun.workflow_version == "agent-actor:v1", exists(
            select(managed_parent.id).where(
                managed_parent.id.cast(String) == AgentRun.state_json["parent_run_id"].astext,
                or_(managed_parent.state_json["team_task_store"].astext == "team-task-store:v1",
                    managed_parent.state_json["actor_wait"]["version"].astext == "actor-wait:v1",
                    managed_parent.state_json["actor_recovery_checkpoint"]["version"].astext == "actor-recovery:v1"))))
        expired = exists(select(AgentTeamTaskAttempt.id).join(AgentTeamTask,
            AgentTeamTask.id == AgentTeamTaskAttempt.task_id).where(
            AgentTeamTask.root_run_id == AgentRun.id, AgentTeamTaskAttempt.status == "active",
            AgentTeamTaskAttempt.lease_expires_at <= _now()))
        result = await self.session.execute(
            select(AgentRun)
            .where(
                AgentRun.status.in_(["running", "resume_queued"]),
                ~managed_child,
                ~and_(AgentRun.status == "resume_queued",
                    (AgentRun.state_json["actor_wait"]["status"].astext == "queued").is_(True)),
                or_(AgentRun.updated_at < cutoff, expired,
                    and_(AgentRun.state_json["actor_wait"]["status"].astext == "running",
                        AgentRun.recovery_lease_expires_at <= _now())),
                or_(
                    AgentRun.recovery_lease_expires_at.is_(None),
                    AgentRun.recovery_lease_expires_at < _now(),
                ),
            )
            .order_by(AgentRun.updated_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        runs = list(result.scalars().all())
        resume_ids: list[UUID] = []
        for run in runs:
            if run.workflow_version in {"independent-agents:v2", "independent-agents:v3"}:
                from app.services.agentic.actor_recovery import suspend
                if await suspend(self.session, run):
                    continue
            resume_attempts = int((run.state_json or {}).get("resume_attempts", 0))
            execution_context = dict(
                (run.state_json or {}).get("execution_context") or {}
            )
            is_edit_reprocess = (
                execution_context.get("request_source") == "edit_reprocess"
            )
            if (
                run.variant == "p3"
                and not run.workflow_version.startswith(("independent-agents:", "agent-actor:"))
                and resume_attempts < settings.AGENTIC_MAX_RESUME_ATTEMPTS
                and not is_edit_reprocess
            ):
                await self._close_running_steps(
                    run.id,
                    status="failed",
                    error_code="AGENT_PROCESS_INTERRUPTED",
                )
                run.status = "resume_queued"
                run.error_code = None
                run.recovery_lease_owner = None
                run.recovery_lease_token = None
                run.recovery_lease_expires_at = None
                run.recovery_heartbeat_at = None
                run.state_version += 1
                run.state_json = {
                    **(run.state_json or {}),
                    "status": "resume_queued",
                    "resume_attempts": resume_attempts + 1,
                }
                _envelope, outbox = self._new_event(
                    run,
                    "resume_queued",
                    {
                        "checkpoint_phase": (run.state_json or {}).get(
                            "checkpoint_phase"
                        ),
                        "resume_attempt": resume_attempts + 1,
                    },
                )
                self.session.add(outbox)
                resume_ids.append(run.id)
                continue
            await self._close_running_steps(
                run.id,
                status="failed",
                error_code="AGENT_PROCESS_INTERRUPTED",
            )
            run.status = "failed"
            run.error_code = "AGENT_PROCESS_INTERRUPTED"
            run.completed_at = _now()
            run.recovery_lease_owner = None
            run.recovery_lease_token = None
            run.recovery_lease_expires_at = None
            run.recovery_heartbeat_at = None
            run.state_version += 1
            run.state_json = {**_terminal_team_tasks(run.state_json or {}, "failed"), "status": "failed", "actor_recovery_checkpoint": None}
            await self._close_team_execution(run, status="interrupted", reason="AGENT_PROCESS_INTERRUPTED")
            _envelope, outbox = self._new_event(
                run,
                "failed",
                {
                    "error_code": "AGENT_PROCESS_INTERRUPTED",
                    "retryable": True,
                },
            )
            self.session.add(outbox)
        if runs:
            await self.session.commit()
        if resume_ids:
            from app.queue.tasks.agentic import resume_agent_run

            for run_id in resume_ids:
                resume_agent_run.apply_async(args=[str(run_id)], queue="agentic")
        return len(runs)

    async def terminal_event(self, run_id: UUID) -> AgentEventEnvelope:
        row = await self.session.scalar(select(WorkflowOutbox).where(
            WorkflowOutbox.run_id == run_id, WorkflowOutbox.event_type.in_(["completed", "failed"])
        ).order_by(WorkflowOutbox.sequence.desc()).limit(1))
        if row is None:
            raise StateConflict("Terminal Agent run has no terminal event")
        return AgentEventEnvelope(event_id=row.event_id, run_id=run_id, sequence=row.sequence,
            event_type=row.event_type, occurred_at=row.created_at, payload=row.payload_json)

    async def cancel_run(self, run_id: UUID, error_code: str = "CLIENT_CANCELLED", *, commit: bool = True) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        if run.status in {"completed", "refused", "failed", "cancelled"}:
            return await self.terminal_event(run_id)
        await self._close_running_steps(run_id, status="cancelled", error_code=error_code)
        run.status = "cancelled"
        run.error_code = error_code
        run.completed_at = _now()
        run.recovery_lease_owner = None
        run.recovery_lease_token = None
        run.recovery_lease_expires_at = None
        run.recovery_heartbeat_at = None
        run.state_version += 1
        run.state_json = {**_terminal_team_tasks(run.state_json or {}, "cancelled"), "status": "cancelled", "actor_recovery_checkpoint": None}
        await self._close_team_execution(run, status="cancelled", reason="CLIENT_CANCELLED")
        if (run.state_json or {}).get("actor_wait"):
            from app.services.agentic.actor_wait import close_wait
            await close_wait(self.session, run)
        envelope, outbox = self._new_event(
            run,
            "failed",
            {"status": "cancelled", "error_code": error_code, "retryable": error_code != "AGENT_ACTOR_WAIT_SUPERSEDED"},
        )
        self.session.add(outbox)
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        return envelope

    async def checkpoint(self, run_id: UUID, expected_version: int, state_json: dict[str, Any]) -> int:
        result = await self.session.execute(
            update(AgentRun)
            .where(AgentRun.id == run_id, AgentRun.state_version == expected_version,
                   AgentRun.status == "running")
            .values(state_json=jsonable_encoder(state_json), state_version=expected_version + 1)
        )
        if result.rowcount != 1:
            await self.session.rollback()
            raise StateConflict(f"Stale state version for run {run_id}")
        await self.session.commit()
        return expected_version + 1

    async def acquire_step_lease(
        self,
        step_id: UUID,
        *,
        owner: str,
        lease_seconds: int = 60,
    ) -> UUID:
        token = uuid4()
        now = _now()
        result = await self.session.execute(
            update(AgentStep)
            .where(
                AgentStep.id == step_id,
                (AgentStep.lease_expires_at.is_(None) | (AgentStep.lease_expires_at < now)),
                AgentStep.status.in_(["pending", "running"]),
            )
            .values(
                lease_owner=owner,
                lease_token=token,
                lease_expires_at=now + timedelta(seconds=lease_seconds),
                heartbeat_at=now,
                status="running",
            )
        )
        if result.rowcount != 1:
            await self.session.rollback()
            raise LeaseConflict(f"Step {step_id} already has an active lease")
        await self.session.commit()
        return token

    async def heartbeat_step_lease(
        self,
        step_id: UUID,
        token: UUID,
        *,
        lease_seconds: int = 60,
    ) -> None:
        now = _now()
        result = await self.session.execute(
            update(AgentStep)
            .where(AgentStep.id == step_id, AgentStep.lease_token == token, AgentStep.lease_expires_at > now)
            .values(heartbeat_at=now, lease_expires_at=now + timedelta(seconds=lease_seconds))
        )
        if result.rowcount != 1:
            await self.session.rollback()
            raise LeaseConflict(f"Lease lost for step {step_id}")
        await self.session.commit()
