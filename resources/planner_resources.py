"""
MCP Resources for read-only academic context.
"""

import json
from typing import Any

from database.database import db_session
from database.models import AssignmentStatus
from utils.date_helper import parse_iso_date, parse_iso_datetime, today_date


def register_planner_resources(mcp: Any) -> None:
    """Register planner:// resources on the given MCPServer instance."""

    @mcp.resource("planner://overview")
    def get_overview_resource() -> str:
        """High-level summary of subjects, pending assignments, and upcoming exams."""
        with db_session() as conn:
            subj_count = conn.execute("SELECT COUNT(*) FROM subjects WHERE is_archived = 0").fetchone()[0]
            topic_count = conn.execute("SELECT COUNT(*) FROM topics").fetchone()[0]
            pending_assign = conn.execute(
                "SELECT COUNT(*) FROM assignments WHERE status != ?",
                (AssignmentStatus.COMPLETED.value,),
            ).fetchone()[0]
            upcoming_exams = conn.execute(
                "SELECT COUNT(*) FROM examinations WHERE exam_date >= ?",
                (today_date().isoformat(),),
            ).fetchone()[0]
        return json.dumps(
            {
                "active_subjects": subj_count,
                "total_topics": topic_count,
                "pending_assignments": pending_assign,
                "upcoming_exams": upcoming_exams,
            },
            indent=2,
        )

    @mcp.resource("planner://subjects")
    def get_subjects_resource() -> str:
        """List of all active subjects."""
        with db_session() as conn:
            rows = conn.execute("SELECT * FROM subjects WHERE is_archived = 0 ORDER BY name ASC").fetchall()
        return json.dumps([dict(r) for r in rows], indent=2)

    @mcp.resource("planner://today")
    def get_today_resource() -> str:
        """Today's scheduled study sessions."""
        today = today_date()
        with db_session() as conn:
            rows = conn.execute("SELECT * FROM study_sessions ORDER BY scheduled_start ASC").fetchall()
        sessions = [dict(r) for r in rows if parse_iso_datetime(r["scheduled_start"]).date() == today]
        return json.dumps(sessions, indent=2)

    @mcp.resource("planner://upcoming-exams")
    def get_upcoming_exams_resource() -> str:
        """Upcoming examinations."""
        today = today_date()
        with db_session() as conn:
            rows = conn.execute("SELECT * FROM examinations ORDER BY exam_date ASC").fetchall()
        exams = [dict(r) for r in rows if parse_iso_date(r["exam_date"]) >= today]
        return json.dumps(exams, indent=2)

    @mcp.resource("planner://pending-assignments")
    def get_pending_assignments_resource() -> str:
        """All pending or in-progress assignments."""
        with db_session() as conn:
            rows = conn.execute(
                "SELECT * FROM assignments WHERE status != ? ORDER BY deadline ASC",
                (AssignmentStatus.COMPLETED.value,),
            ).fetchall()
        return json.dumps([dict(r) for r in rows], indent=2)
