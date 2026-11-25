"""Approved Agent capabilities for bounded dynamic instantiation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


AgentRisk = Literal["read_only", "write", "destructive", "expensive", "external"]


@dataclass(frozen=True)
class AgentCapability:
    name: str
    version: str
    supported_tasks: frozenset[str]
    allowed_tools: frozenset[str]
    input_schema: str
    output_schema: str
    max_steps: int
    timeout_seconds: float
    risk: AgentRisk = "read_only"
    parallel_safe: bool = False


class AgentCapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[str, AgentCapability] = {}

    def register(self, capability: AgentCapability) -> None:
        if capability.name in self._capabilities:
            raise ValueError(f"Agent already registered: {capability.name}")
        self._capabilities[capability.name] = capability

    def get(self, name: str) -> AgentCapability:
        try:
            return self._capabilities[name]
        except KeyError as exc:
            raise KeyError(f"Unknown Agent: {name}") from exc

    def list(self) -> tuple[AgentCapability, ...]:
        return tuple(self._capabilities.values())


def build_product_agent_registry() -> AgentCapabilityRegistry:
    registry = AgentCapabilityRegistry()
    registry.register(AgentCapability(
        name="AssistantAgent", version="independent-assistant:v1",
        supported_tasks=frozenset({"chat", "use_tools", "collaborate", "author"}),
        allowed_tools=frozenset({"search_semantic_evidence:v2", "search_lexical_evidence:v2",
            "search_relational_evidence:v2", "search_multimodal_evidence:v2",
            "search_visual_evidence:v2", "search_table_evidence:v2", "search_temporal_evidence:v2",
            "get_learner_profile:v1", "create_text_file:v1", "create_document_file:v1", "memory_read:v1", "memory_search:v1", "memory_propose:v1",
            "personal_memori_search:v1", "web_research:v1", "list_source_documents:v1", "read_source_chunks:v1",
            "list_agent_files:v1", "read_agent_file:v1", "search_agent_files:v1", "analyze_attached_image:v1",
            "create_study_artifact:v1", "generate_image:v1"}),
        input_schema="AgentInbox", output_schema="AgentAction", max_steps=8, timeout_seconds=180,
        risk="write",
    ))
    registry.register(AgentCapability(
        name="CoordinatorAgent",
        version="coordinator:v4",
        supported_tasks=frozenset({"supervise", "synthesize", "revise"}),
        allowed_tools=frozenset(),
        input_schema="SupervisorTask",
        output_schema="TypedExecutionPlan|DraftAnswer",
        max_steps=8,
        timeout_seconds=90.0,
    ))
    registry.register(AgentCapability(
        name="MultimodalEvidenceAgent",
        version="multimodal-evidence:v3",
        supported_tasks=frozenset({"retrieve", "retrieve_visual", "retrieve_more"}),
        allowed_tools=frozenset({
            "search_semantic_evidence:v2",
            "search_lexical_evidence:v2",
            "search_relational_evidence:v2",
            "search_multimodal_evidence:v2",
            "search_visual_evidence:v2",
            "search_table_evidence:v2",
            "search_temporal_evidence:v2",
            "analyze_attached_image:v1",
        }),
        input_schema="EvidenceTask",
        output_schema="EvidenceBundle",
        max_steps=4,
        timeout_seconds=75.0,
        parallel_safe=True,
    ))
    registry.register(AgentCapability(
        name="LearningDecisionAgent",
        version="learning-decision-agent:v7",
        supported_tasks=frozenset({"assess_learner", "rank_learning_action"}),
        allowed_tools=frozenset({
            "get_learner_profile:v1",
            "rank_learning_actions:v1",
            "diagnose_learning_gaps:v1",
        }),
        input_schema="LearningTask",
        output_schema="LearningDecision",
        max_steps=2,
        timeout_seconds=45.0,
        parallel_safe=True,
    ))
    registry.register(AgentCapability(
        name="CriticVerificationAgent",
        version="critic-verification:v12",
        supported_tasks=frozenset({"verify"}),
        allowed_tools=frozenset(),
        input_schema="VerificationTask",
        output_schema="VerificationResult",
        max_steps=4,
        timeout_seconds=60.0,
    ))
    return registry
