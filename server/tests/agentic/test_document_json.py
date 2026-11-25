"""JSON exports preserve reviewed document content, not guessed facts or executable code."""
import json
from uuid import uuid4

import pytest

from app.schemas.document_files import DocumentExportRequest
from app.schemas.study import StudyArtifactExportStatusResponse
from app.services.conversation.surface_capabilities import capability_catalog
from app.services.study.document_files import FORMATS, filename_for, render_document, requested_file


def test_json_is_a_versioned_unicode_document_with_exact_markdown_and_typed_blocks():
    content = '# Tiếng Việt\n\n| Mã | Số |\n|---|---|\n| 0012 | 20.50 |\n| =1+1 | -3 |\n\n```python\nraise RuntimeError("never execute")\n```'
    result = render_document(content, 'json', 'Ôn tập')
    payload = json.loads(result.data)
    assert result.media_type == 'application/json; charset=utf-8'
    assert payload['schema_version'] == 'document-json:v1'
    assert payload['title'] == 'Ôn tập' and payload['content_markdown'] == content
    assert payload['blocks'][0] == {'kind': 'heading', 'text': 'Tiếng Việt', 'level': 1, 'rows': []}
    assert payload['blocks'][1]['rows'] == [['Mã', 'Số'], ['0012', '20.50'], ['=1+1', '-3']]
    assert payload['blocks'][2]['text'] == 'raise RuntimeError("never execute")'
    assert result.data == render_document(content, 'json', 'Ôn tập').data


@pytest.mark.parametrize('content', ['{"duplicate":1,"duplicate":2}', 'NaN', '[1,2]', '<script>alert(1)</script>',
    '```json\n{"total": 150}\n```', '![source](https://example.invalid/private)'])
def test_json_does_not_execute_fetch_or_guess_custom_data_schema(content):
    value = json.loads(render_document(content, 'json').data)
    assert value['content_markdown'] == content
    assert set(value) == {'schema_version', 'title', 'content_markdown', 'blocks'}


@pytest.mark.parametrize('question,expected', [('Tạo file JSON', 'json'), ('Export response.json', 'json'),
    ('Hãy xuất JSON', 'json'), ('Không tạo JSON', None), ('JSON là gì?', None),
    ('Hướng dẫn tạo JSON', None), ('Create JSON and CSV', None)])
def test_json_creation_requires_explicit_unambiguous_command(question, expected):
    assert requested_file(question) == expected


def test_json_is_advertised_and_validated_without_a_new_grant_or_client_content():
    assert set(capability_catalog()['file_formats']) == set(FORMATS)
    assert filename_for('ket-qua.json') == 'ket-qua.json'
    body = {'workspace_id': uuid4(), 'source_kind': 'chat', 'source_id': uuid4(),
        'conversation_id': uuid4(), 'format': 'json'}
    assert DocumentExportRequest(**body).format == 'json'
    for extension in FORMATS:
        assert StudyArtifactExportStatusResponse(artifact_id=uuid4(), extension=extension,
            status='completed', progress=100, stage='completed', download_ready=True).extension == extension
    with pytest.raises(ValueError):
        DocumentExportRequest(**body, content='client must not become export authority')
    for content in ['', 'x' * 65537, '\x00']:
        with pytest.raises(ValueError):
            render_document(content, 'json')
    with pytest.raises(ValueError):
        filename_for('../secret.json')
