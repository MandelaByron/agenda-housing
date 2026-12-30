"""Business logic for managing matching keywords."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.exceptions import AlreadyExistsError, NotFoundError
from app.db.models.keyword import Keyword
from app.repositories.keyword import KeywordRepository
from app.schemas.keyword import KeywordCreate, KeywordUpdate


class KeywordService:
    def __init__(self, db: Any) -> None:
        self.repo = KeywordRepository(db)

    async def list_keywords(self, skip: int = 0, limit: int = 100):
        return await self.repo.list_keywords(skip, limit)

    async def get(self, keyword_id: UUID) -> Keyword:
        keyword = await self.repo.get(keyword_id)
        if keyword is None:
            raise NotFoundError("Keyword not found")
        return keyword

    async def create(self, data: KeywordCreate) -> Keyword:
        normalized = data.phrase.casefold()
        if await self.repo.by_normalized_phrase(normalized):
            raise AlreadyExistsError(f"Keyword '{data.phrase}' already exists")
        return await self.repo.add(Keyword(phrase=data.phrase, normalized_phrase=normalized, is_active=data.is_active, case_sensitive=data.case_sensitive, whole_word=data.whole_word))

    async def bulk_create(self, data: list[KeywordCreate]) -> tuple[list[Keyword], int]:
        created: list[Keyword] = []
        skipped = 0
        seen: set[str] = set()
        for item in data:
            normalized = item.phrase.casefold()
            if normalized in seen or await self.repo.by_normalized_phrase(normalized):
                skipped += 1
                continue
            seen.add(normalized)
            created.append(await self.repo.add(Keyword(phrase=item.phrase, normalized_phrase=normalized, is_active=item.is_active, case_sensitive=item.case_sensitive, whole_word=item.whole_word)))
        return created, skipped

    async def update(self, keyword_id: UUID, data: KeywordUpdate) -> Keyword:
        keyword = await self.get(keyword_id)
        changes = data.model_dump(exclude_unset=True)
        if "phrase" in changes and changes["phrase"] is not None:
            normalized = changes["phrase"].casefold()
            existing = await self.repo.by_normalized_phrase(normalized)
            if existing is not None and existing.id != keyword.id:
                raise AlreadyExistsError(f"Keyword '{changes['phrase']}' already exists")
            keyword.phrase = changes["phrase"]
            keyword.normalized_phrase = normalized
        for field in ("is_active", "case_sensitive", "whole_word"):
            if field in changes and changes[field] is not None:
                setattr(keyword, field, changes[field])
        await self.repo.db.flush()
        return keyword

    async def delete(self, keyword_id: UUID) -> None:
        await self.repo.delete(await self.get(keyword_id))
