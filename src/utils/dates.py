"""Date parsing and validation for DD/MM/YYYY format."""
import re
from dataclasses import dataclass

# Days in each month for non-leap year
DAYS_IN_MONTH = {
    1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30,
    7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31
}

DATE_PATTERN = re.compile(r'(\d{1,2})/(\d{1,2})/(\d{4})')


def is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def max_day(month: int, year: int) -> int:
    if month == 2 and is_leap_year(year):
        return 29
    return DAYS_IN_MONTH.get(month, 0)


@dataclass
class ParsedDate:
    day: int
    month: int
    year: int
    raw: str
    valid: bool
    reason: str = ""


def parse_date(s: str) -> ParsedDate | None:
    """Parse DD/MM/YYYY date string and validate."""
    m = DATE_PATTERN.search(s)
    if not m:
        return None
    day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
    raw = m.group(0)

    if month < 1 or month > 12:
        return ParsedDate(day, month, year, raw, False, f"invalid month {month}")
    if day < 1:
        return ParsedDate(day, month, year, raw, False, f"day is {day}")
    md = max_day(month, year)
    if day > md:
        reason = f"day {day} exceeds max {md} for month {month}"
        if month == 2 and day == 29 and not is_leap_year(year):
            reason = f"Feb 29 in non-leap year {year}"
        return ParsedDate(day, month, year, raw, False, reason)
    return ParsedDate(day, month, year, raw, True)


def extract_all_dates(text: str) -> list[tuple[str, ParsedDate]]:
    """Find all DD/MM/YYYY dates in text and parse them."""
    results = []
    for m in DATE_PATTERN.finditer(text):
        raw = m.group(0)
        pd = parse_date(raw)
        if pd:
            results.append((raw, pd))
    return results


def date_to_sortable(d: ParsedDate) -> tuple[int, int, int]:
    """Return (year, month, day) for sorting."""
    return (d.year, d.month, d.day)
