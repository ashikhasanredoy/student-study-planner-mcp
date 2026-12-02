"""
Module 07: Simple, deterministic Study Plan Generator.
"""

from datetime import date, datetime, time, timedelta
from typing import Any

from config.settings import TIMEZONE
from database.database import db_session
from database.models import TopicStatus
from services.scheduling import find_conflicting_sessions
from utils.date_helper import now_iso, parse_iso_date, today_date


def _parse_time(time_str: str) -> time:
    """Convert 'HH:MM' into a time object."""
    parts = time_str.strip().split(":")
    if len(parts) != 2:
        raise ValueError("preferred_start_time must be in HH:MM format (e.g., '18:00').")
    return time(hour=int(parts[0]), minute=int(parts[1]))


def _find_deadline(
    conn: Any, subject_id: int, target_date: str | None, exam_id: int | None, today: date
) -> tuple[date | None, dict | None, str | None]:
    """Find the target deadline date from exam_id, target_date, or the next upcoming exam."""
    if exam_id is not None:
        exam = conn.execute(
            "SELECT * FROM examinations WHERE id = ? AND subject_id = ?", (exam_id, subject_id)
        ).fetchone()
        if not exam:
            return None, None, f"Examination {exam_id} not found for subject {subject_id}."
        return parse_iso_date(exam["exam_date"]), dict(exam), None

    if target_date is not None:
        return parse_iso_date(target_date), None, None

    exam = conn.execute(
        "SELECT * FROM examinations WHERE subject_id = ? AND exam_date >= ? ORDER BY exam_date ASC LIMIT 1",
        (subject_id, today.isoformat()),
    ).fetchone()
    if exam:
        return parse_iso_date(exam["exam_date"]), dict(exam), None

    return None, None, "No target_date provided and no upcoming examination found."


def build_study_plan(
    subject_id: int,
    daily_hours: float,
    preferred_start_time: str = "18:00",
    target_date: str | None = None,
    exam_id: int | None = None,
    include_revision: bool = True,
) -> dict[str, Any]:
    """Generate a conflict-free study plan preview without saving it."""
    if daily_hours <= 0 or daily_hours > 16:
        return {"status": "error", "message": "daily_hours must be between 0.5 and 16."}

    pref_time = _parse_time(preferred_start_time)
    daily_minutes = int(round(daily_hours * 60))
    today = today_date()

    with db_session() as conn:
        subj = conn.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,)).fetchone()
        if not subj:
            return {"status": "error", "message": f"Subject with id {subject_id} not found."}

        deadline_date, exam_info, err = _find_deadline(conn, subject_id, target_date, exam_id, today)
        if err:
            return {"status": "error", "message": err}

        start_day = today + timedelta(days=1)
        last_day = deadline_date - timedelta(days=1)
        if last_day < start_day:
            if deadline_date < today:
                return {"status": "error", "message": f"Target date {deadline_date.isoformat()} is in the past."}
            start_day, last_day = today, deadline_date

        available_days = (last_day - start_day).days + 1
        topics = conn.execute(
            "SELECT * FROM topics WHERE subject_id = ? AND status != ? ORDER BY display_order ASC, id ASC",
            (subject_id, TopicStatus.COMPLETED.value),
        ).fetchall()
        if not topics:
            return {"status": "error", "message": f"No uncompleted topics found for '{subj['name']}'."}

        needed_mins = sum(t["estimated_minutes"] for t in topics)
        rev_mins = min(daily_minutes, 60) if (include_revision and available_days >= 2) else 0
        total_needed = needed_mins + rev_mins
        total_available = available_days * daily_minutes

        if total_needed > total_available:
            return {
                "status": "insufficient_time",
                "message": (
                    f"Need {round(total_needed / 60, 1)}h, but only "
                    f"{round(total_available / 60, 1)}h available across {available_days} day(s)."
                ),
            }

        proposed_sessions: list[dict[str, Any]] = []
        current_day = start_day

        for topic in topics:
            remaining = topic["estimated_minutes"]
            while remaining > 0 and current_day <= last_day:
                chunk = min(remaining, daily_minutes)
                dt = datetime.combine(current_day, pref_time, tzinfo=TIMEZONE)
                while find_conflicting_sessions(conn, dt.isoformat(timespec="seconds"), chunk):
                    dt += timedelta(minutes=30)

                proposed_sessions.append(
                    {
                        "subject_id": subject_id,
                        "topic_id": topic["id"],
                        "title": f"Study: {topic['name']}",
                        "scheduled_start": dt.isoformat(timespec="seconds"),
                        "duration_minutes": chunk,
                        "notes": f"Planned for {subj['code']}",
                    }
                )
                remaining -= chunk
                current_day += timedelta(days=1)

        if rev_mins > 0:
            rev_dt = datetime.combine(min(current_day, last_day), pref_time, tzinfo=TIMEZONE)
            proposed_sessions.append(
                {
                    "subject_id": subject_id,
                    "topic_id": None,
                    "title": f"Revision: {subj['name']}",
                    "scheduled_start": rev_dt.isoformat(timespec="seconds"),
                    "duration_minutes": rev_mins,
                    "notes": "Final revision before exam/deadline",
                }
            )

    return {
        "status": "preview",
        "message": f"Generated {len(proposed_sessions)} session(s). Call save_study_plan(confirm=True) to save.",
        "subject": dict(subj),
        "examination": exam_info,
        "proposed_sessions": proposed_sessions,
    }


def persist_study_plan(sessions: list[dict[str, Any]]) -> dict[str, Any]:
    """Save a confirmed list of proposed study sessions to the database."""
    now = now_iso()
    saved_ids = []
    with db_session() as conn:
        for s in sessions:
            conflicts = find_conflicting_sessions(conn, s["scheduled_start"], s["duration_minutes"])
            if conflicts:
                return {"status": "conflict", "message": f"Conflict for '{s['title']}' at {s['scheduled_start']}."}

        for s in sessions:
            cursor = conn.execute(
                """
                INSERT INTO study_sessions
                (subject_id, topic_id, title, scheduled_start, duration_minutes, status, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'Scheduled', ?, ?, ?)
                """,
                (s["subject_id"], s.get("topic_id"), s["title"], s["scheduled_start"], s["duration_minutes"], s.get("notes", ""), now, now),
            )
            saved_ids.append(cursor.lastrowid)
    return {"status": "success", "saved_count": len(saved_ids), "session_ids": saved_ids}
