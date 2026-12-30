"""Database operations for housing keywords."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.keyword import Keyword


class KeywordRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_keywords(self, skip: int = 0, limit: int = 100) -> tuple[list[Keyword], int]:
        total = int((await self.db.execute(select(func.count(Keyword.id)))).scalar_one())
        rows = (await self.db.execute(select(Keyword).order_by(Keyword.phrase).offset(skip).limit(limit))).scalars().all()
        return list(rows), total

    async def get(self, keyword_id: UUID) -> Keyword | None:
        return await self.db.get(Keyword, keyword_id)

    async def by_normalized_phrase(self, phrase: str) -> Keyword | None:
        return (await self.db.execute(select(Keyword).where(Keyword.normalized_phrase == phrase.casefold()))).scalars().first()

    async def add(self, keyword: Keyword) -> Keyword:
        self.db.add(keyword)
        await self.db.flush()
        return keyword

    async def delete(self, keyword: Keyword) -> None:
        await self.db.delete(keyword)
        await self.db.flush()
