

from typing import TYPE_CHECKING
from datetime import datetime
import uuid

from sqlalchemy import Column, JSON
from sqlmodel import Field, Relationship


from app.db.base import TimestampMixin
from app.db.models.enums import SourceType

if TYPE_CHECKING:
    from app.db.models.agenda import AgendaItem
    from app.db.models.scrape_run import ScrapeRun

class ScrapeSource(TimestampMixin, table=True):
    __tablename__ = "scrape_sources"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    name: str = Field(index=True)
    url: str = Field(unique=True)

    source_type: SourceType = Field(
        default=SourceType.HTML
    )

    scraper_key: str = Field(
        default="generic",
        description="Identifies the scraper implementation"
    )

    scraping_frequency: str = Field(default="daily")
    is_active: bool = Field(default=True, index=True)

    last_scraped_at: datetime | None = None

    # Relationships
    agenda_items: list["AgendaItem"] = Relationship(
        back_populates="source"
    )

    scrape_runs: list["ScrapeRun"] = Relationship(
        back_populates="source"
    )
