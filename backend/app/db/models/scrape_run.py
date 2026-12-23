# app/models/scrape_run.py
from datetime import datetime
import uuid

from sqlmodel import Field

from app.db.base import TimestampMixin
from app.db.models.enums import ScrapeStatus

class ScrapeRun(TimestampMixin, table=True):
    __tablename__ = "scrape_runs"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    source_key: str = Field(index=True)

    status: ScrapeStatus = Field(
        default=ScrapeStatus.PENDING,
        index=True
    )

    started_at: datetime | None = None
    finished_at: datetime | None = None

    items_found: int = Field(default=0)
    items_created: int = Field(default=0)
    items_updated: int = Field(default=0)
    items_skipped: int = Field(default=0)

    error_message: str | None = None
