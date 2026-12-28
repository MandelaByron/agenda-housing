"""Scrapy spider for Newark City Council agenda documents."""

from __future__ import annotations

from datetime import datetime

import scrapy
import structlog

from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_html_content, extract_pdf_content
from app.crawler.items import CrawlerItem
from app.crawler.utils import find_keyword_matches, parse_meeting_date

log = structlog.get_logger()


class NewarkSpider(scrapy.Spider):
    name = "newark"
    agenda_url = "https://public.destinyhosted.com/agenda_publish.cfm"

    custom_settings = {
        "FEEDS": {
            scrapy_data_folder() / "newark.json": {
                "format": "json", "indent": 2, "overwrite": True,
            }
        },
        "LOG_FILE": scrapy_logs_folder() / "newark.log",
        "LOG_LEVEL": "INFO",
    }

    async def start(self):
        year = datetime.now().year
        for month in range(1, 13):
            url = (
                f"{self.agenda_url}?mt=ALL&get_month={month}&get_year={year}"
                "&downloadFile=&id=63927&loc=&term=N"
            )
            yield scrapy.Request(url, callback=self.parse_listing)

    def parse_listing(self, response):
        rows = response.xpath('//tbody[contains(@class,"nowrap") and contains(@class,"smallText")]/tr')
        for row in rows:
            agenda_href = row.xpath(".//td[1]/a/@href").get()
            if not agenda_href:
                continue
            title = " ".join((row.xpath(".//td[2]//text()").get() or "").split())
            date_text = " ".join((row.xpath(".//td[1]/a//text()").get() or "").split())
            yield scrapy.Request(
                response.urljoin(agenda_href),
                callback=self.parse_document,
                meta={"meeting_title": title or "Newark meeting agenda", "meeting_date": parse_meeting_date(date_text)},
            )

    def parse_document(self, response):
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
            log.exception("newark_agenda_extraction_failed", url=response.url)
            return

        matched_keywords = find_keyword_matches(text)
        if not matched_keywords:
            return
        yield CrawlerItem(
            source_key="newark-city-council",
            city="Newark",
            meeting_title=response.meta["meeting_title"],
            meeting_date=response.meta.get("meeting_date"),
            document_url=response.url,
            document_type=document_type,
            text=text,
            content_markdown=markdown,
            matched_keywords=matched_keywords,
        )
