"""Agenda document API schemas."""

from datetime import date, datetime
from uuid import UUID

from app.schemas.base import BaseSchema


class AgendaDocumentListItem(BaseSchema):
    id: UUID
    source_key: str
    city: str
    title: str
    source_url: str
    meeting_date: date | None
    content_hash: str
    last_seen_at: datetime | None
    created_at: datetime
    updated_at: datetime | None


class AgendaDocumentRead(AgendaDocumentListItem):
    extracted_text: str
    content_markdown: str | None


class AgendaDocumentUpdate(BaseSchema):
    title: str | None = None
    source_url: str | None = None
    meeting_date: date | None = None
    content_markdown: str | None = None


class AgendaDocumentList(BaseSchema):
    items: list[AgendaDocumentListItem]
    total: int
    page: int
    page_size: int


class KeywordMatchRead(BaseSchema):
    id: UUID
    agenda_item_id: UUID
    keyword_id: UUID
    keyword: str
    start_position: int
    end_position: int
    matched_text: str


class KeywordMatchList(BaseSchema):
    items: list[KeywordMatchRead]
    total: int
    page: int
    page_size: int


class RematchResult(BaseSchema):
    agenda_document_id: UUID
    match_count: int
