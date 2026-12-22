"""Persistence operations for crawler ingestion."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.agenda import AgendaItem
from app.db.models.keyword import Keyword
from app.db.models.scrape_run import ScrapeRun
from app.db.models.source import ScrapeSource
from app.db.models.word_match import KeywordMatch


class IngestionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def source_by_key(self, key: str) -> ScrapeSource | None:
        return (await self.db.execute(select(ScrapeSource).where(ScrapeSource.scraper_key == key))).scalars().first()

    async def run(self, run_id: UUID) -> ScrapeRun | None:
        return await self.db.get(ScrapeRun, run_id)

    async def document(self, source_id: UUID, url: str) -> AgendaItem | None:
        return (await self.db.execute(select(AgendaItem).where(AgendaItem.source_id == source_id, AgendaItem.source_url == url))).scalars().first()

    async def active_keywords(self) -> list[Keyword]:
        return list((await self.db.execute(select(Keyword).where(Keyword.is_active.is_(True)))).scalars().all())

    async def save_document(self, item: AgendaItem, keywords: list[Keyword], spans: list[tuple[UUID, int, int, str]]) -> None:
        await self.db.flush()
        await self.db.execute(delete(KeywordMatch).where(KeywordMatch.agenda_item_id == item.id))
        self.db.add_all([KeywordMatch(agenda_item_id=item.id, keyword_id=kid, start_position=start, end_position=end, matched_text=matched) for kid, start, end, matched in spans])
        await self.db.flush()

    async def save_run(self, run: ScrapeRun) -> None:
        self.db.add(run)
        await self.db.flush()
