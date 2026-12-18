# app/models/keyword_match.py

import uuid

from typing import TYPE_CHECKING

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, Relationship

from app.db.base import TimestampMixin

if TYPE_CHECKING:
    from app.db.models.agenda import AgendaItem
    from app.db.models.keyword import Keyword

class KeywordMatch(TimestampMixin, table=True):
    __tablename__ = "keyword_matches"

    __table_args__ = (
        UniqueConstraint(
            "agenda_item_id",
            "keyword_id",
            "start_position",
            "end_position",
            name="uq_keyword_match_position"
        ),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    agenda_item_id: uuid.UUID = Field(
        foreign_key="agenda_items.id",
        ondelete="CASCADE",
        index=True
    )

    keyword_id: uuid.UUID = Field(
        foreign_key="keywords.id",
        ondelete="CASCADE",
        index=True
    )

    start_position: int
    end_position: int

    matched_text: str

    agenda_item: "AgendaItem" = Relationship(
        back_populates="keyword_matches"
    )

    keyword: "Keyword" = Relationship(
        back_populates="matches"
    )