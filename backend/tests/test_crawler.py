"""Tests for crawler items, text normalization, HTML extraction, and keyword matching."""

from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError
from scrapy.http import HtmlResponse

from app.crawler.extractors import clean_html, extract_html_text
from app.crawler.items import CrawlerItem, MatchedKeyword
from app.crawler.utils import (
    contains_target_word,
    find_keyword_matches,
    normalize_text,
    parse_meeting_date,
)

SPIDER_PATH = Path(__file__).resolve().parents[1] / "app" / "crawler" / "spiders" / "agenda-center.py"


def _load_agenda_center_spider_cls():
    spec = importlib.util.spec_from_file_location("agenda_center_spider", SPIDER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.agendaCenterSpider


class TestCrawlerModels:
    def test_valid_item_and_json_dump(self) -> None:
        text = (
            "TOWN COUNCIL REGULAR MEETING\n\n"
            "CONSENT CALENDAR\n\n"
            "Consideration of affordable housing proposals."
        )
        start = text.index("affordable housing")
        end = start + len("affordable housing")

        item = CrawlerItem(
            source_key="  agenda-center-woodside  ",
            city="  Woodside,   CA ",
            meeting_title="Town  Council\nRegular Meeting",
            meeting_date=date(2026, 6, 23),
            document_url=" https://example.com/agenda.html ",
            document_type="html",
            text=text,
            matched_keywords=[
                MatchedKeyword(
                    keyword="affordable housing",
                    matched_text="affordable housing",
                    start=start,
                    end=end,
                )
            ],
            page_number=None,
        )

        assert item.source_key == "agenda-center-woodside"
        assert item.city == "Woodside, CA"
        assert item.meeting_title == "Town Council Regular Meeting"
        assert item.document_url == "https://example.com/agenda.html"
        assert item.meeting_date == date(2026, 6, 23)
        # Paragraph breaks in text must be preserved so offsets stay accurate.
        assert "\n\n" in item.text

        dumped = item.model_dump(mode="json")
        assert dumped["meeting_date"] == "2026-06-23"
        assert dumped["matched_keywords"] == [
            {
                "keyword": "affordable housing",
                "matched_text": "affordable housing",
                "start": start,
                "end": end,
            }
        ]
        assert dumped["page_number"] is None

    def test_matched_keywords_default_not_shared(self) -> None:
        kwargs = {
            "source_key": "test",
            "city": "Woodside",
            "meeting_title": "Regular Meeting",
            "document_url": "https://example.com/a.html",
            "document_type": "html",
            "text": "Call to order.",
        }
        first = CrawlerItem(**kwargs)
        second = CrawlerItem(**kwargs)
        assert first.matched_keywords == []
        assert first.matched_keywords is not second.matched_keywords

    def test_rejects_list_for_text(self) -> None:
        with pytest.raises(ValidationError):
            CrawlerItem(
                source_key="test",
                city="Woodside",
                meeting_title="Regular Meeting",
                document_url="https://example.com/a.html",
                document_type="html",
                text=["Sentence one.", "Sentence two."],  # type: ignore[arg-type]
            )

    def test_rejects_invalid_span_and_offset_mismatch(self) -> None:
        with pytest.raises(ValidationError):
            MatchedKeyword(keyword="ADU", matched_text="ADU", start=10, end=10)

        with pytest.raises(ValidationError):
            MatchedKeyword(keyword="ADU", matched_text="ADU", start=10, end=15)

        with pytest.raises(ValidationError):
            CrawlerItem(
                source_key="test",
                city="Woodside",
                meeting_title="Regular Meeting",
                document_url="https://example.com/a.html",
                document_type="html",
                text="Short text",
                matched_keywords=[
                    MatchedKeyword(keyword="ADU", matched_text="ADU", start=0, end=3)
                ],
            )

        with pytest.raises(ValidationError):
            CrawlerItem(
                source_key="test",
                city="Woodside",
                meeting_title="Regular Meeting",
                document_url="https://example.com/a.html",
                document_type="html",
                text="Hi",
                matched_keywords=[
                    MatchedKeyword(keyword="ADU", matched_text="ADU", start=0, end=3)
                ],
            )

    def test_rejects_extra_fields_and_invalid_page_number(self) -> None:
        with pytest.raises(ValidationError):
            CrawlerItem(
                source_key="test",
                city="Woodside",
                meeting_title="Regular Meeting",
                document_url="https://example.com/a.pdf",
                document_type="pdf",
                text="Agenda body",
                page_number=0,
            )

        with pytest.raises(ValidationError):
            CrawlerItem(
                source_key="test",
                city="Woodside",
                meeting_title="Regular Meeting",
                document_url="https://example.com/a.html",
                document_type="html",
                text="Agenda body",
                unexpected="nope",  # type: ignore[call-arg]
            )


class TestNormalizationAndDates:
    def test_normalize_text_preserves_paragraphs_and_is_idempotent(self) -> None:
        raw = "  HEADING\u00a0ONE\u200b  \r\n\r\n\r\n  First\t\tline.  \r  Second   line.\n\n\n\nEnd.  "
        expected = "HEADING ONE\n\nFirst line.\nSecond line.\n\nEnd."
        once = normalize_text(raw)
        assert once == expected
        assert normalize_text(once) == expected

    def test_parse_meeting_date(self) -> None:
        assert parse_meeting_date("June 23, 2026") == date(2026, 6, 23)
        assert parse_meeting_date("  06/23/2026 \u00a0") == date(2026, 6, 23)
        assert parse_meeting_date("2026-06-23") == date(2026, 6, 23)
        assert parse_meeting_date("") is None
        assert parse_meeting_date(None) is None
        assert parse_meeting_date("TBD") is None


class TestKeywordMatching:
    def test_multiple_occurrences_and_exact_offsets(self) -> None:
        text = "Review of Affordable Housing policy and affordable housing funds plus ADU rules."
        matches = find_keyword_matches(text, keywords=["affordable housing", "housing", "ADU"])

        assert [(m.keyword, m.matched_text) for m in matches] == [
            ("affordable housing", "Affordable Housing"),
            ("affordable housing", "affordable housing"),
            ("ADU", "ADU"),
        ]
        for match in matches:
            assert text[match.start : match.end] == match.matched_text

    def test_longest_match_and_non_word_boundary_default_keywords(self) -> None:
        text = (
            "Item 1: Affordable Housing under California Environmental Quality Act (CEQA). "
            "Item 2: Housing Element update."
        )
        matches = find_keyword_matches(text)
        found = [(m.keyword, m.matched_text) for m in matches]

        assert ("Affordable Housing", "Affordable Housing") in found
        assert ("California Environmental Quality Act (CEQA)", "California Environmental Quality Act (CEQA)") in found
        assert ("Housing Element", "Housing Element") in found
        # Shorter nested keyword must not shadow or duplicate the longer match.
        assert all(m.keyword != "Housing" for m in matches)
        for match in matches:
            assert text[match.start : match.end] == match.matched_text

    def test_respects_word_boundaries_and_multiline_phrases(self) -> None:
        text = "A lieutenant and parent discussed current affordable\nhousing rules."
        matches = find_keyword_matches(
            text, keywords=["tenant", "rent", "affordable housing"]
        )
        assert len(matches) == 1
        assert matches[0].keyword == "affordable housing"
        assert matches[0].matched_text == "affordable\nhousing"
        assert text[matches[0].start : matches[0].end] == "affordable\nhousing"

    def test_empty_inputs_and_contains_target_word(self) -> None:
        assert find_keyword_matches("") == []
        assert find_keyword_matches("Housing policy", keywords=[]) == []
        assert contains_target_word("Review of Zoning ordinance.") is True
        assert contains_target_word("Approval of parade permit.") is False


class TestHtmlExtraction:
    def test_removes_chrome_while_preserving_agenda_content_and_order(self) -> None:
        html = """
        <!DOCTYPE html>
        <html>
          <head>
            <title>Woodside Agenda</title>
            <script>window.track = true;</script>
            <style>.hidden { display: none; }</style>
          </head>
          <body class="has-sidebar">
            <a class="skip-link" href="#main">Skip to content</a>
            <header class="site-header">
              <nav><a href="/">Home</a><a href="/agendas">Agendas</a></nav>
            </header>
            <div class="cookie-banner">We use cookies.</div>
            <div class="advertisement">Buy now!</div>

            <main>
              <header class="agenda-header">
                <h1>TOWN COUNCIL REGULAR MEETING</h1>
                <p class="address">2955 Woodside Road, Woodside, CA</p>
              </header>

              <!-- Internal comment -->
              <section>
                <h2>CONSENT CALENDAR</h2>
                <p>
                  Consideration of<strong> affordable housing </strong>proposals
                  and public comments.<br>
                  Remote participation details follow.
                </p>
                <div style="display: none">Hidden duplicate text</div>
                <span aria-hidden="true">Decorative icon text</span>
                <p class="loading">Public Works routine street sweeping.</p>
                <ol start="3">
                  <li>Approval of Minutes</li>
                  <li>4. Already Numbered Item</li>
                </ol>
                <ul>
                  <li>Attachment A</li>
                  <li>- Attachment B</li>
                </ul>
                <table>
                  <caption>Schedule Summary</caption>
                  <thead>
                    <tr><th>Item</th><th>Topic</th></tr>
                  </thead>
                  <tbody>
                    <tr><td>5A</td><td>Housing Element Review</td></tr>
                    <tr><td>5B</td><td>Recreation Committee Appointment</td></tr>
                  </tbody>
                </table>
              </section>

              <footer>
                <p>Meeting adjourned at 9:30 PM.</p>
              </footer>
            </main>

            <aside class="sidebar">Related Links</aside>
            <footer>
              <p>© 2026 Town of Woodside | Privacy Policy | Powered by CivicPlus</p>
            </footer>
          </body>
        </html>
        """

        cleaned = clean_html(html)
        assert cleaned.name == "main"

        text = extract_html_text(html)

        # Excluded chrome / hidden content.
        for excluded in (
            "window.track",
            "Skip to content",
            "We use cookies",
            "Buy now",
            "Hidden duplicate text",
            "Decorative icon text",
            "Related Links",
            "Powered by CivicPlus",
            "Internal comment",
            "Woodside Agenda",
        ):
            assert excluded not in text

        # Preserved document content (including non-matching items and doc header/footer).
        expected_fragments = [
            "TOWN COUNCIL REGULAR MEETING",
            "2955 Woodside Road, Woodside, CA",
            "CONSENT CALENDAR",
            "Consideration of affordable housing proposals and public comments.\nRemote participation details follow.",
            "Public Works routine street sweeping.",
            "3. Approval of Minutes\n4. Already Numbered Item",
            "- Attachment A\n- Attachment B",
            "Schedule Summary\nItem | Topic\n5A | Housing Element Review\n5B | Recreation Committee Appointment",
            "Meeting adjourned at 9:30 PM.",
        ]
        cursor = 0
        for fragment in expected_fragments:
            idx = text.find(fragment, cursor)
            assert idx != -1, f"Missing or out-of-order fragment: {fragment!r}\n---\n{text}"
            cursor = idx + len(fragment)

    def test_fallback_to_body_keeps_content_header_and_multiple_articles(self) -> None:
        html = """
        <html>
          <body>
            <header>
              <h1>Special Council Meeting</h1>
              <p>March 10, 2026</p>
            </header>
            <article><h2>Item 1</h2><p>Call to Order and Roll Call.</p></article>
            <article><h2>Item 2</h2><p>Zoning text amendment discussion.</p></article>
            <footer>
              <a href="/privacy">Privacy Policy</a>
              <a href="/terms">Terms</a>
            </footer>
          </body>
        </html>
        """
        text = extract_html_text(html)
        assert "Special Council Meeting" in text
        assert "March 10, 2026" in text
        assert "Item 1" in text
        assert "Item 2" in text
        assert "Privacy Policy" not in text

    def test_glued_adjacent_blocks_separated(self) -> None:
        html = (
            "<div>PRESENTATION</div>"
            "<div>HIP Housing Library Annual Report</div>"
            "<div>TOWN MANAGER REPORT</div>"
            "<div>APPOINTMENTS</div>"
            "<div>Recreation Committee</div>"
        )
        text = extract_html_text(html)
        assert text == (
            "PRESENTATION\n\n"
            "HIP Housing Library Annual Report\n\n"
            "TOWN MANAGER REPORT\n\n"
            "APPOINTMENTS\n\n"
            "Recreation Committee"
        )


class TestAgendaCenterSpider:
    def test_parse_extracts_metadata_and_python_date(self) -> None:
        spider_cls = _load_agenda_center_spider_cls()
        spider = spider_cls()

        listing_html = """
        <html>
          <head><title>Agenda Center • Woodside, CA • CivicEngage</title></head>
          <body>
            <table>
              <tr class="catAgendaRow">
                <td>
                  <h3><strong aria-label="Agenda for June 23, 2026">Jun 23, 2026</strong></h3>
                  <p><a href="/AgendaCenter/ViewFile/Agenda/_06232026-679?html=true">Town Council Regular Meeting</a></p>
                </td>
              </tr>
              <tr class="catAgendaRow">
                <td>
                  <h3><strong>No aria label</strong></h3>
                  <p><a href="/AgendaCenter/ViewFile/Agenda/_07012026-680?html=true">Special Meeting (PDF)</a></p>
                </td>
              </tr>
            </table>
          </body>
        </html>
        """
        response = HtmlResponse(
            url="https://www.woodsideca.gov/AgendaCenter/Search/?term=&CIDs=2",
            body=listing_html,
            encoding="utf-8",
        )

        requests = list(spider.parse(response))
        assert len(requests) == 2

        first_meta = requests[0].meta["items"]
        assert first_meta["source_key"] == "agenda-center-woodside"
        assert first_meta["city"] == "Woodside, CA"
        assert first_meta["title"] == "Town Council Regular Meeting"
        assert first_meta["date"] == date(2026, 6, 23)
        assert requests[0].callback == spider.parse_html_data

        second_meta = requests[1].meta["items"]
        assert second_meta["title"] == "Special Meeting"
        assert second_meta["date"] is None

    def test_parse_html_data_returns_full_text_and_matches(self) -> None:
        spider_cls = _load_agenda_center_spider_cls()
        spider = spider_cls()

        agenda_html = """
        <html>
          <body>
            <nav><a href="/">Home</a></nav>
            <main>
              <h1>TOWN COUNCIL REGULAR MEETING</h1>
              <h2>CONSENT CALENDAR</h2>
              <p>Approval of minutes from prior meeting.</p>
              <p>Consideration of Affordable Housing proposals and Housing Element update.</p>
            </main>
          </body>
        </html>
        """
        response = HtmlResponse(
            url="https://www.woodsideca.gov/AgendaCenter/ViewFile/Agenda/_06232026-679?html=true",
            body=agenda_html,
            encoding="utf-8",
            meta={
                "items": {
                    "source_key": "agenda-center-woodside",
                    "city": "Woodside, CA",
                    "title": "Town Council Regular Meeting",
                    "date": date(2026, 6, 23),
                }
            },
        )

        items = list(spider.parse_html_data(response))
        assert len(items) == 1
        item = items[0]
        assert isinstance(item, CrawlerItem)
        assert item.source_key == "agenda-center-woodside"
        assert item.document_type == "html"
        assert item.meeting_date == date(2026, 6, 23)
        assert item.page_number is None
        # Non-matching agenda content is preserved.
        assert "Approval of minutes from prior meeting." in item.text
        assert "Home" not in item.text

        assert [(m.keyword, m.matched_text) for m in item.matched_keywords] == [
            ("Affordable Housing", "Affordable Housing"),
            ("Housing Element", "Housing Element"),
        ]
        for match in item.matched_keywords:
            assert item.text[match.start : match.end] == match.matched_text

    def test_parse_html_data_yields_item_even_without_keyword_matches(self) -> None:
        spider_cls = _load_agenda_center_spider_cls()
        spider = spider_cls()

        agenda_html = """
        <html>
          <body>
            <main>
              <h1>PARKS COMMITTEE</h1>
              <p>Discussion of annual trail resurfacing schedule.</p>
            </main>
          </body>
        </html>
        """
        response = HtmlResponse(
            url="https://www.woodsideca.gov/AgendaCenter/ViewFile/Agenda/_08012026-700?html=true",
            body=agenda_html,
            encoding="utf-8",
            meta={
                "items": {
                    "source_key": "agenda-center-woodside",
                    "city": "Woodside, CA",
                    "title": "Parks Committee",
                    "date": date(2026, 8, 1),
                }
            },
        )

        items = list(spider.parse_html_data(response))
        assert len(items) == 1
        assert items[0].matched_keywords == []
        assert "Discussion of annual trail resurfacing schedule." in items[0].text
