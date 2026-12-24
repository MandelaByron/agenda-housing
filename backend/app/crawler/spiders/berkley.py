"""Scrapy spider for Berkeley City Council agendas."""

from __future__ import annotations

from datetime import datetime

import scrapy
import structlog

from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_html_content, extract_pdf_content
from app.crawler.items import CrawlerItem
from app.crawler.utils import find_keyword_matches, parse_meeting_date

log = structlog.get_logger()


class BerkeleySpider(scrapy.Spider):
    name = "berkeley"
    start_urls = ["https://berkeleyca.gov/your-government/city-council/city-council-agendas"]

    custom_settings = {
        "FEEDS": {
            scrapy_data_folder() / "berkeley.json": {
                "format": "json",
                "indent": 2,
                "overwrite": True,
            }
        },
        "LOG_FILE": scrapy_logs_folder() / "berkeley.log",
        "LOG_LEVEL": "INFO",
    }

    def parse(self, response):
        rows = response.xpath('//table[contains(@class,"hover") and contains(@class,"stack")]/tbody/tr')
        for row in rows:
            date_value = row.xpath('.//td[contains(@class,"views-field-field-daterange")]//time/@datetime').get()
            meeting_date = parse_meeting_date(date_value)
            if meeting_date and meeting_date.year != datetime.now().year:
                continue
            agenda_href = row.xpath('.//td[contains(@class,"views-field-field-agenda")]/a/@href').get()
            if not agenda_href:
                continue
            title = (row.xpath('.//td[contains(@class,"views-field-title")]//a//text()').get() or "").strip()
            yield scrapy.Request(
                response.urljoin(agenda_href),
                callback=self.parse_agenda,
                meta={
                    "meeting_title": title or "Berkeley City Council agenda",
                    "meeting_date": meeting_date,
                },
            )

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
            log.exception("berkeley_agenda_extraction_failed", url=response.url)
            return

        matched_keywords = find_keyword_matches(text)
        if not matched_keywords:
            return

        yield CrawlerItem(
            source_key="berkeley-city-council",
            city="Berkeley",
            meeting_title=response.meta["meeting_title"],
            meeting_date=response.meta.get("meeting_date"),
            document_url=response.url,
            document_type=document_type,
            text=text,
            content_markdown=markdown,
            matched_keywords=matched_keywords,
        )
