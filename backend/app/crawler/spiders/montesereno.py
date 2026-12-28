"""Scrapy spider for Monte Sereno CivicWeb agenda documents."""

from __future__ import annotations

import re
from datetime import date

import scrapy
import structlog

from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_html_content, extract_pdf_content
from app.crawler.items import CrawlerItem
from app.crawler.utils import find_keyword_matches, parse_meeting_date

log = structlog.get_logger()


class MonteSerenoSpider(scrapy.Spider):
    name = "montesereno"
    start_urls = ["https://montesereno.civicweb.net/filepro/documents/1021/"]

    custom_settings = {
        "FEEDS": {scrapy_data_folder() / "montesereno.json": {"format": "json", "indent": 2, "overwrite": True}},
        "LOG_FILE": scrapy_logs_folder() / "montesereno.log",
        "LOG_LEVEL": "INFO",
    }

    def parse(self, response):
        year_links = {}
        for link in response.css("a.folder-link"):
            label = (link.xpath("normalize-space(.)").get() or "").strip()
            href = link.attrib.get("href")
            if label.isdigit() and len(label) == 4 and href:
                year_links[int(label)] = href

        available_years = [year for year in year_links if year <= date.today().year]
        if not available_years:
            log.error("montesereno_year_folders_missing", url=response.url)
            return
        yield response.follow(year_links[max(available_years)], callback=self.parse_year)

    def parse_year(self, response):
        for row in response.xpath('//li[contains(@class,"k-item")]'):
            link = row.xpath('.//a[contains(@class,"document-link")]')
            title = " ".join((link.xpath("normalize-space(.)").get() or "").split())
            href = link.attrib.get("href")
            if not href:
                continue
            title_parts = title.split("-")
            meeting_date = parse_meeting_date(title_parts[1].strip()) if len(title_parts) > 1 else None
            yield scrapy.Request(response.urljoin(href), callback=self.parse_agenda,
                                 meta={"meeting_title": title or "Monte Sereno meeting agenda", "meeting_date": meeting_date})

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
            log.exception("montesereno_agenda_extraction_failed", url=response.url)
            return

        matched_keywords = find_keyword_matches(text)
        if not matched_keywords:
            return
        yield CrawlerItem(
            source_key="monte-sereno-civicweb", city="Monte Sereno",
            meeting_title=response.meta["meeting_title"], meeting_date=response.meta.get("meeting_date"),
            document_url=response.url, document_type=document_type, text=text,
            content_markdown=markdown, matched_keywords=matched_keywords,
        )
