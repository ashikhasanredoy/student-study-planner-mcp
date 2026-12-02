"""
Timezone-aware date and time helpers.
"""

from datetime import datetime, date, timedelta
from config.settings import TIMEZONE


def now_iso() -> str:
    """Return the current local time in the configured timezone as an ISO-8601 string."""
    return datetime.now(TIMEZONE).isoformat(timespec="seconds")


def today_date() -> date:
    """Return today's date in the configured timezone."""
    return datetime.now(TIMEZONE).date()


def parse_iso_datetime(value: str) -> datetime:
    """Parse an ISO-8601 datetime string and attach the configured timezone if naive."""
    dt = datetime.fromisoformat(value.strip())
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TIMEZONE)
    return dt


def parse_iso_date(value: str) -> date:
    """Parse a YYYY-MM-DD date string (or ISO datetime string) into a date object."""
    cleaned = value.strip()
    if "T" in cleaned or " " in cleaned:
        return parse_iso_datetime(cleaned).date()
    return date.fromisoformat(cleaned)


def week_bounds(reference: date | None = None) -> tuple[date, date]:
    """Return (monday, sunday) for the week containing `reference` (defaults to today)."""
    ref = reference or today_date()
    monday = ref - timedelta(days=ref.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday
