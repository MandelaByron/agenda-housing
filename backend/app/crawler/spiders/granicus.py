"""Scrapy spider for Granicus agenda feeds."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import urlparse

import scrapy
import structlog

from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_html_content, extract_pdf_content
from app.crawler.items import CrawlerItem
from app.crawler.utils import find_keyword_matches, parse_meeting_date

log = structlog.get_logger()


class GranicusSpider(scrapy.Spider):
    name = "granicus"

    start_urls = [
        "https://dublin.granicus.com/ViewPublisherRSS.php?view_id=1&mode=agendas",
        "https://cityofepa.granicus.com/ViewPublisherRSS.php?view_id=1&mode=agendas",
        "https://belmont-ca.granicus.com/ViewPublisherRSS.php?view_id=1&mode=agendas",
        "https://burlingameca.granicus.com/ViewPublisherRSS.php?view_id=3&mode=agendas",
        "https://livermore.granicus.com/ViewPublisherRSS.php?view_id=1&mode=agendas",
        "https://halfmoonbay.granicus.com/ViewPublisherRSS.php?view_id=1&mode=agendas",

        #NEW
        "https://lafayette.granicus.com/ViewPublisherRSS.php?view_id=3&mode=agendas",
        "https://oakley.granicus.com/ViewPublisherRSS.php?view_id=1&mode=agendas",
        "https://martinez.granicus.com/ViewPublisherRSS.php?view_id=9&mode=agendas",
        "https://moraga.granicus.com/ViewPublisherRSS.php?view_id=1&mode=agendas",
        "https://redwoodcity-ca.granicus.com/ViewPublisherRSS.php?view_id=3&mode=agendas",
        "https://walnutcreek.granicus.com/ViewPublisherRSS.php?view_id=12&mode=agendas",
        "https://emeryville.granicus.com/ViewPublisherRSS.php?view_id=3&mode=agendas",
    ]

    custom_settings = {
        "FEEDS": {
            scrapy_data_folder() / "granicus.json": {
                "format": "json",
                "indent": 2,
                "overwrite": True,
            }
        },
        "LOG_FILE": scrapy_logs_folder() / "granicus.log",
        "LOG_LEVEL": "INFO",
    }

    def parse(self, response):
        try:
            root = ET.fromstring(response.text)
        except ET.ParseError:
            log.exception("granicus_feed_parse_failed", url=response.url)
            return

        channel_title = root.findtext("./channel/title") or ""
        city = channel_title.split(":", maxsplit=1)[0].strip() or self._city_from_url(response.url)
        source_key = self._source_key(response.url)

        for entry in root.findall("./channel/item"):
            title = (entry.findtext("title") or "").strip()
            document_url = (entry.findtext("link") or "").strip()
            published = entry.findtext("pubDate")
            if not document_url:
                continue
            meeting_date = parse_meeting_date(published)
            if meeting_date and meeting_date.year != datetime.now().year:
                continue
            yield scrapy.Request(
                document_url,
                callback=self.parse_agenda,
                meta={
                    "source_key": source_key,
                    "city": city,
                    "meeting_title": title or "Granicus meeting agenda",
                    "meeting_date": meeting_date,
                },
            )

    @staticmethod
    def _city_from_url(url: str) -> str:
        hostname = urlparse(url).hostname or ""
        city = hostname.split(".")[0]
        city = re.sub(r"-ca$|ca$", "", city, flags=re.IGNORECASE)
        return re.sub(r"[-_]", " ", city).title()

    @staticmethod
    def _source_key(url: str) -> str:
        host = (urlparse(url).hostname or "granicus").split(".")[0]
        slug = re.sub(r"[^a-z0-9]+", "-", host.lower()).strip("-")
        return f"granicus-{slug}"

    def parse_agenda(self, response):
        content_type = response.headers.get("Content-Type", b"").decode("latin-1").lower()
        try:
            if "pdf" in content_type or response.url.lower().split("?", 1)[0].endswith(".pdf"):
                text, markdown = extract_pdf_content(response.body)
                document_type = "pdf"
            else:
                text, markdown = extract_html_content(response.text)
                document_type = "html"
        except Exception:
            log.exception("granicus_agenda_extraction_failed", url=response.url)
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
