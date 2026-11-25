"""Persist source-bound document receipts; callers own the publication transaction."""
import asyncio
import json
from uuid import UUID, NAMESPACE_URL, uuid5

from fastapi import HTTPException
from sqlalchemy import select, text

from app.db.models import Citation, Chunk, Conversation, Document, DocumentVersion, Message, StudyArtifact, WorkspaceUser
from app.services.study.document_files import VERSION, content_hash, filename_for, render_document


async def stage_answer_document(db, *, owner, workspace, question, answer, binding, citations=(), source_policy=None, failed=False):
    from app.services.study.document_files import requested_file
    extension = requested_file(question)
    if extension is None:
        return {}
    if failed or (source_policy or {}).get('state') in {'error', 'unavailable'}:
        return {'document_file_error': 'FILE_ANSWER_UNAVAILABLE'}
    try:
        binding = {**binding, 'source_hash': content_hash(answer), 'citations': list(citations),
            'dependencies': await _documents(db, workspace, citations)}
        value = await stage_document(db, owner=owner, workspace=workspace, content=answer,
            filename=f'tai-lieu.{extension}', binding=binding)
        return {'document_files': [value]}
    except TimeoutError:
        return {'document_file_error': 'FILE_RENDER_TIMEOUT'}
    except ValueError as exc:
        return {'document_file_error': str(exc)}


async def stage_document(db, *, owner, workspace, content, filename, binding, agent_id=None, actor_run_id=None, parent_run_id=None):
    filename = filename_for(filename)
    binding = json.loads(json.dumps(binding, ensure_ascii=True, sort_keys=True, default=str))
    extension = filename.rsplit('.', 1)[-1].lower()
    # Validate bytes before recording success; no filesystem or object-store orphan on rollback.
    output = await asyncio.wait_for(asyncio.to_thread(render_document, content, extension, filename.rsplit('.', 1)[0]), 10)
    identity = f'{owner}:{workspace}:{json.dumps(binding, sort_keys=True, ensure_ascii=True)}:{filename}:{content_hash(content)}:{VERSION}'
    key = uuid5(NAMESPACE_URL, identity)
    await db.execute(text('SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))'), {'key': f'document-file:{key}'})
    row = await db.get(StudyArtifact, key)
    if row is None:
        meta = {'file_version': VERSION, 'filename': filename, 'format': extension, 'content_hash': content_hash(content),
            'binding': binding, 'size_bytes': len(output.data), 'draft': bool(agent_id)}
        if agent_id:
            meta.update(creator_agent_id=str(agent_id), actor_run_id=str(actor_run_id), parent_run_id=str(parent_run_id),
                conversation_id=binding['conversation_id'])
        row = StudyArtifact(id=key, workspace_id=workspace, created_by=owner,
            artifact_type='agent_file' if agent_id else 'generated_document', title=filename.rsplit('.', 1)[0],
            content_markdown=content, source_mode='agent_draft' if agent_id else 'saved_response_export',
            document_ids=[], source_chunks_json=[], meta_json=meta)
        db.add(row)
        await db.flush()
    return {'artifact_id': str(row.id), 'filename': filename, 'format': extension,
        'download_path': f'/api/v1/study/artifacts/{row.id}/download', 'draft': bool(agent_id)}


async def _documents(db, workspace, citations, *, expected=None):
    dependencies = {}
    for item in citations:
        if not item.get('document_id'):
            continue
        try:
            document_id = UUID(str(item['document_id']))
            chunk_id = UUID(str(item['chunk_id']))
        except (ValueError, TypeError, KeyError):
            raise HTTPException(409, 'FILE_SOURCE_UNAVAILABLE')
        pair = (await db.execute(select(Document, Chunk).join(DocumentVersion,
            DocumentVersion.document_id == Document.id).join(Chunk, Chunk.document_version_id == DocumentVersion.id).where(
                Document.id == document_id, Document.workspace_id == workspace, Document.status.not_in(['DELETED', 'ARCHIVED']),
                Chunk.id == chunk_id).with_for_update(read=True, of=[Document, Chunk, DocumentVersion]))).first()
        if not pair:
            raise HTTPException(409, 'FILE_SOURCE_UNAVAILABLE')
        dependencies[str(chunk_id)] = content_hash(pair[1].content)
    if expected is not None and dependencies != expected:
        raise HTTPException(409, 'FILE_SOURCE_CHANGED')
    return dependencies


async def export_source(db, user, body, *, session_id=None):
    membership = await db.scalar(select(WorkspaceUser).where(WorkspaceUser.user_id == user,
        WorkspaceUser.workspace_id == body.workspace_id).with_for_update(read=True))
    if membership is None:
        raise HTTPException(404, 'Workspace not found')
    if body.source_kind == 'notebook':
        from app.db.models import NotebookAssistantThread, NotebookAssistantTurn
        from app.services.study.notebook_assistant_service import NotebookAssistantService
        if session_id is None:
            raise HTTPException(401, 'Valid session required')
        service = NotebookAssistantService(db, user_id=user, workspace_id=body.workspace_id,
            page_key=body.page_key, session_id=session_id)
        await service.authorize(locked=True)
        pair = (await db.execute(select(NotebookAssistantTurn, NotebookAssistantThread).join(NotebookAssistantThread).where(
            NotebookAssistantTurn.id == body.source_id, NotebookAssistantThread.owner_id == user,
            NotebookAssistantThread.workspace_id == body.workspace_id, NotebookAssistantThread.page_key == body.page_key,
            NotebookAssistantTurn.revision > NotebookAssistantThread.reset_revision,
            NotebookAssistantTurn.answer.is_not(None)).with_for_update(read=True))).first()
        if not pair:
            raise HTTPException(404, 'Notebook response not found')
        turn, thread = pair
        await service._validate_sources(service._turn_context(turn), lock=True, receipt=turn.evidence_json)
        content, citations = turn.answer, (turn.evidence_json or {}).get('citations', [])
        binding = {'source_kind': 'notebook', 'source_id': str(turn.id), 'page_key': body.page_key,
            'notebook_thread_id': str(thread.id)}
    else:
        conversation = await db.scalar(select(Conversation).where(Conversation.id == body.conversation_id,
            Conversation.workspace_id == body.workspace_id, Conversation.deleted_at.is_(None)).with_for_update(read=True))
        if not conversation:
            raise HTTPException(404, 'Conversation not found')
        if body.source_exchange_id:
            if conversation.created_by != user:
                raise HTTPException(404, 'Agent answer not found')
            from app.services.agentic.group_whiteboard import source_answer
            content, _, _, _ = await source_answer(db, conversation.id, body.source_id,
                run_id=body.source_run_id, exchange_id=body.source_exchange_id, lock=True)
            # The public answer resolver verifies branch lineage; retrieve only its public citations.
            from app.db.models import AgentRun, WorkflowOutbox
            run = await db.get(AgentRun, body.source_run_id) if body.source_run_id else None
            if run is None or run.response_message_id:
                saved = await db.get(Message, run.response_message_id if run else body.source_id)
                rows = (saved.message_metadata or {}).get('collaboration', [])
            else:
                rows = [event.payload_json for event in await db.scalars(select(WorkflowOutbox).where(
                    WorkflowOutbox.run_id == run.id, WorkflowOutbox.event_type == 'agent_message'))]
            public = next((item for item in rows if item.get('id') == str(body.source_exchange_id)), {})
            citations = public.get('citations') or []
        else:
            message = await db.scalar(select(Message).where(Message.id == body.source_id,
                Message.conversation_id == conversation.id, Message.role == 'assistant').with_for_update(read=True))
            meta = (message.message_metadata or {}) if message else {}
            if (message is None or message.created_by != user or meta.get('edit_staged')
                    or meta.get('input_blocked') or (meta.get('quality') or {}).get('input_blocked')):
                raise HTTPException(404, 'Published response not found')
            content = message.content
            citations = meta.get('agent_citations') or []
            if not citations:
                rows = await db.execute(select(Citation, DocumentVersion.document_id).join(Chunk,
                    Chunk.id == Citation.chunk_id).join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id)
                    .where(Citation.message_id == message.id))
                citations = [{'document_id': str(document_id), 'chunk_id': str(row.chunk_id)} for row, document_id in rows]
        binding = {'source_kind': 'chat', 'source_id': str(body.source_id) if body.source_id else None,
            'conversation_id': str(conversation.id), 'source_run_id': str(body.source_run_id) if body.source_run_id else None,
            'source_exchange_id': str(body.source_exchange_id) if body.source_exchange_id else None}
    binding.update(source_hash=content_hash(content), citations=citations,
        dependencies=await _documents(db, body.workspace_id, citations))
    return content, binding


async def validate_file_source(db, artifact, *, session_id=None):
    meta = artifact.meta_json or {}
    if meta.get('content_hash') != content_hash(artifact.content_markdown or ''):
        raise HTTPException(409, 'FILE_CONTENT_CHANGED')
    binding = meta.get('binding') or {}
    if binding.get('source_kind') == 'actor':
        from app.services.agentic.adapters.actor_workspace import file_query
        from app.services.agentic.contracts import ExecutionContext
        from app.db.models import AgentRun
        root = await db.scalar(select(AgentRun).where(AgentRun.id == UUID(meta['parent_run_id']),
            AgentRun.user_id == artifact.created_by, AgentRun.workspace_id == artifact.workspace_id).with_for_update(read=True))
        if root is None or root.status not in {'running', 'completed'}:
            raise HTTPException(404, 'Published Agent file not found')
        context = ExecutionContext(user_id=artifact.created_by, workspace_id=artifact.workspace_id,
            conversation_id=UUID(binding['conversation_id']), run_id=root.id if root.status == 'running' else uuid5(root.id, 'download'))
        query = await file_query(db, context)
        if not await db.scalar(query.where(StudyArtifact.id == artifact.id)):
            raise HTTPException(404, 'Published Agent file not found')
        return
    from app.schemas.document_files import DocumentExportRequest
    body = DocumentExportRequest(workspace_id=artifact.workspace_id, format=meta['format'],
        **{key: value for key, value in binding.items() if key in DocumentExportRequest.model_fields})
    content, current = await export_source(db, artifact.created_by, body, session_id=session_id)
    if content_hash(content) != binding.get('source_hash') or current['dependencies'] != binding.get('dependencies'):
        raise HTTPException(409, 'FILE_SOURCE_CHANGED')
