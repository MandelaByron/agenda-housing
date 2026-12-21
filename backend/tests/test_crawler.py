"""Tests for crawler items, text normalization, HTML extraction, and keyword matching."""

from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

import pymupdf
import pytest
from pydantic import ValidationError
from scrapy.http import HtmlResponse, Response

from app.crawler.extractors import (
    clean_html,
    extract_html_content,
    extract_html_text,
    extract_pdf_content,
)
from app.crawler.items import CrawlerItem, MatchedKeyword
from app.crawler.utils import (
    contains_target_word,
    find_keyword_matches,
    normalize_markdown,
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
            content_markdown=(
                "# TOWN COUNCIL REGULAR MEETING\n\n"
                "## CONSENT CALENDAR\n\n"
                "Consideration of affordable housing proposals."
            ),
            matched_keywords=[
                MatchedKeyword(
                    keyword="affordable housing",
                    matched_text="affordable housing",
                    start=start,
                    end=end,
                )
            ],
        )

        assert item.source_key == "agenda-center-woodside"
        assert item.city == "Woodside, CA"
        assert item.meeting_title == "Town Council Regular Meeting"
        assert item.document_url == "https://example.com/agenda.html"
        assert item.meeting_date == date(2026, 6, 23)
        # Paragraph breaks in text must be preserved so offsets stay accurate.
        assert "\n\n" in item.text
        assert item.content_markdown is not None
        assert item.content_markdown.startswith("# TOWN COUNCIL")

        dumped = item.model_dump(mode="json")
        assert dumped["meeting_date"] == "2026-06-23"
        assert dumped["content_markdown"] == item.content_markdown
        assert dumped["matched_keywords"] == [
            {
                "keyword": "affordable housing",
                "matched_text": "affordable housing",
                "start": start,
                "end": end,
            }
        ]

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

    def test_rejects_extra_fields(self) -> None:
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

    def test_normalize_markdown_preserves_indentation(self) -> None:
        raw = "# Title  \r\n\r\n\r\n- Item\u00a01\u200b  \n  - Nested item  \n\n\n\nEnd.  "
        assert normalize_markdown(raw) == "# Title\n\n- Item 1\n  - Nested item\n\nEnd."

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

    def test_extract_html_content_returns_plain_text_and_markdown(self) -> None:
        html = """
        <html>
          <body>
            <nav><a href="/">Home</a></nav>
            <main>
              <h1>Town Council Regular Meeting</h1>
              <p>Resolution 2026-____: <strong>Affordable Housing</strong> update.</p>
              <ul><li>Attachment A</li></ul>
              <table>
                <tr><th>Item</th><th>Topic</th></tr>
                <tr><td>1</td><td>Housing Element</td></tr>
              </table>
            </main>
          </body>
        </html>
        """
        plain_text, markdown = extract_html_content(html)

        assert "Home" not in plain_text
        assert "Home" not in markdown
        assert "# Town Council Regular Meeting" in markdown
        assert "2026-____" in markdown
        assert "**Affordable Housing**" in markdown
        assert "- Attachment A" in markdown
        assert "| Item | Topic |" in markdown

        # Offsets match plain text, not Markdown markup.
        matches = find_keyword_matches(plain_text)
        assert matches
        for match in matches:
            assert plain_text[match.start : match.end] == match.matched_text


def _build_sample_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    for page_idx in range(3):
        page = doc.new_page(width=612, height=792)
        # Repeated running header & footer across all 3 pages.
        page.insert_text((72, 40), "TOWN OF WOODSIDE AGENDA", fontsize=9, fontname="helv")
        page.insert_text((72, 760), f"Page {page_idx + 1} of 3", fontsize=9, fontname="helv")

        if page_idx == 0:
            page.insert_text(
                (72, 100), "TOWN COUNCIL REGULAR MEETING", fontsize=18, fontname="hebo"
            )
            page.insert_text((72, 140), "CONSENT CALENDAR", fontsize=14, fontname="hebo")
            page.insert_text(
                (72, 175),
                "Consideration of Affordable Housing proposals and low-",
                fontsize=11,
                fontname="helv",
            )
            page.insert_text(
                (72, 190),
                "income housing updates.",
                fontsize=11,
                fontname="helv",
            )
            page.insert_text((72, 225), "• Attachment A", fontsize=11, fontname="helv")
            page.insert_text((72, 240), "• Attachment B", fontsize=11, fontname="helv")
        elif page_idx == 1:
            page.insert_text((72, 110), "PUBLIC HEARING", fontsize=14, fontname="hebo")
            page.insert_text(
                (72, 145),
                "Review of Housing Element compliance report.",
                fontsize=11,
                fontname="helv",
            )
        else:
            page.insert_text(
                (72, 110),
                "Routine parks resurfacing discussion.",
                fontsize=11,
                fontname="helv",
            )

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


class TestPdfExtraction:
    def test_extract_pdf_content_builds_text_and_markdown(self) -> None:
        pdf_bytes = _build_sample_pdf_bytes()
        plain_text, markdown = extract_pdf_content(pdf_bytes)

        # Running headers/footers stripped on 3-page PDF.
        assert "TOWN OF WOODSIDE AGENDA" not in plain_text
        assert "Page 1 of 3" not in plain_text
        assert "TOWN OF WOODSIDE AGENDA" not in markdown
        assert "Page 2 of 3" not in markdown

        # Markdown structure preserved.
        assert "# TOWN COUNCIL REGULAR MEETING" in markdown
        assert "## CONSENT CALENDAR" in markdown
        assert "## PUBLIC HEARING" in markdown
        assert "- Attachment A\n- Attachment B" in markdown

        # Hyphenated line wrap rejoined without breaking compound term.
        assert "low-income housing updates." in plain_text
        assert "low-income housing updates." in markdown

        # Plain text has no Markdown heading markers and exact keyword offsets.
        assert "# TOWN COUNCIL" not in plain_text
        matches = find_keyword_matches(plain_text)
        found = [m.keyword for m in matches]
        assert "Affordable Housing" in found
        assert "Low-Income Housing" in found
        assert "Housing Element" in found
        for match in matches:
            assert plain_text[match.start : match.end] == match.matched_text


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
        assert item.content_markdown is not None
        assert "# TOWN COUNCIL REGULAR MEETING" in item.content_markdown
        # Non-matching agenda content is preserved.
        assert "Approval of minutes from prior meeting." in item.text
        assert "Home" not in item.text

        assert [(m.keyword, m.matched_text) for m in item.matched_keywords] == [
            ("Affordable Housing", "Affordable Housing"),
            ("Housing Element", "Housing Element"),
        ]
        for match in item.matched_keywords:
            assert item.text[match.start : match.end] == match.matched_text

    def test_parse_pdf_data_returns_full_text_markdown_and_matches(self) -> None:
        spider_cls = _load_agenda_center_spider_cls()
        spider = spider_cls()

        response = Response(
            url="https://www.woodsideca.gov/AgendaCenter/ViewFile/Agenda/_01272026-593",
            body=_build_sample_pdf_bytes(),
            meta={
                "items": {
                    "source_key": "agenda-center-woodside",
                    "city": "Woodside, CA",
                    "title": "Town Council Special Meeting",
                    "date": date(2026, 1, 27),
                }
            },
        )

        items = list(spider.parse_pdf_data(response))
        assert len(items) == 1
        item = items[0]
        assert isinstance(item, CrawlerItem)
        assert item.document_type == "pdf"
        assert item.meeting_date == date(2026, 1, 27)
        assert item.content_markdown is not None
        assert "# TOWN COUNCIL REGULAR MEETING" in item.content_markdown
        assert "Routine parks resurfacing discussion." in item.text
        assert any(m.keyword == "Affordable Housing" for m in item.matched_keywords)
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
