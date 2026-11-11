"""Regression contracts for the product audit completed on 2026-09-14."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def _read(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


def test_model_catalog_excludes_retired_models_and_checks_provider_catalog() -> None:
    source = _read("server/app/api/v1/models.py")

    catalog_section = source[source.index("OTHER_MODELS"):source.index("IMAGE_GEN_MODELS")]
    assert "gemini-1.5-pro" not in catalog_section
    assert "gemini-1.5-flash" not in catalog_section
    assert "llama-3.3-70b-versatile" not in catalog_section
    assert "_provider_model_ids" in source
    assert 'model_def["id"] in listed_ids' in source


def test_chat_and_study_recall_use_separate_memory_types() -> None:
    chat_source = _read("server/app/services/conversation/parallel_executor.py")
    study_source = _read("server/app/services/study/study_practice_service.py")

    assert 'memory_type="memory"' in chat_source
    assert 'memory_type="study"' in study_source


def test_graph_search_uses_real_models_and_scoped_fields() -> None:
    source = _read("server/app/services/memori/graph_search_service.py")

    assert "MemoriKnowledgeGraph" in source
    assert "MemoriEntityFact.importance_score" in source
    assert "MemoriEntityFact.importance," not in source
    assert "memory_type=memory_type" in source


def test_empty_category_filter_is_rejected_before_chat_is_created() -> None:
    source = _read("fe/src/routes/Chat.tsx")

    guard_position = source.index("if (selectedDocumentIds?.length === 0)")
    create_position = source.index("// Auto-create conversation if none selected")
    assert guard_position < create_position
    assert "sourceIds(workspace.selection)" in source
    assert "messageCount: (c.messageCount || 0) + 2" not in source


def test_complex_formats_use_their_product_renderers() -> None:
    source = _read("fe/src/components/common/DocumentViewer.tsx")

    assert "ext === 'xlsx' || normalizedMime.includes('spreadsheetml.sheet')" in source
    assert "['pptx', 'rtf', 'odt'].includes(ext)" in source
    assert "['txt', 'md', 'csv', 'json'].includes(ext)" in source


def test_study_media_export_uses_a_background_job_with_status() -> None:
    api_source = _read("server/app/api/v1/study.py")
    task_source = _read("server/app/queue/tasks/study.py")
    frontend_source = _read("fe/src/lib/api.ts")

    assert '"/artifacts/{artifact_id}/export",' in api_source
    assert '"/artifacts/{artifact_id}/export/status",' in api_source
    assert "render_study_artifact_export.apply_async" in api_source
    assert 'name="app.queue.tasks.study.render_study_artifact_export"' in task_source
    assert "max_retries=2" in task_source
    assert "raise self.retry" in task_source
    assert "getStudyArtifactExportStatus" in frontend_source


def test_transform_categories_and_personal_workspace_controls_are_wired() -> None:
    transformations = _read("fe/src/routes/Transformations.tsx")
    knowledge_base = _read("fe/src/components/workspace/SourceLibrary.tsx")
    workspaces = _read("fe/src/components/settings/WorkspaceSettings.tsx")

    assert "selectedCategoryId" in transformations
    assert "apiClient.getCategories(requestedWorkspaceId)" in transformations
    assert "apiClient.setDocumentCategory" in knowledge_base
    assert "WORKSPACE_DATA_CHANGED_EVENT" in knowledge_base
    assert "row.ownerId === user?.id" in workspaces
    assert "AlertDialog" in workspaces
    assert "apiClient.deleteWorkspace" in workspaces
    app = _read("fe/src/App.tsx")
    assert "<Users" not in app


def test_document_tags_are_retired_without_losing_source_scope() -> None:
    document_schema = _read("server/app/schemas/document.py")
    chat_schema = _read("server/app/schemas/chat.py")
    study_schema = _read("server/app/schemas/study.py")
    document_api = _read("server/app/api/v1/documents.py")
    retriever = _read("server/app/services/search/hybrid_retriever_service.py")
    transformations = _read("fe/src/routes/Transformations.tsx")
    migration = _read("server/alembic/versions/remove_document_tags.py")

    assert "scope_tags" not in chat_schema
    assert "tags:" not in document_schema
    assert "tags:" not in study_schema
    assert '"/tags"' not in document_api
    assert "get_all_tags" not in document_api
    assert "document_ids: List[UUID]" in retriever
    assert "tags: List[str]" not in retriever
    assert "selectedCategoryId" in transformations
    assert "documentIds: readyDocumentIds.length" in transformations
    assert 'op.drop_column("documents", "tags")' in migration
    assert 'op.drop_column("conversations", "scope_tags")' in migration
