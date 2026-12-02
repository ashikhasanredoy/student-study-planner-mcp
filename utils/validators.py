"""
Shared input validation helpers.
"""

from utils.date_helper import parse_iso_date, parse_iso_datetime


def require_non_empty(value: str, field_name: str) -> str:
    """Ensure a string is non-empty after stripping whitespace."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty.")
    return cleaned


def validate_positive_int(value: int, field_name: str) -> int:
    """Ensure an integer is strictly greater than zero."""
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than 0.")
    return value


def validate_iso_date(value: str, field_name: str) -> str:
    """Validate and normalize a date string to YYYY-MM-DD."""
    try:
        return parse_iso_date(value).isoformat()
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid YYYY-MM-DD date: {value}") from exc


def validate_iso_datetime(value: str, field_name: str) -> str:
    """Validate and normalize a datetime string to ISO-8601 with timezone."""
    try:
        return parse_iso_datetime(value).isoformat(timespec="seconds")
    except ValueError as exc:
        raise ValueError(
            f"{field_name} must be a valid ISO-8601 datetime (e.g., 2026-12-05T14:00:00): {value}"
        ) from exc
