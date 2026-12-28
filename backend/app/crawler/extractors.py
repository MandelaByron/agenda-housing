"""HTML and PDF cleaning, structured plain-text, and Markdown extraction.

``clean_html`` returns a cleaned BeautifulSoup ``Tag`` representing the main
document content so that plain-text extraction and ``markdownify`` conversion
share the same cleaning pipeline.

PDF extraction uses PyMuPDF's built-in layout engine (via ``pymupdf4llm``) in
a single pass to produce both normalized Markdown and plain text.
"""

from __future__ import annotations

import re

import pymupdf
import pymupdf4llm
from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from markdownify import MarkdownConverter

from app.crawler.utils import normalize_markdown, normalize_text

# Tags that never carry agenda document content.
_ALWAYS_REMOVE_TAGS = (
    "script",
    "style",
    "noscript",
    "svg",
    "canvas",
    "iframe",
    "object",
    "embed",
    "template",
    "head",
    "meta",
    "link",
    #"form",
    "button",
    "input",
    "select",
    "textarea",
    "nav",
    "aside",
    "dialog",
    "menu",
)

# ARIA roles reserved for site chrome, navigation, or transient UI overlays.
_NON_CONTENT_ROLES = frozenset(
    {
        "navigation",
        "complementary",
        "dialog",
        "alertdialog",
        "search",
        "menubar",
        "toolbar",
        "banner",
        "contentinfo",
    }
)

# Exact class/id tokens (lowercased) identifying cookie banners, ads, or UI chrome.
# Exact token matching avoids false positives like "address", "header", or "has-sidebar".
_CHROME_TOKENS = frozenset(
    {
        "cookie",
        "cookies",
        "cookie-banner",
        "cookie-bar",
        "cookie-consent",
        "cookie-notice",
        "cookie-policy",
        "cookie-popup",
        "cookiebanner",
        "cookieconsent",
        "consent-banner",
        "gdpr",
        "gdpr-banner",
        "onetrust-banner-sdk",
        "onetrust-consent-sdk",
        "advert",
        "advertisement",
        "ad-banner",
        "ad-container",
        "ad-slot",
        "ad-wrapper",
        "adsense",
        "adsbygoogle",
        "social-share",
        "share-bar",
        "share-buttons",
        "skip-link",
        "skip-nav",
        "skip-to-content",
        "breadcrumb",
        "breadcrumbs",
        "site-header",
        "site-footer",
        "global-header",
        "global-footer",
        "navbar",
        "nav-bar",
        "topbar",
        "top-bar",
        "menu-bar",
        "sidebar",
        "back-to-top",
        "print-button",
        "print-toolbar",
        "toolbar",
        "sr-only",
        "visually-hidden",
        "noprint",
        "no-print",
    }
)

_SITE_HEADER_TOKENS = frozenset(
    {
        "site-header",
        "global-header",
        "page-header-nav",
        "navbar",
        "nav-bar",
        "topbar",
        "top-bar",
        "masthead",
    }
)

_SITE_FOOTER_TOKENS = frozenset(
    {
        "site-footer",
        "global-footer",
        "page-footer-nav",
    }
)

_FOOTER_BOILERPLATE_RE = re.compile(
    r"©|&copy;|all rights reserved|privacy policy|terms of (?:use|service)|"
    r"powered by|accessibility statement",
    re.IGNORECASE,
)

_HIDDEN_STYLE_RE = re.compile(
    r"(?:display\s*:\s*none|visibility\s*:\s*hidden)",
    re.IGNORECASE,
)

_INLINE_WS_RE = re.compile(r"\s+")

_LIST_MARKER_RE = re.compile(
    r"^(?:[\u2022\u25e6\u25aa\u2023\-*\u2013\u2014]|\(?\d+[.)]|\(?[A-Za-z][.)]|\(?[IVXLCDMivxlcdm]+[.)])\s+"
)

_BLOCK_TAGS = frozenset(
    {
        "address",
        "article",
        "blockquote",
        "dd",
        "details",
        "div",
        "dl",
        "dt",
        "fieldset",
        "figcaption",
        "figure",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hr",
        "main",
        "p",
        "pre",
        "section",
        "summary",
    }
)

_PROTECTED_TAGS = frozenset({"html", "body", "main", "article"})

_CONTAINER_TAGS = tuple(_BLOCK_TAGS | {"table", "ul", "ol"})

_MIN_MAIN_CONTENT_CHARS = 50


def _is_decomposed(tag: Tag) -> bool:
    return bool(getattr(tag, "decomposed", False) or tag.attrs is None)


def _element_tokens(tag: Tag) -> set[str]:
    tokens: set[str] = set()
    element_id = tag.get("id")
    if isinstance(element_id, str):
        tokens.update(t.lower() for t in element_id.split() if t)

    classes = tag.get("class")
    if isinstance(classes, list):
        for cls in classes:
            if isinstance(cls, str) and cls:
                tokens.add(cls.lower())
    elif isinstance(classes, str):
        tokens.update(t.lower() for t in classes.split() if t)

    return tokens


def _contains_main_landmark(tag: Tag) -> bool:
    return tag.find(["main", "article"]) is not None


def _is_hidden(tag: Tag) -> bool:
    if tag.has_attr("hidden"):
        return True
    aria_hidden = tag.get("aria-hidden")
    if isinstance(aria_hidden, str) and aria_hidden.strip().lower() == "true":
        return True
    style = tag.get("style")
    return isinstance(style, str) and bool(_HIDDEN_STYLE_RE.search(style))


def _is_link_heavy(tag: Tag) -> bool:
    links = tag.find_all("a")
    if len(links) < 2:
        return False
    total_text = _INLINE_WS_RE.sub(" ", tag.get_text(" ", strip=True))
    if not total_text:
        return True
    link_text_len = sum(len(_INLINE_WS_RE.sub(" ", a.get_text(" ", strip=True))) for a in links)
    return (link_text_len / len(total_text)) >= 0.7


def _is_site_header_or_footer(tag: Tag) -> bool:
    """Return True when a ``<header>`` or ``<footer>`` represents website chrome."""
    if tag.find_parent(["main", "article"]) is not None:
        return False
    if _contains_main_landmark(tag):
        return False

    tokens = _element_tokens(tag)
    if tag.name == "header":
        if tokens & _SITE_HEADER_TOKENS:
            return True
        if tag.find("nav") is not None:
            return True
        return _is_link_heavy(tag)

    # <footer>
    if tokens & _SITE_FOOTER_TOKENS:
        return True
    if tag.find("nav") is not None:
        return True
    text = tag.get_text(" ", strip=True)
    if _FOOTER_BOILERPLATE_RE.search(text):
        return True
    return _is_link_heavy(tag)


def _select_content_root(soup: BeautifulSoup) -> Tag:
    """Pick the narrowest reliable semantic root containing the agenda document."""
    for selector in ("main", '[role="main"]'):
        candidates = soup.select(selector)
        for candidate in candidates:
            text_len = len(candidate.get_text(" ", strip=True))
            if text_len >= _MIN_MAIN_CONTENT_CHARS:
                return candidate

    articles = soup.find_all("article")
    if len(articles) == 1 and len(articles[0].get_text(" ", strip=True)) >= _MIN_MAIN_CONTENT_CHARS:
        return articles[0]

    body = soup.body
    if isinstance(body, Tag):
        return body
    return soup


def clean_html(html: str | bytes, parser: str = "lxml") -> Tag:
    """Parse and clean an HTML document, returning the main content root ``Tag``.

    Preserves meaningful agenda content (headings, paragraphs, tables, lists,
    and document-level headers/footers) while removing scripts, styles,
    navigation menus, cookie banners, advertisements, hidden elements, and
    obvious website UI chrome.
    """
    soup = BeautifulSoup(html, parser)

    # Remove HTML comments.
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()

    root = _select_content_root(soup)

    # 1. Inspect <header> and <footer> BEFORE decomposing <nav> so we can detect
    #    site headers/footers that wrap navigation links.
    for tag in list(root.find_all(["header", "footer"])):
        if _is_decomposed(tag):
            continue
        if _is_site_header_or_footer(tag):
            tag.decompose()

    # 2. Remove tags that never represent agenda content.
    for tag in list(root.find_all(_ALWAYS_REMOVE_TAGS)):
        if _is_decomposed(tag):
            continue
        if _contains_main_landmark(tag):
            continue
        tag.decompose()

    # 3. Remove hidden elements, non-content ARIA landmarks, and obvious UI chrome.
    for tag in list(root.find_all(True)):
        if _is_decomposed(tag) or tag is root or tag.name in _PROTECTED_TAGS:
            continue
        if _contains_main_landmark(tag):
            continue

        if _is_hidden(tag):
            tag.decompose()
            continue

        role = tag.get("role")
        if isinstance(role, str) and role.strip().lower() in _NON_CONTENT_ROLES:
            tag.decompose()
            continue

        if _element_tokens(tag) & _CHROME_TOKENS:
            tag.decompose()

    return root


def _direct_table_rows(table: Tag) -> list[Tag]:
    """Return ``<tr>`` rows belonging directly to ``table`` (excluding nested tables)."""
    rows: list[Tag] = []
    for child in table.children:
        if not isinstance(child, Tag):
            continue
        if child.name == "tr":
            rows.append(child)
        elif child.name in ("thead", "tbody", "tfoot"):
            for section_child in child.children:
                if isinstance(section_child, Tag) and section_child.name == "tr":
                    rows.append(section_child)
    return rows


def _render_table(table: Tag) -> str:
    lines: list[str] = []

    caption = table.find("caption", recursive=False)
    if isinstance(caption, Tag):
        caption_text = _render_inline_block(caption)
        if caption_text:
            lines.append(caption_text)

    for row in _direct_table_rows(table):
        cells: list[str] = []
        for cell in row.children:
            if isinstance(cell, Tag) and cell.name in ("th", "td"):
                cell_text = _INLINE_WS_RE.sub(" ", _render_container(cell)).strip()
                if cell_text:
                    cells.append(cell_text)
        if cells:
            lines.append(" | ".join(cells))

    return "\n".join(lines)


def _render_list(list_tag: Tag) -> str:
    ordered = list_tag.name == "ol"
    start = 1
    if ordered:
        raw_start = list_tag.get("start")
        if isinstance(raw_start, str) and raw_start.strip().isdigit():
            start = int(raw_start.strip())

    lines: list[str] = []
    index = start
    for child in list_tag.children:
        if not isinstance(child, Tag) or child.name != "li":
            continue
        item_text = _render_container(child).strip()
        if not item_text:
            continue

        item_lines = [line for line in item_text.split("\n") if line.strip()]
        if not item_lines:
            continue

        first_line = item_lines[0].strip()
        if not _LIST_MARKER_RE.match(first_line):
            prefix = f"{index}. " if ordered else "- "
            item_lines[0] = f"{prefix}{first_line}"
        else:
            item_lines[0] = first_line

        lines.extend(item_lines)
        index += 1

    return "\n".join(lines)


def _render_inline(node: Tag, preserve_pre: bool = False) -> str:
    """Render an inline element while preserving boundary whitespace."""
    parts: list[str] = []
    for child in node.children:
        if isinstance(child, NavigableString):
            if isinstance(child, Comment):
                continue
            raw = str(child)
            parts.append(raw if preserve_pre else _INLINE_WS_RE.sub(" ", raw))
        elif isinstance(child, Tag) and not _is_decomposed(child):
            if child.name == "br":
                parts.append("\n")
            else:
                parts.append(_render_inline(child, preserve_pre=preserve_pre))
    return "".join(parts)


def _render_inline_block(node: Tag) -> str:
    text = _render_inline(node, preserve_pre=False)
    return _INLINE_WS_RE.sub(" ", text).strip()


def _render_container(container: Tag, preserve_pre: bool = False) -> str:
    """Serialize a DOM container into reading-order text with block/line breaks."""
    blocks: list[str] = []
    inline_parts: list[str] = []

    def flush_inline() -> None:
        if not inline_parts:
            return
        chunk = "".join(inline_parts)
        inline_parts.clear()
        if preserve_pre:
            if chunk.strip():
                blocks.append(chunk)
        else:
            # Preserve intentional single newlines from <br>, collapse HTML source
            # whitespace inside each line.
            cleaned_lines = [_INLINE_WS_RE.sub(" ", line).strip() for line in chunk.split("\n")]
            # Drop leading/trailing blank lines emitted by stray <br> tags.
            while cleaned_lines and not cleaned_lines[0]:
                cleaned_lines.pop(0)
            while cleaned_lines and not cleaned_lines[-1]:
                cleaned_lines.pop()
            if cleaned_lines:
                blocks.append("\n".join(cleaned_lines))

    for child in container.children:
        if isinstance(child, NavigableString):
            if isinstance(child, Comment):
                continue
            raw = str(child)
            if preserve_pre:
                inline_parts.append(raw)
            else:
                inline_parts.append(_INLINE_WS_RE.sub(" ", raw))
            continue

        if not isinstance(child, Tag) or _is_decomposed(child):
            continue

        tag_name = child.name

        if tag_name == "br":
            inline_parts.append("\n")
            continue

        if tag_name == "hr":
            flush_inline()
            continue

        if tag_name == "table":
            flush_inline()
            table_text = _render_table(child)
            if table_text:
                blocks.append(table_text)
            continue

        if tag_name in ("ul", "ol"):
            flush_inline()
            list_text = _render_list(child)
            if list_text:
                blocks.append(list_text)
            continue

        if tag_name == "pre":
            flush_inline()
            pre_text = _render_container(child, preserve_pre=True)
            if pre_text:
                blocks.append(pre_text)
            continue

        if tag_name in _BLOCK_TAGS:
            flush_inline()
            block_text = _render_container(child, preserve_pre=preserve_pre)
            if block_text:
                blocks.append(block_text)
            continue

        # Inline element (span, a, strong, em, etc.): recurse inline when it
        # contains no nested blocks; otherwise flush and preserve inner blocks.
        if child.find(_CONTAINER_TAGS) is not None:
            flush_inline()
            nested_text = _render_container(child, preserve_pre=preserve_pre)
            if nested_text:
                blocks.append(nested_text)
        else:
            inline_parts.append(_render_inline(child, preserve_pre=preserve_pre))

    flush_inline()
    return "\n\n".join(blocks)


def extract_text_from_soup(root: Tag | BeautifulSoup) -> str:
    """Extract normalized plain text in reading order from a cleaned soup node."""
    raw_text = _render_container(root)
    return normalize_text(raw_text)


def extract_markdown_from_soup(root: Tag | BeautifulSoup) -> str:
    """Convert a cleaned BeautifulSoup node into normalized ATX Markdown."""
    converter = MarkdownConverter(
        heading_style="ATX",
        bullets="-",
        escape_asterisks=False,
        escape_underscores=False,
    )
    raw_markdown = converter.convert_soup(root)
    return normalize_markdown(raw_markdown)


def extract_html_text(html: str | bytes, parser: str = "lxml") -> str:
    """Clean an HTML agenda document and return its normalized plain text."""
    cleaned_root = clean_html(html, parser=parser)
    return extract_text_from_soup(cleaned_root)


def extract_html_content(html: str | bytes, parser: str = "lxml") -> tuple[str, str]:
    """Clean an HTML document once and return ``(plain_text, content_markdown)``."""
    cleaned_root = clean_html(html, parser=parser)
    # Extract plain text first so any converter inspection cannot affect offsets.
    plain_text = extract_text_from_soup(cleaned_root)
    markdown = extract_markdown_from_soup(cleaned_root)
    return plain_text, markdown


def extract_pdf_content(pdf_bytes: bytes, *, use_ocr: bool = False) -> tuple[str, str]:
    """Extract PDF layout once with PyMuPDF and return ``(plain_text, content_markdown)``."""
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        parsed = pymupdf4llm.helpers.document_layout.parse_document(
            doc,
            use_ocr=use_ocr,
        )
        markdown = normalize_markdown(parsed.to_markdown(header=False, footer=False))
        plain_text = normalize_text(parsed.to_text(header=False, footer=False))
        return plain_text, markdown
