"""Scrape source configuration and history service."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.core.exceptions import AlreadyExistsError, NotFoundError, ValidationError
from app.db.models.enums import ScrapeStatus
from app.db.models.scrape_run import ScrapeRun
from app.db.models.source import ScrapeSource
from app.repositories.source import ScrapeSourceRepository
from app.schemas.source import ScrapeSourceCreate, ScrapeSourceUpdate


class ScrapeSourceService:
    def __init__(self, db: Any) -> None:
        self.db = db
        self.repo = ScrapeSourceRepository(db)

    async def list(self, skip: int = 0, limit: int = 100):
        return await self.repo.list(skip, limit)

    async def get(self, source_id: UUID) -> ScrapeSource:
        source = await self.repo.get(source_id)
        if source is None:
            raise NotFoundError("Scrape source not found")
        return source

    async def create(self, data: ScrapeSourceCreate) -> ScrapeSource:
        url = str(data.url)
        if await self.repo.by_url(url):
            raise AlreadyExistsError(f"Scrape source URL '{url}' already exists")
        values = data.model_dump()
        values["url"] = url
        return await self.repo.add(ScrapeSource(**values))

    async def update(self, source_id: UUID, data: ScrapeSourceUpdate) -> ScrapeSource:
        source = await self.get(source_id)
        changes = data.model_dump(exclude_unset=True)
        if changes.get("url") is not None:
            url = str(changes["url"])
            other = await self.repo.by_url(url)
            if other is not None and other.id != source.id:
                raise AlreadyExistsError(f"Scrape source URL '{url}' already exists")
            changes["url"] = url
        for key, value in changes.items():
            setattr(source, key, value)
        await self.db.flush()
        return source

    async def delete(self, source_id: UUID) -> None:
        await self.repo.delete(await self.get(source_id))

    async def set_active(self, source_id: UUID, active: bool) -> ScrapeSource:
        source = await self.get(source_id)
        source.is_active = active
        await self.db.flush()
        return source

    async def trigger_scrape(self, source_id: UUID) -> ScrapeRun:
        source = await self.get(source_id)
        if not source.is_active:
            raise ValidationError("Cannot scrape an inactive source")
        raise ValidationError("Scrape execution is not configured yet; source is saved but no spider runner is registered")

    async def runs(self, source_id: UUID, skip: int = 0, limit: int = 100):
        await self.get(source_id)
        return await self.repo.runs(source_id, skip, limit)
