"""
Scheduling conflict-detection helpers shared by schedule tools and the study planner.
"""

from datetime import datetime, timedelta
import sqlite3
from utils.date_helper import parse_iso_datetime


def intervals_overlap(start_a: datetime, dur_a: int, start_b: datetime, dur_b: int) -> bool:
    """Return True if two [start, start + duration) intervals overlap."""
    end_a = start_a + timedelta(minutes=dur_a)
    end_b = start_b + timedelta(minutes=dur_b)
    return start_a < end_b and start_b < end_a


def find_conflicting_sessions(
    conn: sqlite3.Connection,
    scheduled_start: str,
    duration_minutes: int,
    exclude_session_id: int | None = None,
) -> list[dict]:
    """Return any non-cancelled study sessions in the DB that overlap with the given window."""
    target_start = parse_iso_datetime(scheduled_start)
    rows = conn.execute(
        "SELECT * FROM study_sessions WHERE status != 'Cancelled'"
    ).fetchall()

    conflicts = []
    for row in rows:
        if exclude_session_id is not None and row["id"] == exclude_session_id:
            continue
        existing_start = parse_iso_datetime(row["scheduled_start"])
        if intervals_overlap(target_start, duration_minutes, existing_start, row["duration_minutes"]):
            conflicts.append(dict(row))
    return conflicts
