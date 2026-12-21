# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

# from datetime import date

# from pydantic import BaseModel, Field, field_validator


# class CrawlerItem(BaseModel):
#     city: str
#     title: str
#     url: str
#     scheduled_date: date | None = None

#     agenda_items: list[str] = Field(default_factory=list)

#     @field_validator("city", "title")
#     @classmethod
#     def clean(cls, v: str) -> str:
#         return " ".join(v.split())

#     @field_validator("agenda_items")
#     @classmethod
#     def drop_empty(cls, v: list[str]) -> list[str]:
#         return [" ".join(a.split()) for a in v if a and a.strip()]

# app/crawler/items.py

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MatchedKeyword(BaseModel):
    """A single occurrence of a configured keyword inside extracted text."""

    model_config = ConfigDict(extra="forbid")

    keyword: str
    matched_text: str
    start: int = Field(ge=0)
    end: int = Field(gt=0)

    @field_validator("keyword", mode="before")
    @classmethod
    def clean_keyword(cls, value: object) -> object:
        if isinstance(value, str):
            return " ".join(value.split())
        return value

    @model_validator(mode="after")
    def validate_span(self) -> MatchedKeyword:
        if self.end <= self.start:
            raise ValueError(f"end ({self.end}) must be greater than start ({self.start})")
        if self.end - self.start != len(self.matched_text):
            raise ValueError(
                f"Span length ({self.end - self.start}) does not match "
                f"matched_text length ({len(self.matched_text)})"
            )
        return self


class CrawlerItem(BaseModel):
    """Validated output item emitted by crawlers for HTML and PDF documents."""

    model_config = ConfigDict(extra="forbid")

    source_key: str
    city: str
    meeting_title: str
    meeting_date: date | None = None
    document_url: str
    document_type: Literal["html", "pdf"]
    text: str
    content_markdown: str | None = None
    matched_keywords: list[MatchedKeyword] = Field(default_factory=list)


    @field_validator(
        "source_key",
        "city",
        "meeting_title",
        "document_url",
        mode="before",
    )
    @classmethod
    def clean_metadata_strings(cls, value: object) -> object:
        if isinstance(value, str):
            return " ".join(value.split())
        return value

    @model_validator(mode="after")
    def validate_keyword_offsets(self) -> CrawlerItem:
        text_len = len(self.text)
        for match in self.matched_keywords:
            if match.end > text_len:
                raise ValueError(
                    f"Keyword match '{match.keyword}' end offset ({match.end}) "
                    f"exceeds text length ({text_len})"
                )
            actual = self.text[match.start : match.end]
            if actual != match.matched_text:
                raise ValueError(
                    f"Offset mismatch for keyword '{match.keyword}' at "
                    f"[{match.start}:{match.end}]: expected {match.matched_text!r}, "
                    f"got {actual!r}"
                )
        return self
