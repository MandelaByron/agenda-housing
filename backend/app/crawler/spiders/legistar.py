"""Scrapy spider for Legistar meeting calendars."""

from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urlparse

import scrapy
import structlog

from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_html_content, extract_pdf_content
from app.crawler.items import CrawlerItem
from app.crawler.utils import find_keyword_matches, parse_meeting_date

log = structlog.get_logger()


class LegistarSpider(scrapy.Spider):
    name = "legistar"

    start_urls = [
        "https://alameda.legistar.com/Calendar.aspx",
        "https://hayward.legistar.com/Calendar.aspx",
        "https://cupertino.legistar.com/Calendar.aspx",
        "https://ci-ssf-ca.legistar.com/Calendar.aspx",
        "https://oakland.legistar.com/Calendar.aspx",
        "https://mountainview.legistar.com/Calendar.aspx",
        "https://sanjose.legistar.com/Calendar.aspx",
        "https://sanleandro.legistar.com/Calendar.aspx",
        "https://santaclara.legistar.com/Calendar.aspx",
        "https://sfgov.legistar.com/Calendar.aspx",
        "https://sunnyvaleca.legistar.com/Calendar.aspx",
        "https://contra-costa.legistar.com/Calendar.aspx",
        "https://sanmateocounty.legistar.com/Calendar.aspx",
        "https://dublin.legistar.com/Calendar.aspx",
        "https://hercules.legistar.com/Calendar.aspx",
        "https://sanpablo.legistar.com/Calendar.aspx",
    ]

    custom_settings = {
        "FEEDS": {
            scrapy_data_folder() / "legistar.json": {
                "format": "json",
                "indent": 2,
                "overwrite": True,
            }
        },
        "LOG_FILE": scrapy_logs_folder() / "legistar.log",
        "LOG_LEVEL": "INFO",
    }

    def parse(self, response):
        table = response.css("table#ctl00_ContentPlaceHolder1_gridUpcomingMeetings_ctl00")
        if not table:
            table = response.css("table#ctl00_ContentPlaceHolder1_gridCalendar_ctl00")
        if not table:
            self.logger.warning("No Legistar meeting table found: %s", response.url)
            return

        city = self._city_from_url(response.url)
        source_key = self._source_key(response.url)
        rows = table.css("tbody > tr") or table.css("tr")
        for row in rows:
            title = (row.css('a[id$="hypBody"]::text').get() or "").strip()
            date_text = (row.css("td.rgSorted::text").get() or "").strip()
            agenda_href = row.xpath('.//a[contains(@id, "Agenda")]/@href').get()
            if not agenda_href:
                continue
            meeting_date = parse_meeting_date(date_text)
            if meeting_date and meeting_date.year != datetime.now().year:
                continue
            yield scrapy.Request(
                response.urljoin(agenda_href),
                callback=self.parse_agenda,
                meta={
                    "source_key": source_key,
                    "city": city,
                    "meeting_title": title or "Legistar meeting agenda",
                    "meeting_date": meeting_date,
                },
            )

    @staticmethod
    def _city_from_url(url: str) -> str:
        host = (urlparse(url).hostname or "").split(".")[0]
        host = re.sub(r"-ca$|ca$", "", host, flags=re.IGNORECASE)
        return re.sub(r"[-_]", " ", host).title()

    @staticmethod
    def _source_key(url: str) -> str:
        host = (urlparse(url).hostname or "legistar").split(".")[0]
        return f"legistar-{re.sub(r'[^a-z0-9]+', '-', host.lower()).strip('-')}"

    def parse_agenda(self, response):
        content_type = response.headers.get("Content-Type", b"").decode("latin-1").lower()
        try:
            is_pdf = "pdf" in content_type or response.url.lower().split("?", 1)[0].endswith(".pdf")
            if is_pdf:
                text, markdown = extract_pdf_content(response.body)
                document_type = "pdf"
            else:
                text, markdown = extract_html_content(response.text)
                document_type = "html"
        except Exception:
            log.exception("legistar_agenda_extraction_failed", url=response.url)
            return

        matched_keywords = find_keyword_matches(text)
        if not matched_keywords:
            return

        yield CrawlerItem(
            source_key=response.meta["source_key"],
            city=response.meta["city"],
            meeting_title=response.meta["meeting_title"],
            meeting_date=response.meta.get("meeting_date"),
            document_url=response.url,
            document_type=document_type,
            text=text,
            content_markdown=markdown,
            matched_keywords=matched_keywords,
        )
