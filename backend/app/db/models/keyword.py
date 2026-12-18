
from typing import TYPE_CHECKING

import uuid

from sqlmodel import Field, Relationship

from app.db.base import TimestampMixin


if TYPE_CHECKING:
    from app.db.models.word_match import KeywordMatch

class Keyword(TimestampMixin, table=True):
    __tablename__ = "keywords"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    phrase: str = Field(index=True)

    # Normalized representation for matching
    normalized_phrase: str = Field(index=True)


    is_active: bool = Field(default=True, index=True)

    case_sensitive: bool = Field(default=False)

    whole_word: bool = Field(default=True)

    matches: list["KeywordMatch"] = Relationship(
        back_populates="keyword"
    )