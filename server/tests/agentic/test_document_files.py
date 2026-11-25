"""Real file parsers and isolated HTTP/DB checks; no generated code or live model."""
import asyncio
import io
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import select, update

from app.api.deps import get_current_user, get_db
from app.api.v1.study import router
from app.db.models import Chunk, Conversation, Document, DocumentVersion, Message, NotebookAssistantThread, NotebookAssistantTurn, RefreshToken, StudyArtifact, WorkspaceUser
from app.db.session import AsyncSessionLocal
from app.services.study.document_files import FORMATS, filename_for, render_document, requested_file
from app.services.study.document_file_repository import stage_answer_document
from tests.agentic.test_agent_definitions import agent_scope

CONTENT = '# Báo cáo học tập\n\nTiếng Việt: Nguyễn Văn An học lập trình.\n\n## Bảng dữ liệu\n\n| Mã | Giá |\n|---|---|\n| 0012 | 150 |\n| =1+1 | 20.50 |\n\n```python\nprint("safe")\n```'


def assert_file(extension, data):
    if extension == 'docx':
        from docx import Document
        doc = Document(io.BytesIO(data))
        assert 'Nguyễn Văn An' in '\n'.join(p.text for p in doc.paragraphs)
        assert doc.tables[0].cell(1, 0).text == '0012'
    elif extension == 'xlsx':
        from openpyxl import load_workbook
        book = load_workbook(io.BytesIO(data)); sheet = book.active
        assert sheet['A2'].value == '0012' and sheet['B2'].value == 150
        assert sheet['A3'].value == '=1+1' and sheet['A3'].data_type == 's'
        assert sheet['B3'].value == 20.5 and sheet['B3'].number_format == '0.00'
        assert not book._external_links
    elif extension == 'pptx':
        from pptx import Presentation
        deck = Presentation(io.BytesIO(data))
        assert deck.slide_width > deck.slide_height and len(deck.slides) >= 2
        text = '\n'.join(shape.text for slide in deck.slides for shape in slide.shapes if shape.has_text_frame)
        assert 'Nguyễn Văn An' in text
    elif extension == 'pdf':
        from pypdf import PdfReader
        doc = PdfReader(io.BytesIO(data))
        assert 'Nguyễn Văn An' in '\n'.join(page.extract_text() for page in doc.pages)
    elif extension == 'json':
        document = json.loads(data)
        assert document['schema_version'] == 'document-json:v1'
        assert document['content_markdown'] == CONTENT
        table = next(block for block in document['blocks'] if block['kind'] == 'table')
        assert table['rows'][1] == ['0012', '150'] and table['rows'][2] == ['=1+1', '20.50']
    elif extension == 'csv':
        import csv
        rows = list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))
        assert rows[1] == ['0012', '150'] and rows[2][0] == "'=1+1"
    else:
        assert 'Nguyễn Văn An' in data.decode('utf-8')


@pytest.mark.parametrize('extension', FORMATS)
def test_real_unicode_files_reopen_and_preserve_data_without_macros(extension):
    result = render_document(CONTENT, extension)
    assert result.extension == extension and result.media_type == FORMATS[extension]
    assert_file(extension, result.data)
    output = os.environ.get('DOCUMENT_FILES_QA_OUTPUT')
    if output:
        root = Path(output); root.mkdir(parents=True, exist_ok=True)
        (root / f'bao-cao.{extension}').write_bytes(result.data)


@pytest.mark.parametrize('filename', ['../x.docx', 'a/b.pdf', 'a\\b.md', '.x.xlsx', 'x.exe', 'CON.docx', 'a\n.pdf', 'x\u202e.docx', 'a:1.pdf'])
def test_file_names_cannot_escape_or_spoof_native_type(filename):
    with pytest.raises(ValueError): filename_for(filename)


@pytest.mark.parametrize('question,expected', [('Hãy tạo báo cáo Word', 'docx'), ('Xuất bảng Excel', 'xlsx'),
    ('Create report.pdf', 'pdf'), ('Tóm tắt và xuất pptx', 'pptx'), ('Không tạo file pdf', None),
    ('Làm sao tạo file pdf?', None), ('Hướng dẫn tạo Excel', None), ('Tạo pdf và docx', None), ('PDF là gì?', None)])
def test_only_explicit_single_format_creation_intent(question, expected):
    assert requested_file(question) == expected


def test_render_bounds_no_remote_image_or_html_execution():
    output = render_document('# Example\n\n<script>alert(1)</script>\n\n![remote](https://example.invalid/private)', 'docx')
    from docx import Document
    assert not Document(io.BytesIO(output.data)).inline_shapes
    for content in ['', 'x' * 65537]:
        with pytest.raises(ValueError): render_document(content, 'pdf')
    with pytest.raises(ValueError): render_document('text', 'exe')


@pytest_asyncio.fixture
async def file_scope(agent_scope, db_session):
    sid, page, turn_id, message_id = uuid4(), f'draft-{uuid4()}', uuid4(), uuid4()
    sessions = {user: uuid4() for user in agent_scope.users}; sessions[agent_scope.users[0]] = sid
    thread = NotebookAssistantThread(id=uuid4(), owner_id=agent_scope.users[0], workspace_id=agent_scope.workspaces[0],
        page_key=page, revision=1, reset_revision=0)
    db_session.add(thread)
    db_session.add_all([RefreshToken(id=value, user_id=user, token_hash=str(value),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1)) for user, value in sessions.items()])
    db_session.add(Message(id=message_id, conversation_id=agent_scope.conversation, role='assistant', content=CONTENT,
        created_by=agent_scope.users[0], message_metadata={}))
    await db_session.flush()
    db_session.add(NotebookAssistantTurn(id=turn_id, user_message_id=uuid4(), thread_id=thread.id, revision=1,
        idempotency_hash='a' * 64, request_hash='b' * 64, question='Create report', answer=CONTENT,
        page_hash='c' * 64, model='fixture', provider='fixture', evidence_json={}))
    await db_session.commit()
    app = FastAPI(); app.include_router(router)
    @app.middleware('http')
    async def session(request, call_next):
        request.state.auth_session_id = sessions[agent_scope.current['id']]
        return await call_next(request)
    async def database():
        async with AsyncSessionLocal() as db: yield db
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=agent_scope.current['id'])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        yield SimpleNamespace(client=client, scope=agent_scope, sid=sid, page=page, turn=turn_id, message=message_id, thread=thread.id)


def request_body(env, kind, extension='docx'):
    return {'workspace_id': str(env.scope.workspaces[0]), 'source_kind': kind, 'format': extension,
        'source_id': str(env.turn if kind == 'notebook' else env.message),
        **({'page_key': env.page} if kind == 'notebook' else {'conversation_id': str(env.scope.conversation)})}


@pytest.mark.asyncio
@pytest.mark.parametrize('kind', ['chat', 'notebook'])
@pytest.mark.parametrize('extension', FORMATS)
async def test_export_all_formats_download_native_and_retry_is_idempotent(file_scope, kind, extension):
    env = file_scope; body = request_body(env, kind, extension)
    responses = await asyncio.gather(*(env.client.post('/study/files', json=body) for _ in range(2)))
    assert all(row.status_code == 201 for row in responses), [row.text for row in responses]
    assert responses[0].json() == responses[1].json()
    value = responses[0].json()
    prepared = await env.client.post(f"/study/artifacts/{value['artifact_id']}/export")
    assert prepared.status_code == 202, prepared.text
    assert prepared.json()['download_ready'] and prepared.json()['extension'] == extension
    downloaded = await env.client.get(value['download_path'].removeprefix('/api/v1'))
    assert downloaded.status_code == 200, downloaded.text[:200]
    assert f'document.{extension}' in downloaded.headers['content-disposition']
    assert downloaded.headers['cache-control'] == 'no-store'
    assert_file(extension, downloaded.content)


@pytest.mark.asyncio
@pytest.mark.parametrize('kind', ['chat', 'notebook'])
@pytest.mark.parametrize('extension', ['docx', 'json'])
async def test_other_owner_workspace_deleted_branch_reset_and_session_are_denied(file_scope, db_session, kind, extension):
    env = file_scope; body = request_body(env, kind, extension)
    response = await env.client.post('/study/files', json=body)
    assert response.status_code == 201, response.text
    path = response.json()['download_path'].removeprefix('/api/v1')
    env.scope.current['id'] = env.scope.users[1]
    assert (await env.client.post('/study/files', json=body)).status_code in {403, 404}
    assert (await env.client.get(path)).status_code == 404
    assert (await env.client.get(f"/study/artifacts/{response.json()['artifact_id']}")).status_code == 404
    env.scope.current['id'] = env.scope.users[0]
    assert (await env.client.post('/study/files', json={**body, 'workspace_id': str(env.scope.workspaces[1])})).status_code in {403, 404}
    if kind == 'chat':
        await db_session.execute(update(Message).where(Message.id == env.message).values(content='Changed after export'))
        await db_session.commit()
        assert (await env.client.get(path)).status_code == 409
        await db_session.execute(update(Conversation).where(Conversation.id == env.scope.conversation).values(deleted_at=datetime.now(timezone.utc)))
    else:
        await db_session.execute(update(RefreshToken).where(RefreshToken.id == env.sid).values(revoked_at=datetime.now(timezone.utc)))
        await db_session.commit()
        assert (await env.client.get(path)).status_code == 401
        await db_session.execute(update(RefreshToken).where(RefreshToken.id == env.sid).values(revoked_at=None))
        await db_session.execute(update(NotebookAssistantThread).where(NotebookAssistantThread.id == env.thread).values(reset_revision=1))
    await db_session.commit()
    assert (await env.client.get(path)).status_code in {404, 409}


@pytest.mark.asyncio
async def test_export_rejects_client_content_code_and_wrong_scope_fields(file_scope):
    env = file_scope; body = request_body(env, 'chat')
    for extra in [{'content': 'FORGED'}, {'code': 'open("/etc/passwd")'}, {'format': 'exe'}, {'page_key': env.page}]:
        assert (await env.client.post('/study/files', json={**body, **extra})).status_code == 422


@pytest.mark.asyncio
async def test_auto_document_stage_flushes_only_and_rollback_erases_artifact(file_scope, db_session):
    env = file_scope
    value = await stage_answer_document(db_session, owner=env.scope.users[0], workspace=env.scope.workspaces[0],
        question='Hãy tạo file docx', answer=CONTENT, binding={'source_kind': 'chat', 'source_id': str(env.message),
            'conversation_id': str(env.scope.conversation)})
    key = UUID(value['document_files'][0]['artifact_id'])
    assert await db_session.get(StudyArtifact, key)
    await db_session.rollback()
    assert await db_session.get(StudyArtifact, key) is None


def test_excel_multiple_tables_and_powerpoint_long_heading_preserve_content():
    from openpyxl import load_workbook
    from pptx import Presentation
    extra = '\n\n| Second | Value |\n|---|---|\n| two | 2 |'
    book = load_workbook(io.BytesIO(render_document(CONTENT + extra, 'xlsx').data))
    assert book.sheetnames == ['Data', 'Data 2'] and book['Data 2']['B2'].value == 2
    with pytest.raises(ValueError, match='FILE_SINGLE_TABLE_REQUIRED'):
        render_document(CONTENT + extra, 'csv')
    heading = 'Long heading ' * 100 + 'END_MARKER'
    slides = Presentation(io.BytesIO(render_document('# ' + heading, 'pptx').data)).slides
    assert len(slides) > 1
    assert any('END_MARKER' in shape.text for slide in slides for shape in slide.shapes if shape.has_text_frame)
    assert all(len(shape.text_frame.paragraphs) <= 10 for slide in slides for shape in slide.shapes if shape.has_text_frame)
    table_slides = Presentation(io.BytesIO(render_document('# Table\n\n| A | B |\n|---|---|\n| one | two |', 'pptx').data)).slides
    assert len(table_slides) == 1 and any(shape.has_table for shape in table_slides[0].shapes)


@pytest.mark.asyncio
@pytest.mark.parametrize('extension', FORMATS)
async def test_group_member_tool_creates_real_file_and_download_requires_published_branch(file_scope, db_session, monkeypatch, extension):
    from tests.agentic.test_independent_actors import actors, provider, run
    from app.services.agentic.finalizer import AgenticResultFinalizer
    env = file_scope
    definitions, context = await actors(env.scope, db_session, ['create_document_file:v1'])
    provider(monkeypatch, [
        {'action': 'call_agent', 'agent_id': definitions[1]['id'], 'task': 'Prepare the requested draft'},
        {'action': 'tool', 'tool': 'create_document_file:v1', 'arguments': {'filename': f'practice.{extension}', 'content': CONTENT}},
        {'action': 'finish', 'content': 'The draft is available.'},
        {'action': 'finish', 'content': 'Review the draft before using it.'}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == 'completed', execution.result
    artifact = await db_session.scalar(select(StudyArtifact).where(StudyArtifact.workspace_id == env.scope.workspaces[0], StudyArtifact.artifact_type == 'agent_file'))
    assert artifact.meta_json['creator_agent_id'] == definitions[1]['id']
    published = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=env.scope.conversation, requested_model=None)
    path = f'/study/artifacts/{artifact.id}/download'
    response = await env.client.get(path)
    assert response.status_code == 200, response.text[:200]
    assert_file(extension, response.content)
    # Editing away the published branch makes all file links from that run unavailable.
    await db_session.delete(published.message); await db_session.commit()
    assert (await env.client.get(path)).status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize('extension', ['pdf', 'json'])
async def test_old_markdown_grant_does_not_grant_office_or_peer_permission(file_scope, db_session, monkeypatch, extension):
    import json
    from tests.agentic.test_independent_actors import actors, provider, run
    env = file_scope
    _, context = await actors(env.scope, db_session, ['create_text_file:v1'])
    mock = provider(monkeypatch, [
        {'action': 'tool', 'tool': 'create_document_file:v1', 'arguments': {'filename': f'no.{extension}', 'content': CONTENT}},
        {'action': 'finish', 'content': 'This action needs an explicit permission.'}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == 'completed'
    assert 'AGENT_TOOL_NOT_GRANTED' in json.dumps(mock.generate_completion.await_args_list[1].args[0])
    assert not await db_session.scalar(select(StudyArtifact.id).where(StudyArtifact.workspace_id == env.scope.workspaces[0]))


@pytest.mark.asyncio
@pytest.mark.parametrize('mode', ['direct', 'team_queue'])
async def test_json_file_current_direct_and_shared_queue_runtime(file_scope, db_session, monkeypatch, mode, caplog):
    import logging
    caplog.set_level(logging.INFO, logger='app.services.conversation.turn_observability')
    from tests.agentic.test_independent_actors import actors, run
    from tests.agentic.test_parallel_team import team
    from tests.agentic.test_team_scheduler import finished, provider, task
    from app.services.agentic.finalizer import AgenticResultFinalizer
    env = file_scope
    definitions, context = await (team if mode == 'team_queue' else actors)(
        env.scope, db_session, ['create_document_file:v1'])
    worker = definitions[1]['id']
    if mode == 'direct':
        context.agent_snapshot = next(item for item in context.group_snapshot.members if str(item.agent_id) == worker)
        context.model_requested = context.agent_snapshot.config.model
        context.group_snapshot = None
    calls = {}
    async def complete(messages, **kwargs):
        inbox = json.loads(messages[1]['content'])
        actor = inbox['identity']['id']
        calls[actor] = calls.get(actor, 0) + 1
        if mode == 'team_queue' and actor == definitions[0]['id']:
            action = {'action': 'create_tasks', 'tasks': [task('json-file', worker)]} if calls[actor] == 1 else {
                'action': 'finish', 'content': 'Review the attached document before using it.'} if finished(inbox) else {'action': 'wait_for_tasks'}
        elif calls[actor] == 1:
            action = {'action': 'tool', 'tool': 'create_document_file:v1',
                'arguments': {'filename': 'practice.json', 'content': CONTENT}}
        else:
            action = {'action': 'finish', 'content': 'Review the attached draft.'}
        return json.dumps(action), 'fixture', 'fixture-text'
    provider(monkeypatch, complete)
    execution, _ = await run(db_session, context, max_input_tokens=32000, max_output_tokens=10000,
        max_steps=20, max_tool_calls=12)
    assert execution.result.status == 'completed', execution.result
    assert execution.tracker.usage.input_tokens <= 32000
    telemetry = [json.loads(row.message) for row in caplog.records
        if row.name == 'app.services.conversation.turn_observability']
    completed = [row for row in telemetry if row['event'] == 'execution_finished']
    assert completed and {row['trace_id'] for row in completed} == {str(context.run_id)}
    assert {row['surface'] for row in completed} == {'group' if mode == 'team_queue' else 'agent'}
    assert any(row['operation'] == 'tool' and row['status'] == 'succeeded' for row in completed)
    assert {row['span_id'] for row in telemetry if row['event'] == 'execution_started'} == {
        row['span_id'] for row in completed}
    if mode == 'team_queue':
        tasks = list(execution.team_scheduler.tasks.values())
        assert len(tasks) == 1 and tasks[0].state == 'completed' and str(tasks[0].owner) == worker
        assert any(row['kind'] == 'response' and row.get('reply_to') == tasks[0].id
            and row['author']['id'] == worker for row in execution.transcript)
    else:
        assert execution.team_scheduler is None
    artifact = await db_session.scalar(select(StudyArtifact).where(
        StudyArtifact.workspace_id == env.scope.workspaces[0], StudyArtifact.artifact_type == 'agent_file'))
    assert artifact.meta_json['creator_agent_id'] == worker and artifact.meta_json['format'] == 'json'
    await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=env.scope.conversation, requested_model=None)
    response = await env.client.get(f'/study/artifacts/{artifact.id}/download')
    assert response.status_code == 200, response.text[:200]
    assert_file('json', response.content)


@pytest.mark.asyncio
async def test_export_rechecks_citation_content_and_current_membership(file_scope, db_session):
    env = file_scope
    document = Document(id=uuid4(), workspace_id=env.scope.workspaces[0], created_by=env.scope.users[0], title='Actual source', doc_type='text', source='text', status='READY')
    db_session.add(document); await db_session.flush()
    version = DocumentVersion(id=uuid4(), document_id=document.id, version=1, original_file_key='fixture')
    db_session.add(version); await db_session.flush()
    chunk = Chunk(id=uuid4(), document_version_id=version.id, chunk_index=0, content='Original evidence')
    db_session.add(chunk)
    await db_session.execute(update(Message).where(Message.id == env.message).values(message_metadata={'agent_citations': [
        {'document_id': str(document.id), 'chunk_id': str(chunk.id), 'title': 'Actual source'}]}))
    await db_session.commit()
    response = await env.client.post('/study/files', json=request_body(env, 'chat'))
    assert response.status_code == 201, response.text
    path = response.json()['download_path'].removeprefix('/api/v1')
    await db_session.execute(update(Chunk).where(Chunk.id == chunk.id).values(content='Changed evidence')); await db_session.commit()
    assert (await env.client.get(path)).status_code == 409
    await db_session.execute(update(Document).where(Document.id == document.id).values(status='ARCHIVED')); await db_session.commit()
    assert (await env.client.get(path)).status_code == 409


@pytest.mark.asyncio
async def test_render_timeout_is_explicit_and_never_creates_a_receipt(file_scope, db_session, monkeypatch):
    from unittest.mock import AsyncMock
    env = file_scope
    monkeypatch.setattr('app.services.study.document_file_repository.stage_document', AsyncMock(side_effect=TimeoutError))
    response = await env.client.post('/study/files', json=request_body(env, 'chat'))
    assert response.status_code == 504 and 'FILE_RENDER_TIMEOUT' in response.text
    result = await stage_answer_document(db_session, owner=env.scope.users[0], workspace=env.scope.workspaces[0],
        question='Create report.pdf', answer=CONTENT, binding={})
    assert result == {'document_file_error': 'FILE_RENDER_TIMEOUT'}


@pytest.mark.asyncio
async def test_finalizer_auto_file_metadata_survives_reload_and_no_second_response(file_scope, db_session, monkeypatch):
    from tests.agentic.test_independent_actors import actors, provider, run
    from app.services.agentic.finalizer import AgenticResultFinalizer
    env = file_scope
    definitions, context = await actors(env.scope, db_session, ['create_document_file:v1'])
    context.agent_snapshot = next(item for item in context.group_snapshot.members if str(item.agent_id) == definitions[1]['id'])
    user = Message(id=uuid4(), conversation_id=env.scope.conversation, role='user', content='Create report.docx', created_by=env.scope.users[0])
    db_session.add(user); await db_session.commit(); context.request_message_id = user.id
    provider(monkeypatch, [{'action': 'finish', 'content': '# Practice\n\nStart by checking the result.'}])
    execution, _ = await run(db_session, context, user.content)
    assert execution.result.status == 'completed', execution.result
    published = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=env.scope.conversation, requested_model=None)
    await db_session.refresh(published.message)
    file = published.message.message_metadata['document_files'][0]
    assert file['format'] == 'docx'
    response = await env.client.get(file['download_path'].removeprefix('/api/v1'))
    assert response.status_code == 200, response.text[:200]


@pytest.mark.asyncio
@pytest.mark.parametrize('mode', ['new', 'edit', 'blocked', 'cancelled', 'review_error', 'review_unavailable', 'generation_failed'])
async def test_ordinary_chat_auto_files_follow_publication_and_cancel(file_scope, db_session, mode):
    from app.services.conversation.chat_pipeline import ChatPipeline
    env = file_scope
    pipeline = ChatPipeline(db_session)
    pipeline._current_request_user_id = env.scope.users[0]
    pipeline._current_workspace_id = env.scope.workspaces[0]
    pipeline._current_user_content = 'Create report.docx'
    pipeline._current_runtime_metadata = {'quality': {'input_blocked': mode == 'blocked'}}
    if mode.startswith('review_'):
        pipeline._current_runtime_metadata['source_policy'] = {'state': mode.removeprefix('review_')}
    if mode == 'generation_failed':
        pipeline._current_runtime_metadata['quality']['generation'] = {'failed': True}
    pipeline._current_request_metadata = {'request_source': 'edit_reprocess' if mode == 'edit' else 'new'}
    pipeline._evaluation_mode = True
    pipeline._cancelled = mode == 'cancelled'
    message = await db_session.get(Message, env.message)
    if mode == 'cancelled':
        with pytest.raises(asyncio.CancelledError):
            await pipeline._emit_saved_and_schedule_summary(message, env.scope.conversation)
        return
    await pipeline._emit_saved_and_schedule_summary(message, env.scope.conversation)
    await db_session.refresh(message)
    files = message.message_metadata.get('document_files', [])
    assert bool(files) == (mode in {'new', 'edit'})
    if mode in {'review_error', 'review_unavailable', 'generation_failed'}:
        assert message.message_metadata['document_file_error'] == 'FILE_ANSWER_UNAVAILABLE'
    if mode == 'edit':
        key = UUID(files[0]['artifact_id'])
        await db_session.rollback()
        assert await db_session.get(StudyArtifact, key) is None
        await db_session.refresh(message)
        assert not message.message_metadata.get('document_files')


@pytest.mark.asyncio
@pytest.mark.parametrize('state', ['error', 'unavailable'])
async def test_failed_answer_never_calls_renderer_or_creates_file(state, monkeypatch):
    from unittest.mock import AsyncMock
    render = AsyncMock(side_effect=AssertionError('Do not render an unavailable answer'))
    monkeypatch.setattr('app.services.study.document_file_repository.stage_document', render)
    value = await stage_answer_document(None, owner=uuid4(), workspace=uuid4(), question='Create report.docx',
        answer='Verification is unavailable.', binding={'source_kind': 'notebook'}, source_policy={'state': state})
    assert value == {'document_file_error': 'FILE_ANSWER_UNAVAILABLE'}
    render.assert_not_awaited()


@pytest.mark.asyncio
async def test_file_library_filters_native_types_page_scope_pagination_and_owner(file_scope):
    env = file_scope
    query = {'workspace_id': str(env.scope.workspaces[0])}
    for extension in FORMATS:
        assert (await env.client.post('/study/files', json=request_body(env, 'chat', extension))).status_code == 201
    assert (await env.client.post('/study/files', json=request_body(env, 'notebook'))).status_code == 201
    response = await env.client.get('/study/files', params={**query, 'limit': 2})
    assert response.status_code == 200 and response.headers['cache-control'] == 'no-store'
    page = response.json(); assert len(page['items']) == 2 and page['next_offset'] == 2
    second = (await env.client.get('/study/files', params={**query, 'offset': page['next_offset']})).json()
    assert len(second['items']) == len(FORMATS) - 1 and second['next_offset'] is None
    assert len({item['id'] for item in [*page['items'], *second['items']]}) == len(FORMATS) + 1
    docx = (await env.client.get('/study/files', params={**query, 'format': 'docx'})).json()['items']
    assert len(docx) == 2 and all(item['format'] == 'docx' for item in docx)
    structured = (await env.client.get('/study/files', params={**query, 'format': 'json'})).json()['items']
    assert len(structured) == 1 and structured[0]['format'] == 'json'
    assert (await env.client.get(f"/study/artifacts/{structured[0]['id']}/download")).status_code == 200
    note = (await env.client.get('/study/files', params={**query, 'page_key': env.page})).json()['items']
    assert len(note) == 1 and note[0]['page_key'] == env.page
    assert (await env.client.get('/study/files', params={**query, 'format': 'exe'})).status_code == 422
    env.scope.current['id'] = env.scope.users[1]
    assert (await env.client.get('/study/files', params=query)).json()['items'] == []
    env.scope.current['id'] = env.scope.users[3]
    assert (await env.client.get('/study/files', params=query)).status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize('failure', ['review', 'generation', 'edit', 'deleted'])
async def test_library_hides_invalid_history_and_download_export_recheck(file_scope, db_session, failure):
    env = file_scope
    created = await env.client.post('/study/files', json=request_body(env, 'chat'))
    assert created.status_code == 201
    preview = await env.client.get(f"/study/artifacts/{created.json()['artifact_id']}")
    assert preview.status_code == 200 and CONTENT in preview.json()['content_markdown']
    assert preview.headers['cache-control'] == 'no-store'
    if failure == 'deleted':
        await db_session.execute(update(Conversation).where(Conversation.id == env.scope.conversation).values(deleted_at=datetime.now(timezone.utc)))
    elif failure == 'edit':
        await db_session.execute(update(Message).where(Message.id == env.message).values(content='Updated branch'))
    else:
        meta = {'source_policy': {'state': 'error'}} if failure == 'review' else {'quality': {'generation': {'failed': True}}}
        await db_session.execute(update(Message).where(Message.id == env.message).values(message_metadata=meta))
    await db_session.commit()
    listed = await env.client.get('/study/files', params={'workspace_id': str(env.scope.workspaces[0])})
    assert listed.status_code == 200 and listed.json()['items'] == []
    assert (await env.client.get(f"/study/artifacts/{created.json()['artifact_id']}")).status_code in {404, 409}
    assert (await env.client.get(created.json()['download_path'].removeprefix('/api/v1'))).status_code in {404, 409}
    if failure != 'edit':
        assert (await env.client.post('/study/files', json=request_body(env, 'chat'))).status_code in {404, 409}


@pytest.mark.asyncio
async def test_library_never_lists_or_downloads_unpublished_legacy_agent_files(file_scope, db_session):
    env = file_scope
    hidden = StudyArtifact(id=uuid4(), workspace_id=env.scope.workspaces[0], created_by=env.scope.users[0],
        artifact_type='agent_file', title='Not published', content_markdown='Private unfinished draft',
        source_mode='agent_draft', document_ids=[], source_chunks_json=[], meta_json={'filename': 'hidden.md',
            'parent_run_id': str(uuid4()), 'actor_run_id': str(uuid4()), 'conversation_id': str(env.scope.conversation)})
    db_session.add(hidden); await db_session.commit()
    listed = await env.client.get('/study/files', params={'workspace_id': str(env.scope.workspaces[0])})
    assert listed.status_code == 200 and listed.json()['items'] == []
    assert (await env.client.get(f'/study/artifacts/{hidden.id}/download')).status_code == 404
    assert (await env.client.get(f'/study/artifacts/{hidden.id}')).status_code == 404


@pytest.mark.asyncio
async def test_file_library_conversation_scope_excludes_other_rooms_and_notes(file_scope, db_session):
    env = file_scope
    own = await env.client.post('/study/files', json=request_body(env, 'chat'))
    assert own.status_code == 201
    assert (await env.client.post('/study/files', json=request_body(env, 'notebook'))).status_code == 201
    other = Conversation(id=uuid4(), workspace_id=env.scope.workspaces[0], created_by=env.scope.users[0], title='Other group')
    db_session.add(other); await db_session.flush()
    message = Message(id=uuid4(), conversation_id=other.id, role='assistant', content=CONTENT, created_by=env.scope.users[0])
    db_session.add(message); await db_session.commit()
    other_body = {**request_body(env, 'chat'), 'conversation_id': str(other.id), 'source_id': str(message.id)}
    assert (await env.client.post('/study/files', json=other_body)).status_code == 201
    query = {'workspace_id': str(env.scope.workspaces[0]), 'conversation_id': str(env.scope.conversation)}
    listed = await env.client.get('/study/files', params={**query, 'limit': 1})
    assert listed.status_code == 200, listed.text
    assert [item['id'] for item in listed.json()['items']] == [own.json()['artifact_id']]
    assert listed.json()['items'][0]['source_kind'] == 'chat'
    assert listed.json()['items'][0]['source_title']
    assert listed.json()['next_offset'] is None
    assert (await env.client.get('/study/files', params={**query, 'page_key': env.page})).status_code == 422
    assert (await env.client.get('/study/files', params={**query, 'conversation_id': str(uuid4())})).status_code == 404
    env.scope.current['id'] = env.scope.users[1]
    assert (await env.client.get('/study/files', params=query)).status_code == 404
    env.scope.current['id'] = env.scope.users[0]
    await db_session.execute(update(Conversation).where(Conversation.id == env.scope.conversation).values(deleted_at=datetime.now(timezone.utc)))
    await db_session.commit()
    assert (await env.client.get('/study/files', params=query)).status_code == 404


@pytest.mark.asyncio
async def test_image_library_conversation_filter_keeps_owner_and_room_scope(file_scope, db_session):
    from app.api.v1.chat import get_workspace_images
    env = file_scope
    other = Conversation(id=uuid4(), workspace_id=env.scope.workspaces[0], created_by=env.scope.users[0], title='Other image room')
    db_session.add(other); await db_session.flush()
    db_session.add(Message(id=uuid4(), conversation_id=other.id, role='assistant', content='Other image', attached_image='data:image/png;base64,OTHER', created_by=env.scope.users[0]))
    await db_session.execute(update(Message).where(Message.id == env.message).values(attached_image='data:image/png;base64,THIS'))
    await db_session.commit()
    user = SimpleNamespace(id=env.scope.users[0])
    all_images = await get_workspace_images(env.scope.workspaces[0], db=db_session, current_user=user)
    images = await get_workspace_images(env.scope.workspaces[0], conversation_id=env.scope.conversation, db=db_session, current_user=user)
    assert len(all_images) == 2 and len(images) == 1 and images[0]['conversation_id'] == str(env.scope.conversation)
    assert images[0]['url'] == 'data:image/png;base64,THIS'
    assert await get_workspace_images(env.scope.workspaces[0], conversation_id=other.id, db=db_session, current_user=SimpleNamespace(id=env.scope.users[1])) == []


@pytest.mark.asyncio
async def test_agent_library_matches_actual_author_not_room_or_coordinator(file_scope, db_session):
    from tests.agentic.test_agent_definitions import create, body
    env = file_scope
    first, second = await create(env.scope), await create(env.scope, body(name='Peer'))
    exchange = uuid4()
    meta = {'responding_agent': {'id': first['id'], 'name': 'Leader'}, 'collaboration': [
        {'id': str(exchange), 'kind': 'response', 'author': {'id': second['id'], 'name': 'Peer'}, 'content': CONTENT}]}
    await db_session.execute(update(Message).where(Message.id == env.message).values(message_metadata=meta))
    await db_session.commit()
    own = await env.client.post('/study/files', json=request_body(env, 'chat'))
    peer = await env.client.post('/study/files', json={**request_body(env, 'chat'), 'source_exchange_id': str(exchange)})
    note = await env.client.post('/study/files', json=request_body(env, 'notebook'))
    assert own.status_code == peer.status_code == note.status_code == 201
    for agent, artifact in [(first, own), (second, peer)]:
        query = {**env.scope.query, 'agent_id': agent['id'], 'limit': 1}
        listed = await env.client.get('/study/files', params=query)
        assert listed.status_code == 200, listed.text
        assert [item['id'] for item in listed.json()['items']] == [artifact.json()['artifact_id']]
        assert listed.json()['next_offset'] is None  # Filter before pagination.
        combined = await env.client.get('/study/files', params={**query, 'conversation_id': str(env.scope.conversation)})
        assert combined.json()['items'] == listed.json()['items']
        assert (await env.client.get('/study/files', params={**query, 'page_key': env.page})).status_code == 422
    assert (await env.client.get('/study/files', params={**env.scope.query, 'agent_id': str(uuid4())})).status_code == 404
    env.scope.current['id'] = env.scope.users[1]
    assert (await env.client.get('/study/files', params={**env.scope.query, 'agent_id': first['id']})).status_code == 404
    env.scope.current['id'] = env.scope.users[0]
    await db_session.execute(update(Message).where(Message.id == env.message).values(content='Changed answer'))
    await db_session.commit()
    assert (await env.client.get('/study/files', params={**env.scope.query, 'agent_id': first['id']})).json()['items'] == []


@pytest.mark.asyncio
async def test_agent_image_library_never_inherits_user_uploads_or_peer_images(file_scope, db_session):
    from tests.agentic.test_agent_definitions import create, body
    from app.api.v1.chat import get_workspace_images
    env = file_scope
    first, second = await create(env.scope), await create(env.scope, body(name='Peer'))
    for role, author in [('assistant', first['id']), ('assistant', second['id']), ('user', None)]:
        db_session.add(Message(id=uuid4(), conversation_id=env.scope.conversation, role=role, content='Image',
            attached_image=f'data:image/png;base64,{author or "UPLOAD"}', created_by=env.scope.users[0],
            message_metadata={'responding_agent': {'id': author}} if author else {}))
    await db_session.commit()
    images = await get_workspace_images(env.scope.workspaces[0], agent_id=UUID(first['id']),
        db=db_session, current_user=SimpleNamespace(id=env.scope.users[0]))
    assert len(images) == 1 and images[0]['url'].endswith(first['id'])
    with pytest.raises(Exception) as denied:
        await get_workspace_images(env.scope.workspaces[0], agent_id=UUID(first['id']),
            db=db_session, current_user=SimpleNamespace(id=env.scope.users[1]))
    assert denied.value.status_code == 404
