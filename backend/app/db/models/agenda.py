

from datetime import datetime
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UniqueConstraint, Column, DateTime
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlmodel import Field, Relationship

from app.db.base import TimestampMixin

if TYPE_CHECKING:
    from app.db.models.source import ScrapeSource
    from app.db.models.word_match import KeywordMatch

class AgendaItem(TimestampMixin, table=True):
    __tablename__ = "agenda_items"

    __table_args__ = (
        UniqueConstraint(
            "source_id",
            "source_url",
            name="uq_agenda_source_url"
        ),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        sa_column=Column(PG_UUID(as_uuid=True), primary_key=True),
    )

    source_id: uuid.UUID = Field(
        foreign_key="scrape_sources.id",
        ondelete="CASCADE",
        index=True
    )

    title: str = Field(index=True)

    description: str | None = None

    source_url: str

    meeting_date: datetime | None = Field(
        default=None,
        index=True
    )

    published_at: datetime | None = None

    extracted_text: str

    content_hash: str = Field(index=True)


    first_seen_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    last_seen_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=True))
    # Relationships
    source: "ScrapeSource" = Relationship(
        back_populates="agenda_items"
    )

    keyword_matches: list["KeywordMatch"] = Relationship(
        back_populates="agenda_item",
        cascade_delete=True
    )