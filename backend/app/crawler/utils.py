import re
import requests
from datetime import datetime
from dateutil import parser

HOUSING_TERMS = [
    "Property", "Affordable Housing", "Low-Income Housing", "Workforce Housing",
    "Fair Housing", "Housing Discrimination", "Redlining", "Upzoning", "Downzoning",
    "Density Bonus", "Inclusionary Zoning", "Rent Control", "Rent Stabilization",
    "Just Cause Eviction", "Ellis Act", "Costa-Hawkins Rental Housing Act",
    "Subsidized Housing", "Public Housing", "Supportive Housing", "Transitional Housing",
    "Emergency Shelter", "Rapid Re-Housing", "Permanent Supportive Housing",
    "Homelessness Prevention", "Eviction Moratorium", "Foreclosure", "Predatory Lending",
    "Community Land Trust", "Landlord-Tenant Law", "Housing Code Enforcement",
    "Displacement", "Relocation Assistance", "Urban Planning", "Regional Planning",
    "Housing Element", "General Plan", "Specific Plan", "California Environmental Quality Act (CEQA)",
    "Sustainable Development", "Transit-Oriented Development", "Smart Growth"
]

TARGET_WORDS = [
    "Housing", "Vouchers", "Rent", "Mortgage Assistance", "Housing Grants", "Section 8", "HUD",
    "Department of Housing and Urban Development", "Community Development", "CDBG", "Zoning", "Zone",
    "Land Use", "Homelessness", "Tenant", "Tenants", "Eviction", "Urban Development", "Gentrification",
    "Neighborhood Revitalization", "Economic Mobility", "Equity", "Election", "Land Acknowledgement Statement"
] + HOUSING_TERMS

PATTERN = re.compile(r'\b(?:' + '|'.join(map(re.escape, TARGET_WORDS)) + r')\b', re.IGNORECASE)
#re.compile(r'\b(?:' + '|'.join(map(re.escape, target_words)) + r')\b', re.IGNORECASE)

def contains_target_word(text: str) -> bool:
    return bool(PATTERN.search(text))

def highlight_keywords(text: str, marker_start: str = "**", marker_end: str = "**") -> str:
    def replacer(match):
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



def normalize_date(date_str, fallback=None, to_date_only=True):
    try:
        # Replace non-breaking spaces and other whitespace
        cleaned = ' '.join(date_str.split())
        parsed = parser.parse(cleaned)
        return parsed.strftime('%Y-%m-%d') if to_date_only else parsed.isoformat()
    except Exception:
        return fallback or date_str