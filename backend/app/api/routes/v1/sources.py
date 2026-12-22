"""Municipal scrape source endpoints."""

from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.api.deps import DBSession
from app.db.models.enums import ScrapeStatus
from app.schemas.base import BaseSchema
from app.schemas.keyword import KeywordList
from app.schemas.source import ScrapeSourceCreate, ScrapeSourceList, ScrapeSourceRead, ScrapeSourceUpdate
from app.services.source import ScrapeSourceService

router = APIRouter()


class ScrapeRunRead(BaseSchema):
    id: UUID
    source_id: UUID
    status: ScrapeStatus
    started_at: object | None = None
    finished_at: object | None = None
    items_found: int
    items_created: int
    items_updated: int
    items_skipped: int
    error_message: str | None = None


class ScrapeRunList(BaseSchema):
    items: list[ScrapeRunRead]
    total: int


@router.get("", response_model=ScrapeSourceList)
async def list_sources(db: DBSession, skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500)) -> ScrapeSourceList:
    items, total = await ScrapeSourceService(db).list(skip, limit)
    return ScrapeSourceList(items=[ScrapeSourceRead.model_validate(i) for i in items], total=total)


@router.post("", response_model=ScrapeSourceRead, status_code=status.HTTP_201_CREATED)
async def create_source(payload: ScrapeSourceCreate, db: DBSession) -> ScrapeSourceRead:
    return ScrapeSourceRead.model_validate(await ScrapeSourceService(db).create(payload))


@router.get("/{source_id}", response_model=ScrapeSourceRead)
async def get_source(source_id: UUID, db: DBSession) -> ScrapeSourceRead:
    return ScrapeSourceRead.model_validate(await ScrapeSourceService(db).get(source_id))


@router.patch("/{source_id}", response_model=ScrapeSourceRead)
async def update_source(source_id: UUID, payload: ScrapeSourceUpdate, db: DBSession) -> ScrapeSourceRead:
    return ScrapeSourceRead.model_validate(await ScrapeSourceService(db).update(source_id, payload))


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source(source_id: UUID, db: DBSession) -> Response:
    await ScrapeSourceService(db).delete(source_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{source_id}/activate", response_model=ScrapeSourceRead)
async def activate_source(source_id: UUID, db: DBSession) -> ScrapeSourceRead:
    return ScrapeSourceRead.model_validate(await ScrapeSourceService(db).set_active(source_id, True))


@router.post("/{source_id}/deactivate", response_model=ScrapeSourceRead)
async def deactivate_source(source_id: UUID, db: DBSession) -> ScrapeSourceRead:
    return ScrapeSourceRead.model_validate(await ScrapeSourceService(db).set_active(source_id, False))


@router.post("/{source_id}/scrape", response_model=ScrapeRunRead, status_code=status.HTTP_202_ACCEPTED)
async def trigger_scrape(source_id: UUID, db: DBSession) -> ScrapeRunRead:
    return ScrapeRunRead.model_validate(await ScrapeSourceService(db).trigger_scrape(source_id))


@router.get("/{source_id}/scrape-runs", response_model=ScrapeRunList)
async def list_scrape_runs(source_id: UUID, db: DBSession, skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500)) -> ScrapeRunList:
    items, total = await ScrapeSourceService(db).runs(source_id, skip, limit)
    return ScrapeRunList(items=[ScrapeRunRead.model_validate(i) for i in items], total=total)
