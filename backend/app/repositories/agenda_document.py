"""Database operations for agenda documents and keyword matches."""

from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.agenda import AgendaItem
from app.db.models.keyword import Keyword
from app.db.models.word_match import KeywordMatch


class AgendaDocumentRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_documents(self, *, page: int, page_size: int, search: str | None, source_key: str | None, meeting_date_from, meeting_date_to):
        query = select(AgendaItem)
        if search:
            pattern = f"%{search}%"
            query = query.where(or_(AgendaItem.title.ilike(pattern), AgendaItem.extracted_text.ilike(pattern)))
        if source_key:
            query = query.where(AgendaItem.source_key == source_key)
        if meeting_date_from:
            query = query.where(AgendaItem.meeting_date >= meeting_date_from)
        if meeting_date_to:
            query = query.where(AgendaItem.meeting_date <= meeting_date_to)
        total = int((await self.db.execute(select(func.count()).select_from(query.subquery()))).scalar_one())
        rows = (await self.db.execute(query.order_by(AgendaItem.meeting_date.desc().nullslast(), AgendaItem.created_at.desc()).offset((page - 1) * page_size).limit(page_size))).scalars().all()
        return list(rows), total

    async def get(self, document_id: UUID) -> AgendaItem | None:
        return await self.db.get(AgendaItem, document_id)

    async def delete(self, document: AgendaItem) -> None:
        await self.db.delete(document)
        await self.db.flush()

    async def matches(self, document_id: UUID, keyword_id: UUID | None, page: int, page_size: int):
        query = select(KeywordMatch, Keyword.phrase).join(Keyword, Keyword.id == KeywordMatch.keyword_id).where(KeywordMatch.agenda_item_id == document_id)
        if keyword_id:
            query = query.where(KeywordMatch.keyword_id == keyword_id)
        total = int((await self.db.execute(select(func.count()).select_from(query.subquery()))).scalar_one())
        rows = (await self.db.execute(query.order_by(KeywordMatch.start_position).offset((page - 1) * page_size).limit(page_size))).all()
        return rows, total

    async def active_keywords(self) -> list[Keyword]:
        return list((await self.db.execute(select(Keyword).where(Keyword.is_active.is_(True)))).scalars().all())

    async def replace_matches(self, document: AgendaItem, spans: list[tuple[UUID, int, int, str]]) -> None:
        await self.db.execute(delete(KeywordMatch).where(KeywordMatch.agenda_item_id == document.id))
        self.db.add_all([KeywordMatch(agenda_item_id=document.id, keyword_id=k, start_position=s, end_position=e, matched_text=t) for k, s, e, t in spans])
        await self.db.flush()
