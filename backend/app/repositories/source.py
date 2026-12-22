"""Persistence operations for scrape sources and runs."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.scrape_run import ScrapeRun
from app.db.models.source import ScrapeSource


class ScrapeSourceRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list(self, skip: int, limit: int) -> tuple[list[ScrapeSource], int]:
        total = int((await self.db.execute(select(func.count(ScrapeSource.id)))).scalar_one())
        rows = (await self.db.execute(select(ScrapeSource).order_by(ScrapeSource.name).offset(skip).limit(limit))).scalars().all()
        return list(rows), total

    async def get(self, source_id: UUID) -> ScrapeSource | None:
        return await self.db.get(ScrapeSource, source_id)

    async def by_url(self, url: str) -> ScrapeSource | None:
        return (await self.db.execute(select(ScrapeSource).where(ScrapeSource.url == url))).scalars().first()

    async def add(self, source: ScrapeSource) -> ScrapeSource:
        self.db.add(source)
        await self.db.flush()
        return source

    async def delete(self, source: ScrapeSource) -> None:
        await self.db.delete(source)
        await self.db.flush()

    async def runs(self, source_id: UUID, skip: int, limit: int) -> tuple[list[ScrapeRun], int]:
        query = select(ScrapeRun).where(ScrapeRun.source_id == source_id)
        total = int((await self.db.execute(select(func.count(ScrapeRun.id)).where(ScrapeRun.source_id == source_id))).scalar_one())
        rows = (await self.db.execute(query.order_by(ScrapeRun.created_at.desc()).offset(skip).limit(limit))).scalars().all()
        return list(rows), total
