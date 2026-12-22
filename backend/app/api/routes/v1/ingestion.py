"""Crawler ingestion endpoints."""

from uuid import UUID

from fastapi import APIRouter

from app.api.deps import DBSession
from app.schemas.ingestion import (
    AgendaDocumentBulkIngestRequest,
    AgendaDocumentIngestRequest,
    BulkIngestionResult,
    IngestionResult,
    ScrapeRunCompletionRequest,
    ScrapeRunFailureRequest,
    ScrapeRunResult,
)
from app.services.ingestion import IngestionService

router = APIRouter()


@router.post("/agenda-documents", response_model=IngestionResult)
async def ingest_document(payload: AgendaDocumentIngestRequest, db: DBSession) -> IngestionResult:
    outcome, item_id = await IngestionService(db).ingest(payload.source_key, payload, payload.scrape_run_id)
    return IngestionResult(agenda_item_id=item_id, outcome=outcome)


@router.post("/agenda-documents/bulk", response_model=BulkIngestionResult)
async def ingest_documents(payload: AgendaDocumentBulkIngestRequest, db: DBSession) -> BulkIngestionResult:
    service = IngestionService(db)
    results = []
    counts = {"created": 0, "updated": 0, "unchanged": 0}
    for document in payload.documents:
        outcome, item_id = await service.ingest(payload.source_key, document, payload.scrape_run_id)
        counts[outcome] += 1
        results.append(IngestionResult(agenda_item_id=item_id, outcome=outcome))
    return BulkIngestionResult(source_key=payload.source_key, items_found=len(results), items_created=counts["created"], items_updated=counts["updated"], items_skipped=counts["unchanged"], results=results)


@router.post("/scrape-runs/{id}/complete", response_model=ScrapeRunResult)
async def complete_scrape_run(id: UUID, payload: ScrapeRunCompletionRequest, db: DBSession) -> ScrapeRunResult:
    run = await IngestionService(db).complete(id, payload.model_dump())
    return ScrapeRunResult(id=run.id, status=run.status.value, finished_at=run.finished_at)


@router.post("/scrape-runs/{id}/fail", response_model=ScrapeRunResult)
async def fail_scrape_run(id: UUID, payload: ScrapeRunFailureRequest, db: DBSession) -> ScrapeRunResult:
    run = await IngestionService(db).fail(id, payload.error_message)
    return ScrapeRunResult(id=run.id, status=run.status.value, finished_at=run.finished_at)
