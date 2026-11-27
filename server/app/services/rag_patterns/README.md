# RAG Pattern Services

Document-processing and retrieval components used by the backend. This package
contains ingestion helpers, pattern implementations, and pattern orchestration;
it is not the independent Agent Team scheduler.

## Structure

```text
rag_patterns/
  pipeline/                  Parsing, multimodal processing, storage lifecycle
  orchestration/             Registry, query analysis, routing, planning, execution
  patterns/
    accuracy/                Corrective and self-refinement services
    optimization/            Adaptive, speculative, cost and context selection
    specialized/             Conversational, visual and code-oriented services
    hybrid.py                Hybrid pattern registration
  contracts.py               Shared pattern contracts
  monitoring.py              Pattern metrics
```

## Entry Points

| Component | Location | Responsibility |
| --- | --- | --- |
| `RAGConfig` | [pipeline/config.py](pipeline/config.py) | Resolve document-pipeline configuration |
| `RAGPipeline` | [pipeline/pipeline.py](pipeline/pipeline.py) | Process documents and manage multimodal retrieval storage |
| `PatternOrchestrator` | [orchestration/orchestrator.py](orchestration/orchestrator.py) | Execute registered services with an explicit strategy |
| Registry | [orchestration/registry.py](orchestration/registry.py) | Pattern identities, metadata and combination validation |
| Evidence-first orchestration | [orchestration/evidence_first.py](orchestration/evidence_first.py) | Evidence-oriented execution support |
| Pattern exports | [patterns/__init__.py](patterns/__init__.py) | Public service classes |

Configuration and imports:

```python
from app.services.rag_patterns import RAGConfig, RAGPipeline
from app.services.rag_patterns.orchestration import PatternOrchestrator

config = RAGConfig.from_server_settings()
```

Pipeline construction requires the configured storage and model callbacks used
by its caller. Run ingestion through the document services and queues rather
than creating an unscoped pipeline for a user request.

## Execution Boundaries

- The [Chat pipeline](../conversation/chat_pipeline.py) owns conversation
  behavior, source selection, streaming and publication.
- Pattern orchestration operates on supplied services and validated pattern
  keys; the presence of a class does not mean every request executes it.
- Independent agent loops and shared team tasks live in
  [agentic](../agentic/), not in the RAG pattern planner.
- Document and workspace authorization must be preserved before retrieval and
  publication; a pattern does not grant access to a source.
- Optional services or model failures must remain visible; do not treat a
  fallback result as proof of equivalent answer quality.

## Documentation

- [Retrieval flow](../../../../docs/uml/05_retrieval_rag_full_flow.puml)
- [Chat flow](../../../../docs/uml/06_chat_full_flow.puml)
- [AI interaction architecture](../../../../docs/uml/surfaces/README.md)
