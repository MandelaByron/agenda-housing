"""Scrapy spider for Colma City Council agendas."""

from __future__ import annotations

import re

import scrapy
import structlog

from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_html_content, extract_pdf_content
from app.crawler.items import CrawlerItem
from app.crawler.utils import find_keyword_matches, parse_meeting_date

log = structlog.get_logger()


class ColmaSpider(scrapy.Spider):
    name = "colma"
    allowed_domains = ["colma.ca.gov"]
    start_urls = ["https://www.colma.ca.gov/city-council-meetings/"]

    custom_settings = {
        "FEEDS": {
            scrapy_data_folder() / "colma.json": {
                "format": "json",
                "indent": 2,
                "overwrite": True,
            }
        },
        "LOG_FILE": scrapy_logs_folder() / "colma.log",
        "LOG_LEVEL": "INFO",
    }

    def parse(self, response):
        for row in response.xpath("//tr")[:11]:
            for link in row.xpath('.//a[@href and not(contains(translate(@href,"CANCELLED","cancelled"),"cancelled"))]')[:1]:
                meeting_url = response.urljoin(link.attrib["href"])
                title = " ".join((link.xpath("string(.)").get() or "").split())
                yield scrapy.Request(meeting_url, callback=self.parse_meeting, meta={"title": title})

    def parse_meeting(self, response):
        heading = " ".join((response.xpath('//h1[contains(@class,"entry-title")]//text()').get() or "").split())
        title = response.meta.get("title") or heading or "Colma City Council meeting"
        date_match = re.search(r"\b[A-Z][a-z]+\s+\d{1,2},\s+\d{4}\b", heading)
        meeting_date = parse_meeting_date(date_match.group(0)) if date_match else None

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
            log.exception("colma_agenda_extraction_failed", url=response.url)
            return

        matched_keywords = find_keyword_matches(text)
        if not matched_keywords:
            return

        yield CrawlerItem(
            source_key="colma-city-council",
            city="Colma",
            meeting_title=title,
            meeting_date=meeting_date,
            document_url=response.url,
            document_type=document_type,
            text=text,
            content_markdown=markdown,
            matched_keywords=matched_keywords,
        )
