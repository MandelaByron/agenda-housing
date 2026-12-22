"""Scrape source API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import AnyHttpUrl, Field, field_validator

from app.db.models.enums import SourceType
from app.schemas.base import BaseSchema, TimestampSchema


class ScrapeSourceCreate(BaseSchema):
    name: str = Field(min_length=1, max_length=255)
    url: AnyHttpUrl
    source_type: SourceType = SourceType.HTML
    scraper_key: str = Field(min_length=1, max_length=100)

    scraping_frequency: str = Field(default="daily", min_length=1, max_length=50)
    is_active: bool = True


class ScrapeSourceUpdate(BaseSchema):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    url: AnyHttpUrl | None = None
    source_type: SourceType | None = None
    scraper_key: str | None = Field(default=None, min_length=1, max_length=100)
    scraping_frequency: str | None = Field(default=None, min_length=1, max_length=50)
    is_active: bool | None = None


class ScrapeSourceRead(BaseSchema, TimestampSchema):
    id: UUID
    name: str
    url: str
    source_type: SourceType
    scraper_key: str
    scraping_frequency: str
    is_active: bool
    last_scraped_at: datetime | None


class ScrapeSourceList(BaseSchema):
    items: list[ScrapeSourceRead]
    total: int
