"""Request and response schemas for crawler ingestion."""

from datetime import date, datetime
from uuid import UUID
from typing import Literal

from pydantic import Field, model_validator

from app.schemas.base import BaseSchema


class IngestionDocument(BaseSchema):
    city: str
    meeting_title: str
    meeting_date: date | None = None
    document_url: str
    document_type: Literal["html", "pdf"]
    text: str = Field(min_length=1)
    content_markdown: str | None = None


class AgendaDocumentIngestRequest(IngestionDocument):
    source_key: str
    scrape_run_id: UUID | None = None


class AgendaDocumentBulkIngestRequest(BaseSchema):
    source_key: str
    scrape_run_id: UUID | None = None
    documents: list[IngestionDocument]


class ScrapeRunCompletionRequest(BaseSchema):
    items_found: int = Field(ge=0)
    items_created: int = Field(default=0, ge=0)
    items_updated: int = Field(default=0, ge=0)
    items_skipped: int = Field(default=0, ge=0)


class ScrapeRunFailureRequest(BaseSchema):
    error_message: str = Field(min_length=1)


class IngestionResult(BaseSchema):
    agenda_item_id: UUID
    outcome: Literal["created", "updated", "unchanged"]


class BulkIngestionResult(BaseSchema):
    source_key: str
    items_found: int
    items_created: int
    items_updated: int
    items_skipped: int
    results: list[IngestionResult]


class ScrapeRunResult(BaseSchema):
    id: UUID
    status: str
    finished_at: datetime
