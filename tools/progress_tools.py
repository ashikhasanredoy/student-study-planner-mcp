"""
Module 06 & 08: Study Progress Tracking and Smart Reminders MCP Tools.
"""

import logging
from typing import Any

from database.database import db_session
from database.models import AssignmentStatus, SessionStatus, TopicStatus
from services.report_generator import export_weekly_report_pdf
from utils.date_helper import parse_iso_date, parse_iso_datetime, today_date, week_bounds

logger = logging.getLogger("study-planner-mcp.tools.progress")


def register_progress_tools(mcp: Any) -> None:
    """Register progress tracking and smart reminder tools on the given MCPServer instance."""

    @mcp.tool()
    def get_study_progress(subject_id: int | None = None) -> dict[str, Any]:
        """
        Calculate subject-wise and overall academic progress from actual database records:
        completed topics, completed study sessions, planned vs actual minutes, and subjects needing attention.
        """
        try:
            with db_session() as conn:
                if subject_id is not None:
                    subjects = conn.execute(
                        "SELECT * FROM subjects WHERE id = ?", (subject_id,)
                    ).fetchall()
                    if not subjects:
                        return {"status": "error", "message": f"Subject with id {subject_id} not found."}
                else:
                    subjects = conn.execute(
                        "SELECT * FROM subjects WHERE is_archived = 0 ORDER BY name ASC"
                    ).fetchall()

                subject_reports = []
                total_topics_all = 0
                completed_topics_all = 0
                planned_mins_all = 0
                actual_mins_all = 0

                for subj in subjects:
                    sid = subj["id"]
                    topics = conn.execute(
                        "SELECT status FROM topics WHERE subject_id = ?", (sid,)
                    ).fetchall()
                    t_total = len(topics)
                    t_done = sum(1 for t in topics if t["status"] == TopicStatus.COMPLETED.value)
                    t_pct = round((t_done / t_total) * 100, 1) if t_total > 0 else 0.0

                    sessions = conn.execute(
                        "SELECT status, duration_minutes, actual_minutes FROM study_sessions WHERE subject_id = ?",
                        (sid,),
                    ).fetchall()
                    s_total = len(sessions)
                    s_done = sum(1 for s in sessions if s["status"] == SessionStatus.COMPLETED.value)
                    planned_mins = sum(s["duration_minutes"] for s in sessions)
                    actual_mins = sum(
                        (s["actual_minutes"] if s["actual_minutes"] is not None else s["duration_minutes"])
                        for s in sessions
                        if s["status"] == SessionStatus.COMPLETED.value
                    )

                    total_topics_all += t_total
                    completed_topics_all += t_done
                    planned_mins_all += planned_mins
                    actual_mins_all += actual_mins

                    subject_reports.append(
                        {
                            "subject_id": sid,
                            "subject_name": subj["name"],
                            "subject_code": subj["code"],
                            "topics_total": t_total,
                            "topics_completed": t_done,
                            "topic_completion_percent": t_pct,
                            "sessions_total": s_total,
                            "sessions_completed": s_done,
                            "planned_minutes": planned_mins,
                            "actual_minutes": actual_mins,
                        }
                    )

                overall_pct = (
                    round((completed_topics_all / total_topics_all) * 100, 1)
                    if total_topics_all > 0
                    else 0.0
                )
                needs_attention = [
                    r["subject_name"]
                    for r in subject_reports
                    if r["topics_total"] > 0 and r["topic_completion_percent"] < 50.0
                ]

                return {
                    "status": "success",
                    "overall": {
                        "total_subjects": len(subject_reports),
                        "total_topics": total_topics_all,
                        "completed_topics": completed_topics_all,
                        "overall_completion_percent": overall_pct,
                        "total_planned_minutes": planned_mins_all,
                        "total_actual_minutes": actual_mins_all,
                        "subjects_needing_attention": needs_attention,
                    },
                    "subjects": subject_reports,
                }
        except Exception as exc:
            logger.exception("Failed to calculate study progress")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def get_smart_reminders(days_ahead: int = 7) -> dict[str, Any]:
        """
        Identify upcoming assignment deadlines, overdue assignments, approaching exams,
        and upcoming/uncompleted study sessions within the next `days_ahead` days.
        """
        try:
            today = today_date()
            with db_session() as conn:
                assignments = conn.execute(
                    """
                    SELECT a.*, s.name AS subject_name, s.code AS subject_code
                    FROM assignments a
                    JOIN subjects s ON a.subject_id = s.id
                    WHERE a.status != ?
                    ORDER BY a.deadline ASC
                    """,
                    (AssignmentStatus.COMPLETED.value,),
                ).fetchall()

                exams = conn.execute(
                    """
                    SELECT e.*, s.name AS subject_name, s.code AS subject_code
                    FROM examinations e
                    JOIN subjects s ON e.subject_id = s.id
                    ORDER BY e.exam_date ASC
                    """
                ).fetchall()

                sessions = conn.execute(
                    """
                    SELECT ss.*, s.name AS subject_name, s.code AS subject_code
                    FROM study_sessions ss
                    JOIN subjects s ON ss.subject_id = s.id
                    WHERE ss.status = ?
                    ORDER BY ss.scheduled_start ASC
                    """,
                    (SessionStatus.SCHEDULED.value,),
                ).fetchall()

            overdue_assignments = []
            upcoming_assignments = []
            for a in assignments:
                item = dict(a)
                diff = (parse_iso_date(item["deadline"]) - today).days
                item["days_remaining"] = diff
                if diff < 0:
                    overdue_assignments.append(item)
                elif diff <= days_ahead:
                    upcoming_assignments.append(item)

            approaching_exams = []
            for e in exams:
                item = dict(e)
                diff = (parse_iso_date(item["exam_date"]) - today).days
                item["days_remaining"] = diff
                if 0 <= diff <= days_ahead:
                    approaching_exams.append(item)

            upcoming_sessions = [dict(s) for s in sessions]

            return {
                "status": "success",
                "as_of": today.isoformat(),
                "days_ahead": days_ahead,
                "overdue_assignments": overdue_assignments,
                "upcoming_assignments": upcoming_assignments,
                "approaching_exams": approaching_exams,
                "scheduled_study_sessions": upcoming_sessions,
            }
        except Exception as exc:
            logger.exception("Failed to get smart reminders")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def generate_weekly_report(
        reference_date: str | None = None,
        export_pdf: bool = True,
    ) -> dict[str, Any]:
        """Generate a weekly study report and optionally export it to a PDF file."""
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

            weekly_sessions = [
                dict(r)
                for r in rows
                if monday <= parse_iso_datetime(r["scheduled_start"]).date() <= sunday
            ]
            completed = [s for s in weekly_sessions if s["status"] == SessionStatus.COMPLETED.value]
            planned_mins = sum(s["duration_minutes"] for s in weekly_sessions)
            actual_mins = sum(
                (s["actual_minutes"] if s["actual_minutes"] is not None else s["duration_minutes"])
                for s in completed
            )

            report_data = {
                "status": "success",
                "week_start": monday.isoformat(),
                "week_end": sunday.isoformat(),
                "summary": {
                    "total_sessions": len(weekly_sessions),
                    "completed_sessions": len(completed),
                    "planned_minutes": planned_mins,
                    "actual_minutes": actual_mins,
                },
                "sessions": weekly_sessions,
            }

            if export_pdf:
                pdf_path = export_weekly_report_pdf(report_data)
                report_data["pdf_path"] = str(pdf_path)

            return report_data
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to generate weekly report")
            return {"status": "error", "message": f"Unexpected error: {exc}"}