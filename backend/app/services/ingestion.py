"""Business logic for scraped agenda ingestion."""

import hashlib
import re
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.core.exceptions import NotFoundError, ValidationError
from app.db.models.agenda import AgendaItem
from app.db.models.enums import ScrapeStatus, SourceType
from app.repositories.ingestion import IngestionRepository
from app.schemas.ingestion import IngestionDocument


class IngestionService:
    def __init__(self, db: Any) -> None:
        self.repo = IngestionRepository(db)

    async def _context(self, source_key: str, run_id: UUID | None):
        source = await self.repo.source_by_key(source_key)
        if source is None:
            raise NotFoundError(f"Scrape source '{source_key}' not found")
        run = None
        if run_id is not None:
            run = await self.repo.run(run_id)
            if run is None or run.source_id != source.id:
                raise NotFoundError("Scrape run not found for this source")
        return source, run

    async def ingest(self, source_key: str, doc: IngestionDocument, run_id: UUID | None = None) -> tuple[str, UUID]:
        source, run = await self._context(source_key, run_id)
        digest = hashlib.sha256(doc.text.encode("utf-8")).hexdigest()
        item = await self.repo.document(source.id, doc.document_url)
        outcome = "created"
        if item is None:
            item = AgendaItem(source_id=source.id, title=doc.meeting_title, source_url=doc.document_url, meeting_date=doc.meeting_date, extracted_text=doc.text, content_markdown=doc.content_markdown, content_hash=digest, last_seen_at=datetime.now(UTC))
        else:
            outcome = "unchanged" if item.content_hash == digest else "updated"
            item.title, item.meeting_date = doc.meeting_title, doc.meeting_date
            item.extracted_text, item.content_markdown = doc.text, doc.content_markdown
            item.content_hash, item.last_seen_at = digest, datetime.now(UTC)
        if outcome != "unchanged":
            self.repo.db.add(item)
            keywords = await self.repo.active_keywords()
            spans: list[tuple[UUID, int, int, str]] = []
            for keyword in keywords:
                phrase = keyword.phrase
                flags = 0 if keyword.case_sensitive else re.IGNORECASE
                boundary = r"\b" if keyword.whole_word else ""
                for match in re.finditer(boundary + re.escape(phrase) + boundary, doc.text, flags):
                    spans.append((keyword.id, match.start(), match.end(), match.group(0)))
            await self.repo.save_document(item, keywords, spans)
        if run is not None:
            run.items_found += 1
            if outcome == "created": run.items_created += 1
            elif outcome == "updated": run.items_updated += 1
            else: run.items_skipped += 1
        return outcome, item.id

    async def complete(self, run_id: UUID, stats: dict[str, int]):
        run = await self.repo.run(run_id)
        if run is None: raise NotFoundError("Scrape run not found")
        run.status, run.finished_at = ScrapeStatus.SUCCESS, datetime.now(UTC)
        for field, value in stats.items(): setattr(run, field, value)
        await self.repo.save_run(run)
        source = await self.repo.db.get(__import__("app.db.models.source", fromlist=["ScrapeSource"]).ScrapeSource, run.source_id)
        if source is not None: source.last_scraped_at = run.finished_at
        return run

    async def fail(self, run_id: UUID, error_message: str):
        run = await self.repo.run(run_id)
        if run is None: raise NotFoundError("Scrape run not found")
        run.status, run.finished_at, run.error_message = ScrapeStatus.FAILED, datetime.now(UTC), error_message
        await self.repo.save_run(run)
        return run
