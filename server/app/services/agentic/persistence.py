"""Transactional persistence, optimistic checkpoints, leases and outbox events."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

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


class AgentRunRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def _locked_run(self, run_id: UUID) -> AgentRun:
        result = await self.session.execute(
            select(AgentRun).where(AgentRun.id == run_id).with_for_update()
        )
        run = result.scalar_one_or_none()
        if run is None:
            raise LookupError(f"Agent run not found: {run_id}")
        return run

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
            state_json={"current_step": 0, "replan_count": 0, "status": "running"},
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
                "plan": run.plan_json,
                "budget": run.budget_json,
            },
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def start_step(self, run_id: UUID, plan: AgentStepPlan) -> tuple[AgentStep, AgentEventEnvelope]:
        run = await self._locked_run(run_id)
        step = AgentStep(
            run_id=run_id,
            step_key=plan.step_key,
            sequence=plan.sequence,
            agent=plan.agent,
            objective=plan.objective,
            status="running",
            attempt=1,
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
        step = await self.session.get(AgentStep, step_id)
        if step is None:
            raise LookupError(f"Agent step not found: {step_id}")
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
        run = await self._locked_run(run_id)
        run.state_version += 1
        envelope, outbox = self._new_event(
            run,
            "evidence_found",
            {
                "step_id": str(step_id),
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
            )
        )
        run = await self._locked_run(run_id)
        run.state_version += 1
        envelope, outbox = self._new_event(
            run,
            "verification",
            {
                "step_id": str(step_id),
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
    ) -> list[AgentEventEnvelope]:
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

        run = await self._locked_run(run_id)
        run.state_version += 1
        run.state_json = {
            **(run.state_json or {}),
            "learning_decision": {
                "recommendation_id": str(recommendation.id),
                "action_type": primary.action_type.value,
                "approval_required": decision.approval_required,
            },
        }
        event, outbox = self._new_event(
            run,
            "learning_decision",
            {
                "step_id": str(step_id),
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
                    "approval_id": str(approval.id),
                    "decision_id": str(decision_row.id),
                    "recommendation_id": str(recommendation.id),
                    "requested_action": approval.requested_action,
                },
                step_id,
            )
            self.session.add(approval_outbox)
            events.append(approval_event)
        await self.session.commit()
        return events

    async def record_replan(
        self,
        run_id: UUID,
        *,
        replan_count: int,
        added_steps: list[AgentStepPlan],
    ) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        run.state_version += 1
        run.plan_json = [*(run.plan_json or []), *[item.model_dump(mode="json") for item in added_steps]]
        run.state_json = {**(run.state_json or {}), "replan_count": replan_count}
        envelope, outbox = self._new_event(
            run,
            "replanned",
            {
                "replan_count": replan_count,
                "added_steps": [item.model_dump(mode="json") for item in added_steps],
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
    ) -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        run.status = status
        run.completed_at = _now()
        run.state_version += 1
        run.state_json = {
            **(run.state_json or {}),
            "status": status,
            "evidence_count": evidence_count,
            "usage": jsonable_encoder(usage),
        }
        if models_used:
            run.provenance_json = {
                **(run.provenance_json or {}),
                "model_used": dict(models_used),
            }
        envelope, outbox = self._new_event(
            run,
            "completed",
            {
                "status": status,
                "answer_summary": answer_summary[:500],
                "evidence_count": evidence_count,
                "usage": jsonable_encoder(usage),
            },
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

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
        await self._close_running_steps(run_id, status="failed", error_code=error_code)
        run.status = "failed"
        run.error_code = error_code
        run.completed_at = _now()
        run.state_version += 1
        run.state_json = {**(run.state_json or {}), "status": "failed"}
        envelope, outbox = self._new_event(
            run,
            "failed",
            {"error_code": error_code, "retryable": error_code not in {"POLICY_BLOCKED"}},
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def cancel_run(self, run_id: UUID, error_code: str = "CLIENT_CANCELLED") -> AgentEventEnvelope:
        run = await self._locked_run(run_id)
        await self._close_running_steps(run_id, status="cancelled", error_code=error_code)
        run.status = "cancelled"
        run.error_code = error_code
        run.completed_at = _now()
        run.state_version += 1
        run.state_json = {**(run.state_json or {}), "status": "cancelled"}
        envelope, outbox = self._new_event(
            run,
            "failed",
            {"status": "cancelled", "error_code": error_code, "retryable": True},
        )
        self.session.add(outbox)
        await self.session.commit()
        return envelope

    async def checkpoint(self, run_id: UUID, expected_version: int, state_json: dict[str, Any]) -> int:
        result = await self.session.execute(
            update(AgentRun)
            .where(AgentRun.id == run_id, AgentRun.state_version == expected_version)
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
