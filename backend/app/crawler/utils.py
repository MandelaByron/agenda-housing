import re
from collections.abc import Sequence
from datetime import date, datetime

import requests
from dateutil import parser

from app.crawler.items import MatchedKeyword

KEYWORDS = [
  "Housing",
  "Vouchers",
  "Rent",
  "Mortgage Assistance",
  "Housing Grants",
  "Section 8",
  "HUD",
  "Department of Housing and Urban Development",
  "Community Development",
  "CDBG",
  "Zoning",
  "Zone",
  "Land Use",
  "Homelessness",
  "Homeless",
  "Unhoused",
  "Tenant",
  "Tenants",
  "Eviction",
  "Urban Development",
  "Gentrification",
  "Neighborhood Revitalization",
  "Economic Mobility",
  "Equity",
  "Election",
  "Land Acknowledgement Statement",
  "Property",
  "Affordable Housing",
  "Low-Income Housing",
  "Workforce Housing",
  "Fair Housing",
  "Housing Discrimination",
  "Redlining",
  "Upzoning",
  "Downzoning",
  "Density",
  "Density Bonus",
  "Inclusionary Zoning",
  "Rent Control",
  "Rent Stabilization",
  "Just Cause Eviction",
  "Ellis Act",
  "Costa-Hawkins Rental Housing Act",
  "Subsidized Housing",
  "Public Housing",
  "Supportive Housing",
  "Transitional Housing",
  "Senior Housing",
  "Multifamily",
  "Emergency Shelter",
  "Rapid Re-Housing",
  "Permanent Supportive Housing",
  "Homelessness Prevention",
  "Encampment",
  "Navigation Center",
  "Safe Parking",
  "Homekey",
  "HHAP",
  "Eviction Moratorium",
  "Eviction Diversion",
  "Eviction Technical Assistance",
  "Just Eviction",
  "Foreclosure",
  "Predatory Lending",
  "Community Land Trust",
  "Landlord",
  "Landlord-Tenant Law",
  "Tenant Protection Act",
  "AB 1482",
  "Rental Registry",
  "Habitability",
  "Mobilehome",
  "Housing Code Enforcement",
  "Displacement",
  "Anti-Displacement",
  "Relocation Assistance",
  "TOPA",
  "COPA",
  "Opportunity to Purchase",
  "Urban Planning",
  "Regional Planning",
  "Housing Element",
  "RHNA",
  "Regional Housing Needs Allocation",
  "General Plan",
  "Specific Plan",
  "Area Plan",
  "Urban village",
  "California Environmental Quality Act",
  "CEQA",
  "Sustainable Development",
  "Transit-Oriented Development",
  "Smart Growth",
  "Plan Bay Area",
  "ABAG",
  "ADU",
  "Accessory Dwelling Unit",
  "SB 9",
  "SB 35",
  "SB 423",
  "AB 2011",
  "Builder's Remedy",
  "Housing Accountability Act",
  "Surplus Land Act",
  "Fair Chance Ordinance",
  "Community Ownership",
  "Public Land",
  "City-owned Land",
  "Below Market Rate",
  "BMR",
  "Area Median Income",
  "AMI",
  "Housing Trust Fund",
  "Housing Bond",
  "BAHFA",
  "LIHTC",
  "Low-Income Housing Tax Credit",
  "HOME funds",
  "In-Lieu Fee",
  "Impact Fee",
  "Housing Authority"
]



_UNICODE_SPACES_RE = re.compile(r"[\u00a0\u1680\u2000-\u200a\u202f\u205f\u3000]")
_ZERO_WIDTH_RE = re.compile(r"[\u00ad\u200b\u200c\u200d\ufeff]")
_HORIZONTAL_WHITESPACE_RE = re.compile(r"[ \t\f\v]+")
_EXCESS_NEWLINES_RE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Normalize extracted document text while preserving line and paragraph breaks.

    Safe to call once at the end of extraction before keyword matching so that
    character offsets remain exact and idempotent.
    """
    if not text:
        return ""

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = _ZERO_WIDTH_RE.sub("", normalized)
    normalized = _UNICODE_SPACES_RE.sub(" ", normalized)

    lines = [_HORIZONTAL_WHITESPACE_RE.sub(" ", line).strip() for line in normalized.split("\n")]
    normalized = "\n".join(lines)
    normalized = _EXCESS_NEWLINES_RE.sub("\n\n", normalized)
    return normalized.strip()


def normalize_markdown(text: str) -> str:
    """Normalize Markdown text while preserving leading list/block indentation."""
    if not text:
        return ""

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = _ZERO_WIDTH_RE.sub("", normalized)
    normalized = _UNICODE_SPACES_RE.sub(" ", normalized)

    lines = [line.rstrip() for line in normalized.split("\n")]
    normalized = "\n".join(lines)
    normalized = _EXCESS_NEWLINES_RE.sub("\n\n", normalized)
    return normalized.strip()


def compile_keyword_pattern(
    keywords: Sequence[str],
) -> tuple[re.Pattern[str] | None, dict[str, str]]:
    """Compile a case-insensitive, longest-match-first regex and canonical lookup.

    Uses word-character lookarounds ``(?<!\\w)...(?!\\w)`` instead of ``\\b`` so
    phrases starting or ending with punctuation (e.g. ``(CEQA)``) still match.
    Multi-word phrases match across arbitrary whitespace, including line breaks.
    """
    lookup: dict[str, str] = {}
    for raw in keywords:
        cleaned = " ".join(raw.split())
        if not cleaned:
            continue
        key = cleaned.casefold()
        lookup.setdefault(key, cleaned)

    if not lookup:
        return None, {}

    ordered = sorted(lookup.values(), key=len, reverse=True)
    alternatives = [r"\s+".join(re.escape(part) for part in kw.split()) for kw in ordered]
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(alternatives) + r")(?!\w)", re.IGNORECASE)
    return pattern, lookup


PATTERN, _KEYWORD_LOOKUP = compile_keyword_pattern(KEYWORDS)


def find_keyword_matches(
    text: str,
    keywords: Sequence[str] | None = None,
) -> list[MatchedKeyword]:
    """Find every non-overlapping keyword occurrence and its character offsets in ``text``.

    Uses longest-match-first ordering against the full normalized ``text`` so
    nested shorter terms (e.g. ``"Housing"`` inside ``"Affordable Housing"``)
    do not produce duplicate overlapping highlight spans.
    """
    if not text:
        return []

    if keywords is None:
        pattern, lookup = PATTERN, _KEYWORD_LOOKUP
    else:
        pattern, lookup = compile_keyword_pattern(keywords)

    if pattern is None:
        return []

    matches: list[MatchedKeyword] = []
    for match in pattern.finditer(text):
        matched_text = match.group(0)
        lookup_key = " ".join(matched_text.split()).casefold()
        canonical = lookup[lookup_key]
        matches.append(
            MatchedKeyword(
                keyword=canonical,
                matched_text=matched_text,
                start=match.start(),
                end=match.end(),
            )
        )
    return matches


def contains_target_word(text: str) -> bool:
    if PATTERN is None:
        return False
    return bool(PATTERN.search(text))


def highlight_keywords(text: str, marker_start: str = "**", marker_end: str = "**") -> str:
    if PATTERN is None:
        return text

    def replacer(match: re.Match[str]) -> str:
        return f"{marker_start}{match.group(0)}{marker_end}"

    return PATTERN.sub(replacer, text)

def get_current_year():
    current_year = datetime.now().strftime("%Y")
    
    return current_year

def generate_losaltos_url():
    today = datetime.today()

    # Start date: 1st of current month
    start_month = today.month
    start_day = 1
    start_year = today.year

    # End date: 1st of next month
    if today.month == 12:
        end_month = 1
        end_year = today.year + 1
    else:
        end_month = today.month + 1
        end_year = today.year
    end_day = 1  # or today.day if you want it to end today

    url = (
        f"https://www.losaltosca.gov/meetings?"
        f"date_filter%5Bvalue%5D%5Bmonth%5D={start_month}"
        f"&date_filter%5Bvalue%5D%5Bday%5D={start_day}"
        f"&date_filter%5Bvalue%5D%5Byear%5D={start_year}"
        f"&date_filter_1%5Bvalue%5D%5Bmonth%5D={end_month}"
        f"&date_filter_1%5Bvalue%5D%5Bday%5D={end_day}"
        f"&date_filter_1%5Bvalue%5D%5Byear%5D={end_year}"
        f"&field_microsite_tid=2131&field_microsite_tid_1=All"
    )

    return url



def parse_meeting_date(date_str: str | None) -> date | None:
    """Parse a date string into a ``datetime.date`` object, or return ``None``."""
    if not date_str:
        return None
    cleaned = " ".join(date_str.split())
    if not cleaned:
        return None
    try:
        return parser.parse(cleaned).date()
    except (ValueError, OverflowError, TypeError):
        return None


def normalize_date(date_str, fallback=None, to_date_only=True):
    try:
        # Replace non-breaking spaces and other whitespace
        cleaned = ' '.join(date_str.split())
        parsed = parser.parse(cleaned)
        return parsed.strftime('%Y-%m-%d') if to_date_only else parsed.isoformat()
    except Exception:
        return fallback or date_str