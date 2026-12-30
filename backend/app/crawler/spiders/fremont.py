"""Scrapy spider for Fremont City Council agendas."""

from __future__ import annotations

import asyncio
import json
from urllib.parse import urljoin

import requests

import structlog
import scrapy

from app.crawler.browser_cookies import browser_cookie_header
from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_html_content, extract_pdf_content
from app.crawler.items import CrawlerItem
from app.crawler.utils import find_keyword_matches, parse_meeting_date

log = structlog.get_logger()


class FremontSpider(scrapy.Spider):
    name = "fremont"
    api_url = "https://flex.visioninternet.com/api/FeFlexComponent/Get"
    token_url = "https://www.fremont.gov/Home/GetToken"
    component_guid = "2d484da6-75e9-4185-aa72-12db63e61e79"
    list_name = "OO5O3JT5Z9Y1L47"
    agenda_center_url = "https://www.fremont.gov/government/agenda-center/"
    user_agent = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    )


    custom_settings = {
        "FEEDS": {scrapy_data_folder() / "fremont.json": {"format": "json", "indent": 2, "overwrite": True}},
        "LOG_FILE": scrapy_logs_folder() / "fremont.log",
        "LOG_LEVEL": "INFO",
    }

    async def start(self):
        cookie_header = await browser_cookie_header(
            self.agenda_center_url,
            domain="fremont.gov",
            wait_seconds=3,
        )
        token_headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "en-US,en;q=0.7",
            "cache-control": "no-cache",
            "content-length": "0",
            "origin": "https://www.fremont.gov",
            "pragma": "no-cache",
            "priority": "u=1, i",
            "referer": self.agenda_center_url,
            "sec-ch-ua-mobile": "?0",
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "sec-gpc": "1",
            "user-agent": self.user_agent,
            "cookie": cookie_header,
        }
        try:
            response = await asyncio.to_thread(
                requests.post,
                self.token_url,
                headers=token_headers,
                timeout=30,
            )
            response.raise_for_status()
            token = response.json().get("Token")
        except (requests.RequestException, ValueError) as exc:
            log.error("fremont_token_request_failed", error=str(exc))
            return
        if not token:
            log.error("fremont_token_missing")
            return
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json;charset=UTF-8",
            "Accept": "application/json, text/plain, */*",
        }
        payload = {
            "pageSize": 50, "pageNumber": 1, "sortOptions": [], "searchText": "",
            "searchFields": [], "searchOperator": "OR", "searchSeparator": ",",
            "Data": {"componentGuid": self.component_guid, "listUniqueName": self.list_name},
            "filterOptions": [{"field": "Category", "value": "City Council"}],
            "defaultSortOption": {"field": "MeetingStartDateTime", "direction": "DESC"},
        }
        yield scrapy.Request(
            self.api_url, method="POST", body=json.dumps(payload), headers=headers,
            callback=self.parse_list,
            meta={"headers": headers, "payload": payload, "cookie_header": cookie_header},
        )

    def parse_list(self, response):
        data = response.json()
        entries = data.get("records", {}).get("items", [])
        for entry in entries:
            title = entry.get("Agenda") or ""
            if "cancelled" in title.casefold():
                continue
            minutes_link = entry.get("Minutes_Link")
            if not minutes_link:
                continue
            document_url = urljoin("https://www.fremont.gov/", minutes_link)
            yield from self.fetch_document(
                document_url,
                title=title or "Fremont meeting minutes",
                date=entry.get("MeetingStartDateTime"),
                cookie_header=response.meta["cookie_header"],
            )

        payload = response.meta["payload"]
        if len(entries) == payload["pageSize"]:
            next_payload = {**payload, "pageNumber": payload["pageNumber"] + 1}
            yield scrapy.Request(
                self.api_url, method="POST", body=json.dumps(next_payload),
                headers=response.meta["headers"], callback=self.parse_list,
                meta={
                    "headers": response.meta["headers"], "payload": next_payload,
                    "cookie_header": response.meta["cookie_header"],
                },
            )

    def fetch_document(self, document_url: str, *, title: str, date: str | None, cookie_header: str):
        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "en-US,en;q=0.7",
            "cache-control": "no-cache",
            "content-length": "0",
            "cookie": cookie_header,
            "origin": "https://www.fremont.gov",
            "pragma": "no-cache",
            "priority": "u=1, i",
            "referer": "https://www.fremont.gov/government/agenda-center/",
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "sec-gpc": "1",
            "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
        }


        try:
            result = requests.get(document_url, headers=headers, timeout=45)
            result.raise_for_status()
        except requests.RequestException as exc:
            log.error("fremont_document_request_failed", url=document_url, error=str(exc))
            return
        request = scrapy.Request(result.url, meta={"title": title, "date": date})
        response = scrapy.http.Response(
            url=result.url, status=result.status_code,
            headers={"Content-Type": result.headers.get("Content-Type", "")},
            body=result.content, request=request,
        )
        yield from self.parse_agenda(response)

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
            log.exception("fremont_agenda_extraction_failed", url=response.url)
            return

        matched_keywords = find_keyword_matches(text)
        if not matched_keywords:
            return
        yield CrawlerItem(
            source_key="fremont-city-council", city="Fremont",
            meeting_title=response.meta["title"], meeting_date=parse_meeting_date(response.meta.get("date")),
            document_url=response.url, document_type=document_type, text=text,
            content_markdown=markdown, matched_keywords=matched_keywords,
        )
