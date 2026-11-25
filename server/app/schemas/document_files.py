from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator


class DocumentExportRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    workspace_id: UUID
    source_kind: Literal['chat', 'notebook']
    source_id: UUID | None = None
    format: Literal['md', 'txt', 'csv', 'json', 'docx', 'xlsx', 'pdf', 'pptx']
    conversation_id: UUID | None = None
    page_key: str | None = None
    source_run_id: UUID | None = None
    source_exchange_id: UUID | None = None

    @model_validator(mode='after')
    def scope_pair(self):
        if self.source_kind == 'notebook':
            from app.schemas.notebook_assistant import validate_page_key
            if not self.source_id or not self.page_key or self.conversation_id or self.source_run_id or self.source_exchange_id:
                raise ValueError('Notebook export requires exactly a page and saved response')
            validate_page_key(self.page_key)
        elif not self.conversation_id or self.page_key or not (self.source_id or self.source_run_id and self.source_exchange_id):
            raise ValueError('Chat export requires a saved answer in a conversation')
        if self.source_run_id and not self.source_exchange_id or self.source_exchange_id and not (self.source_run_id or self.source_id):
            raise ValueError('Peer exports require a saved message or run plus exchange')
        return self
