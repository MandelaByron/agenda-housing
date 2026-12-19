# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

from datetime import date

from pydantic import BaseModel, Field, field_validator


class CrawlerItem(BaseModel):
    city: str
    title: str
    url: str
    scheduled_date: date | None = None
    
    agenda_items: list[str] = Field(default_factory=list)

    @field_validator("city", "title")
    @classmethod
    def clean(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("agenda_items")
    @classmethod
    def drop_empty(cls, v: list[str]) -> list[str]:
        return [" ".join(a.split()) for a in v if a and a.strip()]