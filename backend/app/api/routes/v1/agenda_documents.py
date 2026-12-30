"""Agenda document query and management endpoints."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.api.deps import DBSession
from app.schemas.agenda_document import (
    AgendaDocumentList,
    AgendaDocumentListItem,
    AgendaDocumentRead,
    AgendaDocumentUpdate,
    KeywordMatchList,
    KeywordMatchRead,
    RematchResult,
)
from app.services.agenda_document import AgendaDocumentService

router = APIRouter()


@router.get("", response_model=AgendaDocumentList)
async def list_documents(
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    source_key: str | None = None,
    meeting_date_from: date | None = None,
    meeting_date_to: date | None = None,
) -> AgendaDocumentList:
    items, total = await AgendaDocumentService(db).list_documents(page=page, page_size=page_size, search=search, source_key=source_key, meeting_date_from=meeting_date_from, meeting_date_to=meeting_date_to)
    return AgendaDocumentList(items=[AgendaDocumentListItem.model_validate(item) for item in items], total=total, page=page, page_size=page_size)


@router.get("/{document_id}", response_model=AgendaDocumentRead)
async def get_document(document_id: UUID, db: DBSession) -> AgendaDocumentRead:
    return AgendaDocumentRead.model_validate(await AgendaDocumentService(db).get(document_id))


@router.patch("/{document_id}", response_model=AgendaDocumentRead)
async def update_document(document_id: UUID, payload: AgendaDocumentUpdate, db: DBSession) -> AgendaDocumentRead:
    return AgendaDocumentRead.model_validate(await AgendaDocumentService(db).update(document_id, payload))


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: UUID, db: DBSession) -> Response:
    await AgendaDocumentService(db).delete(document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{document_id}/matches", response_model=KeywordMatchList)
async def list_matches(document_id: UUID, db: DBSession, keyword_id: UUID | None = None, page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200)) -> KeywordMatchList:
    rows, total = await AgendaDocumentService(db).matches(document_id, keyword_id, page, page_size)
    items = [KeywordMatchRead(id=match.id, agenda_item_id=match.agenda_item_id, keyword_id=match.keyword_id, keyword=phrase, start_position=match.start_position, end_position=match.end_position, matched_text=match.matched_text) for match, phrase in rows]
    return KeywordMatchList(items=items, total=total, page=page, page_size=page_size)


@router.post("/{document_id}/rematch", response_model=RematchResult)
async def rematch_document(document_id: UUID, db: DBSession) -> RematchResult:
    count = await AgendaDocumentService(db).rematch(document_id)
    return RematchResult(agenda_document_id=document_id, match_count=count)
