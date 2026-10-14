"""Idempotent atomic publication of an Agent result into Chat."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    AgentRun,
    Chunk,
    Citation,
    Message,
    MessageRole,
    WorkflowOutbox,
)
from app.services.agentic.contracts import (
    AgentEventEnvelope,
    ExecutionContext,
    WorkflowResult,
)
from app.services.agentic.persistence import AgentRunRepository
from app.services.agentic.workflow_engine import select_cited_evidence
from app.services.agentic.citation_markers import remap_citation_markers
from app.services.notifications.notification_service import notify_pending_approvals


@dataclass(frozen=True)
class FinalizedAgentResponse:
    message: Message
    citations: list[dict[str, Any]]
    metadata: dict[str, Any]
    completion: AgentEventEnvelope
    already_finalized: bool = False


class AgenticResultFinalizer:
    """Publish once under the same transaction as the terminal run event."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _canonical_publication(
        result: WorkflowResult,
    ) -> tuple[str, list[dict[str, Any]]]:
        citations: list[dict[str, Any]] = []
        selected = select_cited_evidence(result.answer, result.evidence)
        index_mapping = {
            original_index: canonical_index
            for canonical_index, (original_index, _evidence) in enumerate(
                selected, start=1
            )
        }
        answer = remap_citation_markers(result.answer, index_mapping)
        for canonical_index, (_original_index, evidence) in enumerate(selected, start=1):
            citations.append({
                "chunk_id": str(evidence.chunk_id) if evidence.chunk_id else "",
                "document_id": (
                    str(evidence.document_id) if evidence.document_id else ""
                ),
                "document_title": evidence.title,
                "content": evidence.excerpt,
                "quote": evidence.excerpt[:500],
                "score": evidence.rerank_score or evidence.retrieval_score,
                "page": evidence.locator.page_start,
                "page_end": evidence.locator.page_end,
                "provenance": evidence.provenance,
                "display_index": canonical_index,
                "modality": evidence.modality,
                "locator": evidence.locator.model_dump(
                    mode="json", exclude_none=True
                ),
                "evidence_id": str(evidence.id),
            })
        return answer, citations

    async def _event_summaries(self, run_id: UUID) -> list[dict[str, Any]]:
        rows = list((await self.session.execute(
            select(WorkflowOutbox)
            .where(WorkflowOutbox.run_id == run_id)
            .order_by(WorkflowOutbox.sequence)
        )).scalars().all())
        return [
            {
                "event_id": str(row.event_id),
                "sequence": row.sequence,
                "event_type": row.event_type,
                "occurred_at": row.created_at.isoformat(),
                "payload": row.payload_json,
            }
            for row in rows
        ]

    async def finalize(
        self,
        *,
        result: WorkflowResult,
        context: ExecutionContext,
        conversation_id: UUID,
        requested_model: str | None,
        rag_only: bool,
        event_summaries: list[dict[str, Any]] | None = None,
        commit: bool = True,
    ) -> FinalizedAgentResponse:
        if result.status not in {"completed", "refused"}:
            raise ValueError(
                f"Cannot publish agent result with terminal status {result.status!r}"
            )
        run = (
            await self.session.execute(
                select(AgentRun)
                .where(AgentRun.id == result.run_id)
                .with_for_update()
            )
        ).scalar_one()
        if run.response_message_id is not None:
            message = await self.session.get(Message, run.response_message_id)
            if message is None:
                raise RuntimeError("AgentRun references a missing response message")
            rows = list((await self.session.execute(
                select(WorkflowOutbox).where(
                    WorkflowOutbox.run_id == run.id,
                    WorkflowOutbox.event_type.in_(["completed", "failed"]),
                ).order_by(WorkflowOutbox.sequence.desc()).limit(1)
            )).scalars().all())
            if not rows:
                raise RuntimeError("Finalized AgentRun is missing its terminal event")
            row = rows[0]
            completion = AgentEventEnvelope(
                event_id=row.event_id,
                run_id=run.id,
                sequence=row.sequence,
                event_type=row.event_type,
                occurred_at=row.created_at,
                payload=row.payload_json,
            )
            metadata = dict(message.message_metadata or {})
            return FinalizedAgentResponse(
                message=message,
                citations=list(metadata.get("agent_citations") or []),
                metadata=metadata,
                completion=completion,
                already_finalized=True,
            )

        canonical_answer, citations = self._canonical_publication(result)
        valid_chunk_ids = {
            UUID(item["chunk_id"])
            for item in citations
            if item.get("chunk_id")
        }
        if valid_chunk_ids:
            valid_chunk_ids = set((await self.session.execute(
                select(Chunk.id).where(Chunk.id.in_(valid_chunk_ids))
            )).scalars().all())

        verification = result.verification
        total_claims = len(verification.claims) if verification else 0
        supported_claims = sum(
            1
            for claim in (verification.claims if verification else [])
            if claim.status.value == "supported"
        )
        trace = event_summaries if event_summaries is not None else await self._event_summaries(result.run_id)
        metadata = {
            "model": result.model or requested_model or "auto",
            "provider": result.provider or "agentic",
            "citations": citations,
            "latency_ms": result.latency_ms,
            "prompt_tokens": result.prompt_tokens,
            "completion_tokens": result.completion_tokens,
            "execution_mode": "multi_agent",
            "agent_variant": result.variant.value,
            "agent_run_id": str(result.run_id),
            "agent_status": result.status,
            "agent_trace": trace,
            "learning_decision": (
                result.learning_decision.model_dump(mode="json")
                if result.learning_decision
                else None
            ),
            "agent_citations": citations,
            "quality": {
                "agentic": {
                    "verification_action": (
                        verification.action.value if verification else None
                    ),
                    "verification_confidence": (
                        verification.confidence if verification else None
                    ),
                    "supported_claims": supported_claims,
                    "total_claims": total_claims,
                    "bounded_replan": True,
                }
            },
        }
        message = Message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=canonical_answer,
            provider=result.provider or "agentic",
            model=result.model or requested_model or "auto",
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
            latency_ms=result.latency_ms,
            policy_mode="rag_only" if rag_only else "hybrid",
            best_retrieval_score=max(
                (float(item.get("score") or 0.0) for item in citations),
                default=0.0,
            ),
            message_metadata=metadata,
            created_by=context.user_id,
        )
        self.session.add(message)
        await self.session.flush()
        for citation in citations:
            chunk_id = UUID(citation["chunk_id"]) if citation.get("chunk_id") else None
            if chunk_id not in valid_chunk_ids:
                continue
            self.session.add(Citation(
                message_id=message.id,
                chunk_id=chunk_id,
                position=int(citation["display_index"]),
                score=float(citation.get("score") or 0.0),
                quote=(citation.get("quote") or citation.get("content") or "")[:500],
                page=citation.get("page"),
            ))

        completion = await AgentRunRepository(self.session).complete_run(
            result.run_id,
            status=result.status,
            answer_summary=canonical_answer,
            evidence_count=len(result.evidence),
            usage=result.usage or {
                "input_tokens": result.prompt_tokens,
                "output_tokens": result.completion_tokens,
            },
            models_used=result.models_used or {
                key: value
                for key, value in {
                    "response_provider": result.provider,
                    "response_model": result.model,
                }.items()
                if value
            },
            response_message_id=message.id,
            error_code=result.error_code,
            commit=False,
        )
        completion_summary = {
            "event_id": str(completion.event_id),
            "sequence": completion.sequence,
            "event_type": completion.event_type,
            "occurred_at": completion.occurred_at.isoformat(),
            "payload": completion.payload,
        }
        metadata["agent_trace"] = [*trace, completion_summary]
        message.message_metadata = metadata
        if result.status == "completed":
            await notify_pending_approvals(
                self.session, run_id=result.run_id, user_id=context.user_id,
                conversation_id=conversation_id, workspace_id=context.workspace_id,
            )
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        return FinalizedAgentResponse(
            message=message,
            citations=citations,
            metadata=metadata,
            completion=completion,
        )
