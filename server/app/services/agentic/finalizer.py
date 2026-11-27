"""Idempotent atomic publication of an Agent result into Chat."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any
import unicodedata
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    AgentRun,
    AgentEvidence,
    Chunk,
    Citation,
    Document,
    DocumentVersion,
    Message,
    MessageRole,
    WorkflowOutbox,
    WorkspaceUser,
)
from app.services.agentic.contracts import (
    AgentEventEnvelope,
    BUDGET_HANDOFF_NOTICE,
    ExecutionContext,
    WorkflowResult,
)
from app.services.agentic.persistence import AgentRunRepository
from app.services.agentic.workflow_engine import select_cited_evidence
from app.services.agentic.citation_markers import remap_citation_markers
from app.services.agentic.citation_markers import strip_citation_markers
from app.services.agents.critic_agent import CriticVerificationAgent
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
    def _source_only_claim_contract_ok(result: WorkflowResult) -> bool:
        """Every retained fact must match a supported, document-backed claim.

        Partial builders may change claim ordinals, citation placement and table
        separators. Compare the retained text after those presentation changes,
        preserving case, numbers, negation and mathematical punctuation. A
        supported claim elsewhere in the answer cannot authorize another fact.
        """
        if result.verification is None or result.verification.decision_issues:
            return False

        def normalized(value: str) -> str:
            value = unicodedata.normalize("NFC", strip_citation_markers(value)).strip()
            value = re.sub(r"^(?:[-*+]\s+|\d+[.)]\s+)", "", value)
            value = value.strip("|").replace("|", " — ")
            value = re.sub(r"\s*—\s*", " ", value)
            value = re.sub(r"\s+([.,!?;:])", r"\1", value)
            return re.sub(r"\s+", " ", value).strip()

        document_evidence = {item.id for item in result.evidence if item.document_id is not None}
        supported_by_text: dict[str, set[UUID]] = {}
        contradicted_text: set[str] = set()
        for verified in result.verification.claims:
            if verified.claim_type.value != "factual":
                continue
            text = normalized(verified.claim_text)
            if verified.status.value == "contradicted":
                contradicted_text.add(text)
            if verified.status.value == "supported" and document_evidence.intersection(verified.evidence_ids):
                supported_by_text.setdefault(text, set()).update(document_evidence.intersection(verified.evidence_ids))

        facts = [claim for claim in CriticVerificationAgent.draft_claims(result.answer, result.evidence)
                 if claim.claim_type.value == "factual"]
        if not facts:
            return False
        for fact in facts:
            text = normalized(fact.text)
            support = supported_by_text.get(text, set())
            if text in contradicted_text or not fact.evidence_ids or not set(fact.evidence_ids).issubset(support):
                return False
        return True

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
                .with_for_update().execution_options(populate_existing=True)
            )
        ).scalar_one()
        persisted_context = (run.state_json or {}).get("execution_context") or {}
        if context.actor_generation != (run.state_json or {}).get("actor_generation", 0):
            raise ValueError("AGENT_ACTOR_GENERATION_CHANGED")
        snapshot = context.agent_snapshot.model_dump(mode="json") if context.agent_snapshot else None
        if persisted_context.get("agent_snapshot") != snapshot:
            raise ValueError("Publication Agent does not match its persisted run snapshot")
        if (snapshot or context.group_snapshot) and (
                persisted_context.get("attachment_hash") != context.attachment_hash
                or bool(persisted_context.get("has_image")) != context.has_image
                or persisted_context.get("image_model_requested") != context.image_model_requested
                or bool(persisted_context.get("image_generation_mode")) != context.image_generation_mode):
            raise ValueError("Publication attachment does not match its persisted run")
        group = context.group_snapshot.model_dump(mode="json") if context.group_snapshot else None
        if persisted_context.get("group_snapshot") != group:
            raise ValueError("Publication group does not match its persisted run snapshot")
        if (persisted_context.get("web_research_id") != (str(context.web_research_id) if context.web_research_id else None)
                or persisted_context.get("web_research_claim") != context.web_research_claim):
            raise ValueError("Publication web consent does not match its persisted run")
        if (snapshot or group) and (run.user_id != context.user_id or run.workspace_id != context.workspace_id
                         or run.conversation_id != conversation_id):
            raise ValueError("Publication Agent scope does not match its run")
        persisted_constraint = persisted_context.get("source_constraint")
        if persisted_constraint != context.source_constraint:
            raise ValueError("Publication source constraint does not match the persisted run")
        if context.source_constraint and (
            sorted(persisted_context.get("document_ids") or []) != sorted(str(item) for item in context.document_ids or [])
            or persisted_context.get("policy_version") != context.policy_version
            or run.workspace_id != context.workspace_id
            or run.user_id != context.user_id
            or run.conversation_id != conversation_id
        ):
            raise ValueError("Publication document scope does not match the persisted run")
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

        if run.status != "running":
            raise ValueError("Agent run is no longer active")
        canonical_answer, citations = self._canonical_publication(result)
        from app.services.agentic.dispatch import ensure_dispatch_valid
        await ensure_dispatch_valid(context, self.session, lock=True)
        from app.services.agentic.chat_context import history_anchor
        from app.services.agentic.team_reuse import validate_reused_evidence
        await validate_reused_evidence(self.session, context, result.evidence,
            anchor=await history_anchor(self.session, context), lock=True)
        if context.image_generation_mode != bool(result.generated_images):
            raise ValueError("AGENT_IMAGE_PUBLICATION_MODE_INVALID")
        if result.generated_images:
            from app.services.agentic.adapters.actor_image_generation import image_query
            from app.db.models import StudyArtifact
            artifact_id = UUID(result.image_generation["artifact_id"])
            image = await self.session.scalar(image_query(context).where(StudyArtifact.id == artifact_id).with_for_update())
            if (image is None or result.generated_images != image.meta_json.get("images")
                    or result.image_generation.get("model") != image.meta_json.get("model")
                    or not any(row.kind == "image" and row.id == artifact_id for row in context.workspace_reads)):
                raise ValueError("AGENT_IMAGE_PUBLICATION_RECEIPT_INVALID")
        from app.services.agentic.adapters.actor_study import stage_study_jobs
        study_calls = await stage_study_jobs(self.session, context, result, run)
        from app.services.agentic.memory_proposals import stage_memory_proposal
        memory_proposals = await stage_memory_proposal(self.session, context, result)
        if result.continuation is not None:
            if (not group or context.source_constraint or context.web_research_id or citations
                    or result.answer != BUDGET_HANDOFF_NOTICE or result.provider != "runtime" or result.model != "runtime"
                    or result.continuation.source_user_message_id != (context.edit_target_message_id
                        if context.request_source == "edit_reprocess" else context.request_message_id)):
                raise ValueError("Budget handoff is only a group operational notice")
            goal_id = result.continuation.goal_message_id
            if goal_id and goal_id != result.continuation.source_user_message_id and not any(
                    row.get("kind") == "goal" and row.get("source_id") == str(goal_id) for row in context.context_reads):
                raise ValueError("Budget handoff goal has no current branch receipt")
            completed = [row for row in result.collaboration if row.get("kind") in {"response", "question"}]
            known = [row.payload_json for row in (await self.session.scalars(select(WorkflowOutbox).where(
                WorkflowOutbox.run_id == run.id, WorkflowOutbox.event_type == "agent_message")
                .order_by(WorkflowOutbox.sequence))).all()
                if row.payload_json.get("kind") in {"response", "question"}]
            if (completed != known or {str(item) for item in result.continuation.completed_exchange_ids}
                    != {row["id"] for row in known}):
                raise ValueError("Budget handoff does not match the public outbox")
            from app.services.conversation.evidence_access import validate_document_evidence
            from app.services.agentic.citation_markers import citation_indices
            indices = set().union(*(citation_indices(row.get("cited_content", "")) for row in completed))
            if any(index < 1 or index > len(result.evidence) for index in indices):
                raise ValueError("Budget handoff evidence is invalid")
            await validate_document_evidence(self.session, context,
                [item for index, item in enumerate(result.evidence, 1) if index in indices], lock=True)
        if context.source_constraint == "source_only" and result.status == "completed":
            if result.variant.value != "p3" or not citations or result.verification is None:
                raise ValueError("source_only publication requires verified P3 document citations")
            if not self._source_only_claim_contract_ok(result):
                raise ValueError("source_only publication contains an unverified factual claim")
        if citations and (context.source_constraint or snapshot or group):
            selected_evidence = [item for _, item in select_cited_evidence(result.answer, result.evidence)]
            from app.services.agentic.adapters.actor_vision import is_attachment_evidence, validate_attachment_evidence
            images = [item for item in selected_evidence if is_attachment_evidence(item)]
            validate_attachment_evidence(context, images)
            if images:
                stored = {row.id: row for row in await self.session.scalars(select(AgentEvidence).where(
                    AgentEvidence.run_id == context.run_id, AgentEvidence.id.in_([item.id for item in images]))
                    .with_for_update())}
                if any(item.id not in stored or stored[item.id].content_hash != item.content_hash
                        or stored[item.id].excerpt != item.excerpt or stored[item.id].provenance_json != item.provenance
                        for item in images):
                    raise ValueError("Image observations do not match the recorded tool output")
            external = [item for item in selected_evidence if item.document_id is None and not is_attachment_evidence(item)]
            if external:
                if context.source_constraint or context.web_research_id is None:
                    raise ValueError("External evidence has no current research consent")
                from app.services.conversation.web_research import load_pack
                current_sources = await load_pack(self.session, pack_id=context.web_research_id,
                    owner=context.user_id, workspace=context.workspace_id, conversation=conversation_id,
                    agent=context.agent_snapshot, group=context.group_snapshot, claim=context.web_research_claim, lock=True)
                known = {(e.content_hash, e.locator.source_url) for e in current_sources}
                if any(e.source_type != "web" or (e.content_hash, e.locator.source_url) not in known
                       or hashlib.sha256(e.excerpt.encode()).hexdigest() != e.content_hash for e in external):
                    raise ValueError("External evidence does not match its fetched snapshot")
            document_ids = {item.document_id for item in selected_evidence if item.document_id is not None}
            if None in document_ids or (context.document_ids and not document_ids.issubset(context.document_ids)):
                raise ValueError("source_only citations exceed the requested document scope")
            readable_documents = set((await self.session.execute(
                select(Document.id)
                .join(WorkspaceUser, WorkspaceUser.workspace_id == Document.workspace_id)
                .where(
                    Document.id.in_(document_ids),
                    Document.workspace_id == context.workspace_id,
                    WorkspaceUser.user_id == context.user_id,
                    Document.status.not_in(["DELETED", "ARCHIVED"]),
                )
                .order_by(Document.id)
                .with_for_update(of=[Document, WorkspaceUser])
            )).scalars().all())
            if readable_documents != document_ids:
                raise ValueError("source_only document access changed before publication")
            # A real Chunk ID must still belong to the same document; native
            # image/table evidence may legitimately have no Chunk row.
            chunk_document_pairs = set((await self.session.execute(
                select(Chunk.id, DocumentVersion.document_id)
                .join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id)
                .where(Chunk.id.in_([UUID(item["chunk_id"]) for item in citations if item.get("chunk_id")]))
                .order_by(Chunk.id)
                .with_for_update(of=[Chunk, DocumentVersion])
            )).all())
            if any(
                item.get("chunk_id") and (UUID(item["chunk_id"]), UUID(item["document_id"])) not in chunk_document_pairs
                for item in citations
            ):
                raise ValueError("source_only citation no longer resolves to its document")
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
            "responding_agent": (context.agent_snapshot.public_identity() if context.agent_snapshot else
                                 next(item for item in context.group_snapshot.members
                                      if item.agent_id == context.group_snapshot.config.coordinator_id).public_identity()
                                 if context.group_snapshot else None),
            "collaboration": result.collaboration,
            "responding_agent_metrics": result.responding_agent_metrics,
            "source_policy": result.source_policy,
            "context_usage": result.context_usage,
            "tool_calls": study_calls,
            "memory_proposals": memory_proposals,
            "images": result.generated_images,
            "is_image_response": bool(result.generated_images),
            "image_generation": result.image_generation,
            "continuation": result.continuation.model_dump(mode="json") if result.continuation else None,
            "edit_staged": context.request_source == "edit_reprocess",
            "edit_target_message_id": str(context.edit_target_message_id) if context.edit_target_message_id else None,
            "group_revision": context.group_snapshot.revision if context.group_snapshot else None,
            "group_coordinator": next((item.public_identity() for item in context.group_snapshot.members
                if item.agent_id == context.group_snapshot.config.coordinator_id), None) if context.group_snapshot else None,
            "source_constraint": context.source_constraint,
            "source_constraint_route": "verified_p3" if context.source_constraint else None,
            "agent_run_id": str(result.run_id),
            "agent_status": result.status,
            "waiting_for_input": result.waiting_for_input,
            "agent_trace": trace,
            "learning_decision": (
                result.learning_decision.model_dump(mode="json")
                if result.learning_decision
                else None
            ),
            "agent_citations": citations,
            "quality": {
                **({"source_policy": {
                    "constraint": context.source_constraint,
                    "allow_general_knowledge": False,
                    "external_search_allowed": False,
                    "evidence_unavailable": result.status == "refused" and not result.evidence,
                }} if context.source_constraint else {}),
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
            policy_mode="hybrid",
            best_retrieval_score=max(
                (float(item.get("score") or 0.0) for item in citations),
                default=0.0,
            ),
            message_metadata=metadata,
            attached_image=json.dumps(result.generated_images) if result.generated_images else None,
            created_by=context.user_id,
        )
        self.session.add(message)
        await self.session.flush()
        from app.schemas.run_contract import message_run_contract
        metadata["run_contract"] = message_run_contract(message.id, metadata,
            publication="committed" if commit else "staged").model_dump(mode="json")
        message.message_metadata = dict(metadata)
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

        if result.status == 'completed' and not result.waiting_for_input:
            from app.services.study.document_file_repository import stage_answer_document
            request_message = await self.session.get(Message, context.request_message_id) if context.request_message_id else None
            may_create = (context.agent_snapshot is None and context.group_snapshot is None) or (
                context.agent_snapshot is not None and 'create_document_file:v1' in context.agent_snapshot.config.tool_ids)
            already_created = any(item.get('kind') == 'file' for item in metadata.get('collaboration', []))
            from app.services.agentic.actor_approval import FILE_TOOLS
            declined_file = any(tool in FILE_TOOLS and decision.get('decision') != 'approve'
                for tool, decision in ((run.state_json or {}).get('action_decisions') or {}).items())
            declined_file = declined_file or any(row.get('tool') in FILE_TOOLS
                and row.get('status') in {'started', 'uncertain'} for row in
                ((run.state_json or {}).get('action_journal') or {}).values())
            if declined_file:
                metadata = {**metadata, 'file_action_declined': True}
                message.message_metadata = metadata
            if request_message is not None and may_create and not already_created and not declined_file:
                metadata = {**metadata, **await stage_answer_document(self.session, owner=context.user_id, workspace=context.workspace_id,
                    question=request_message.content, answer=canonical_answer, citations=citations,
                    binding={'source_kind': 'chat', 'source_id': str(message.id), 'conversation_id': str(conversation_id)})}
                message.message_metadata = metadata

        checkpoint = (run.state_json or {}).get("actor_wait_candidate") if result.waiting_for_input else None
        if checkpoint is not None and commit and result.status == "completed":
            from app.services.agentic.actor_wait import arm, public_wait
            completion = await arm(self.session, run, message, checkpoint)
            metadata["actor_wait"] = public_wait(run)
            metadata["run_contract"] = message_run_contract(message.id, metadata).model_dump(mode="json")
        else:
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
            from app.services.agentic.actor_wait import mark_answered
            await mark_answered(self.session, run, message.id)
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
