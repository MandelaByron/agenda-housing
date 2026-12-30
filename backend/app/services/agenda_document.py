"""Agenda document query and rematching service."""

import re
from typing import Any
from uuid import UUID

from app.core.exceptions import NotFoundError
from app.repositories.agenda_document import AgendaDocumentRepository
from app.schemas.agenda_document import AgendaDocumentUpdate


class AgendaDocumentService:
    def __init__(self, db: Any) -> None:
        self.db = db
        self.repo = AgendaDocumentRepository(db)

    async def list_documents(self, **filters):
        return await self.repo.list_documents(**filters)

    async def get(self, document_id: UUID):
        document = await self.repo.get(document_id)
        if document is None:
            raise NotFoundError("Agenda document not found")
        return document

    async def update(self, document_id: UUID, data: AgendaDocumentUpdate):
        document = await self.get(document_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(document, field, value)
        await self.db.flush()
        return document

    async def delete(self, document_id: UUID) -> None:
        await self.repo.delete(await self.get(document_id))

    async def matches(self, document_id: UUID, keyword_id: UUID | None, page: int, page_size: int):
        await self.get(document_id)
        return await self.repo.matches(document_id, keyword_id, page, page_size)

    async def rematch(self, document_id: UUID) -> int:
        document = await self.get(document_id)
        spans = []
        for keyword in await self.repo.active_keywords():
            flags = 0 if keyword.case_sensitive else re.IGNORECASE
            boundary = r"\b" if keyword.whole_word else ""
            for match in re.finditer(boundary + re.escape(keyword.phrase) + boundary, document.extracted_text, flags):
                spans.append((keyword.id, match.start(), match.end(), match.group(0)))
        await self.repo.replace_matches(document, spans)
        return len(spans)
