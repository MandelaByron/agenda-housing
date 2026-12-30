"""Scrapy spider for CivicClerk meeting agendas."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from urllib.parse import urlencode, urlparse

import scrapy
import structlog

from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_pdf_content
from app.crawler.items import CrawlerItem
from app.crawler.utils import find_keyword_matches, parse_meeting_date

log = structlog.get_logger()


class CivicClerkSpider(scrapy.Spider):
    name = "civic_clerk"

    base_urls = [
        "https://losaltoshillsca.api.civicclerk.com/v1/Events/",
        "https://dalycityca.api.civicclerk.com/v1/Events/",
        "https://pleasantonca.api.civicclerk.com/v1/Events/",
        "https://milpitasca.api.civicclerk.com/v1/Events/",
        "https://morganhillca.api.civicclerk.com/v1/Events/",

        #new
        "https://elcerritoca.api.civicclerk.com/v1/Events/",
        "https://claytonca.api.civicclerk.com/v1/Events/",
        "https://brisbaneca.api.civicclerk.com/v1/Events/",
        "https://losaltosca.api.civicclerk.com/v1/Events/",
        "https://pinoleca.api.civicclerk.com/v1/Events/",
        "https://pittsburgca.api.civicclerk.com/v1/Events/",
        "https://sanramonca.api.civicclerk.com/v1/Events/"
    ]

    custom_settings = {
        "FEEDS": {
            scrapy_data_folder() / "civic-clerk.json": {
                "format": "json",
                "indent": 2,
                "overwrite": True,
            }
        },
        "LOG_FILE": scrapy_logs_folder() / "civic-clerk.log",
        "LOG_LEVEL": "INFO",
    }

    async def start(self):
        start_date = datetime.now().replace(day=1)
        next_month = start_date.replace(day=28) + timedelta(days=4)
        end_date = next_month.replace(day=1) - timedelta(seconds=1)
        start_str = start_date.strftime("%Y-%m-%dT00:00:00.000Z")
        end_str = end_date.strftime("%Y-%m-%dT23:59:59.000Z")
        params = {
            "$filter": f"categoryId in (26) and startDateTime ge {start_str} and startDateTime le {end_str}",
            "$orderby": "startDateTime desc, eventName desc",
        }
        for base_url in self.base_urls:
            yield scrapy.Request(
                url=f"{base_url}?{urlencode(params)}",
                callback=self.parse,
                meta={},
            )

    @staticmethod
    def _source_key(city: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", city.split(",")[0].lower()).strip("-")
        return f"civic-clerk-{slug}"

    @staticmethod
    def _city_from_url(url: str) -> str:
        """Fallback city label from the CivicClerk API host."""
        subdomain = (urlparse(url).hostname or "").split(".")[0]
        city_name = re.sub(r"ca$", "", subdomain, flags=re.IGNORECASE)
        city_name = re.sub(r"[-_]", " ", city_name).title()
        return f"{city_name}, CA" if city_name else "Unknown"

    def parse(self, response):
        data = response.json()
        for event in data.get("value", []):
            location = event.get("eventLocation") or {}
            city_name = (location.get("city") or "").strip()
            state = (location.get("state") or "").strip()
            if not city_name:
                city = self._city_from_url(response.url)
                log.warning("civic_clerk_city_fallback_to_url", event_id=event.get("id"), city=city)
            else:
                city = f"{city_name}, {state}" if state else city_name
            published_files = event.get("publishedFiles") or []
            agenda_file = next(
                (file for file in published_files if file.get("type", "").casefold() == "agenda"),
                None,
            )
            if not agenda_file or not agenda_file.get("fileId"):
                continue

            event_date = parse_meeting_date(event.get("eventDate") or event.get("startDateTime"))
            file_url = (
                f"{response.url.split('/v1/')[0]}"
                f"/v1/Meetings/GetMeetingFileStream(fileId={agenda_file['fileId']},plainText=false)"
            )
            yield scrapy.Request(
                file_url,
                callback=self.parse_agenda_pdf,
                meta={
                    "city": city,
                    "source_key": self._source_key(city),
                    "meeting_title": event.get("eventName") or "CivicClerk meeting",
                    "meeting_date": event_date,
                },
            )

        next_link = data.get("@odata.nextLink")
        if next_link:
            yield scrapy.Request(next_link, callback=self.parse)

    def parse_agenda_pdf(self, response):
        try:
            text, markdown = extract_pdf_content(response.body)
        except Exception:
            log.exception("civic_clerk_pdf_extraction_failed", url=response.url)
            return

        matched_keywords = find_keyword_matches(text)
        if not matched_keywords:
            return

        # Keep complete extracted text; the backend recalculates keyword matches.
        yield CrawlerItem(
            source_key=response.meta["source_key"],
            city=response.meta["city"],
            meeting_title=response.meta["meeting_title"],
            meeting_date=response.meta.get("meeting_date"),
            document_url=response.url,
            document_type="pdf",
            text=text,
            content_markdown=markdown,
            matched_keywords=matched_keywords,
        )
