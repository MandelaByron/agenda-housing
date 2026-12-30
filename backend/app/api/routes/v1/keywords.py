"""Keyword management endpoints."""

from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.api.deps import DBSession
from app.schemas.keyword import KeywordBulkCreate, KeywordBulkResult, KeywordCreate, KeywordList, KeywordRead, KeywordUpdate
from app.services.keyword import KeywordService

router = APIRouter()


@router.get("", response_model=KeywordList)
async def list_keywords(db: DBSession, skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500)) -> KeywordList:
    items, total = await KeywordService(db).list_keywords(skip, limit)
    return KeywordList(items=[KeywordRead.model_validate(item) for item in items], total=total)


@router.post("", response_model=KeywordRead, status_code=status.HTTP_201_CREATED)
async def create_keyword(payload: KeywordCreate, db: DBSession) -> KeywordRead:
    return KeywordRead.model_validate(await KeywordService(db).create(payload))


@router.get("/{keyword_id}", response_model=KeywordRead)
async def get_keyword(keyword_id: UUID, db: DBSession) -> KeywordRead:
    return KeywordRead.model_validate(await KeywordService(db).get(keyword_id))


@router.patch("/{keyword_id}", response_model=KeywordRead)
async def update_keyword(keyword_id: UUID, payload: KeywordUpdate, db: DBSession) -> KeywordRead:
    return KeywordRead.model_validate(await KeywordService(db).update(keyword_id, payload))


@router.delete("/{keyword_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_keyword(keyword_id: UUID, db: DBSession) -> Response:
    await KeywordService(db).delete(keyword_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/bulk", response_model=KeywordBulkResult, status_code=status.HTTP_201_CREATED)
async def bulk_create_keywords(payload: KeywordBulkCreate, db: DBSession) -> KeywordBulkResult:
    items, skipped = await KeywordService(db).bulk_create(payload.keywords)
    return KeywordBulkResult(created=len(items), skipped=skipped, items=[KeywordRead.model_validate(item) for item in items])
