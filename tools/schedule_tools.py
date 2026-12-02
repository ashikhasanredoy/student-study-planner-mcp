"""
Module 05: Daily and Weekly Study Schedule MCP Tools.
"""

import logging
from typing import Any

from database.database import db_session
from database.models import SessionStatus
from services.scheduling import find_conflicting_sessions
from utils.date_helper import now_iso, parse_iso_date, parse_iso_datetime, today_date, week_bounds
from utils.validators import require_non_empty, validate_iso_datetime, validate_positive_int

logger = logging.getLogger("study-planner-mcp.tools.schedule")


def register_schedule_tools(mcp: Any) -> None:
    """Register study schedule management tools on the given MCPServer instance."""

    @mcp.tool()
    def create_study_session(
        subject_id: int,
        title: str,
        scheduled_start: str,
        duration_minutes: int = 60,
        topic_id: int | None = None,
        notes: str = "",
        allow_overlap: bool = False,
    ) -> dict[str, Any]:
        """
        Create a study session. scheduled_start must be ISO-8601 (e.g. '2026-12-05T14:00:00').
        Prevents overlapping sessions unless allow_overlap=True.
        """
        try:
            clean_title = require_non_empty(title, "Session title")
            clean_start = validate_iso_datetime(scheduled_start, "Scheduled start")
            dur = validate_positive_int(duration_minutes, "Duration minutes")
            now = now_iso()

            with db_session() as conn:
                if not conn.execute("SELECT id FROM subjects WHERE id = ?", (subject_id,)).fetchone():
                    return {"status": "error", "message": f"Subject with id {subject_id} not found."}
                if topic_id is not None:
                    if not conn.execute("SELECT id FROM topics WHERE id = ?", (topic_id,)).fetchone():
                        return {"status": "error", "message": f"Topic with id {topic_id} not found."}

                if not allow_overlap:
                    conflicts = find_conflicting_sessions(conn, clean_start, dur)
                    if conflicts:
                        return {
                            "status": "conflict",
                            "message": "This session overlaps with existing scheduled session(s). Set allow_overlap=True to override.",
                            "conflicts": conflicts,
                        }

                cursor = conn.execute(
                    """
                    INSERT INTO study_sessions
                    (subject_id, topic_id, title, scheduled_start, duration_minutes, status, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        subject_id,
                        topic_id,
                        clean_title,
                        clean_start,
                        dur,
                        SessionStatus.SCHEDULED.value,
                        notes.strip(),
                        now,
                        now,
                    ),
                )
                row = conn.execute("SELECT * FROM study_sessions WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return {"status": "success", "session": dict(row)}
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to create study session")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def get_today_schedule() -> dict[str, Any]:
        """View all study sessions scheduled for today."""
        try:
            today = today_date()
            with db_session() as conn:
                rows = conn.execute(
                    """
                    SELECT ss.*, s.name AS subject_name, s.code AS subject_code
                    FROM study_sessions ss
                    JOIN subjects s ON ss.subject_id = s.id
                    ORDER BY ss.scheduled_start ASC
                    """
                ).fetchall()

            today_sessions = [
                dict(r) for r in rows if parse_iso_datetime(r["scheduled_start"]).date() == today
            ]
            return {
                "status": "success",
                "date": today.isoformat(),
                "count": len(today_sessions),
                "sessions": today_sessions,
            }
        except Exception as exc:
            logger.exception("Failed to get today's schedule")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def get_weekly_schedule(reference_date: str | None = None) -> dict[str, Any]:
        """View all study sessions for the week containing reference_date (defaults to current week)."""
        try:
            ref = parse_iso_date(reference_date) if reference_date else today_date()
            monday, sunday = week_bounds(ref)

            with db_session() as conn:
                rows = conn.execute(
                    """
                    SELECT ss.*, s.name AS subject_name, s.code AS subject_code
                    FROM study_sessions ss
                    JOIN subjects s ON ss.subject_id = s.id
                    ORDER BY ss.scheduled_start ASC
                    """
                ).fetchall()

            weekly = [
                dict(r)
                for r in rows
                if monday <= parse_iso_datetime(r["scheduled_start"]).date() <= sunday
            ]
            return {
                "status": "success",
                "week_start": monday.isoformat(),
                "week_end": sunday.isoformat(),
                "count": len(weekly),
                "sessions": weekly,
            }
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to get weekly schedule")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def update_study_session(
        session_id: int,
        title: str | None = None,
        scheduled_start: str | None = None,
        duration_minutes: int | None = None,
        status: str | None = None,
        notes: str | None = None,
        allow_overlap: bool = False,
    ) -> dict[str, Any]:
        """Update or reschedule a study session."""
        try:
            with db_session() as conn:
                existing = conn.execute(
                    "SELECT * FROM study_sessions WHERE id = ?", (session_id,)
                ).fetchone()
                if not existing:
                    return {"status": "error", "message": f"Study session with id {session_id} not found."}

                new_title = require_non_empty(title, "Title") if title is not None else existing["title"]
                new_start = (
                    validate_iso_datetime(scheduled_start, "Scheduled start")
                    if scheduled_start is not None
                    else existing["scheduled_start"]
                )
                new_dur = (
                    validate_positive_int(duration_minutes, "Duration minutes")
                    if duration_minutes is not None
                    else existing["duration_minutes"]
                )
                new_status = (
                    SessionStatus(status).value if status is not None else existing["status"]
                )
                new_notes = notes.strip() if notes is not None else existing["notes"]

                if not allow_overlap and new_status != SessionStatus.CANCELLED.value:
                    conflicts = find_conflicting_sessions(
                        conn, new_start, new_dur, exclude_session_id=session_id
                    )
                    if conflicts:
                        return {
                            "status": "conflict",
                            "message": "Updated time overlaps with existing session(s).",
                            "conflicts": conflicts,
                        }

                now = now_iso()
                conn.execute(
                    """
                    UPDATE study_sessions
                    SET title = ?, scheduled_start = ?, duration_minutes = ?, status = ?, notes = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (new_title, new_start, new_dur, new_status, new_notes, now, session_id),
                )
                updated = conn.execute(
                    "SELECT * FROM study_sessions WHERE id = ?", (session_id,)
                ).fetchone()
            return {"status": "success", "session": dict(updated)}
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to update study session")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def complete_study_session(
        session_id: int,
        actual_minutes: int | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        """Mark a study session as Completed and record actual_minutes studied."""
        try:
            with db_session() as conn:
                existing = conn.execute(
                    "SELECT * FROM study_sessions WHERE id = ?", (session_id,)
                ).fetchone()
                if not existing:
                    return {"status": "error", "message": f"Study session with id {session_id} not found."}

                mins = (
                    validate_positive_int(actual_minutes, "Actual minutes")
                    if actual_minutes is not None
                    else existing["duration_minutes"]
                )
                new_notes = notes.strip() if notes is not None else existing["notes"]
                now = now_iso()
                conn.execute(
                    """
                    UPDATE study_sessions
                    SET status = ?, actual_minutes = ?, notes = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (SessionStatus.COMPLETED.value, mins, new_notes, now, session_id),
                )
                updated = conn.execute(
                    "SELECT * FROM study_sessions WHERE id = ?", (session_id,)
                ).fetchone()
            return {"status": "success", "session": dict(updated)}
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to complete study session")
            return {"status": "error", "message": f"Unexpected error: {exc}"}
