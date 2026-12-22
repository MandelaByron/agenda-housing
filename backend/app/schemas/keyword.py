"""Keyword API schemas."""

from uuid import UUID

from pydantic import Field, field_validator

from app.schemas.base import BaseSchema, TimestampSchema


def normalize_phrase(value: str) -> str:
    return " ".join(value.split())


class KeywordCreate(BaseSchema):
    phrase: str = Field(min_length=1, max_length=255)
    is_active: bool = True
    case_sensitive: bool = False
    whole_word: bool = True

    @field_validator("phrase")
    @classmethod
    def clean_phrase(cls, value: str) -> str:
        value = normalize_phrase(value)
        if not value:
            raise ValueError("phrase cannot be blank")
        return value


class KeywordUpdate(BaseSchema):
    phrase: str | None = Field(default=None, min_length=1, max_length=255)
    is_active: bool | None = None
    case_sensitive: bool | None = None
    whole_word: bool | None = None

    @field_validator("phrase")
    @classmethod
    def clean_phrase(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = normalize_phrase(value)
        if not value:
            raise ValueError("phrase cannot be blank")
        return value


class KeywordRead(BaseSchema, TimestampSchema):
    id: UUID
    phrase: str
    normalized_phrase: str
    is_active: bool
    case_sensitive: bool
    whole_word: bool


class KeywordList(BaseSchema):
    items: list[KeywordRead]
    total: int


class KeywordBulkCreate(BaseSchema):
    keywords: list[KeywordCreate] = Field(min_length=1)


class KeywordBulkResult(BaseSchema):
    created: int
    skipped: int
    items: list[KeywordRead]
