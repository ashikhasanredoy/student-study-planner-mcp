"""
Module 04: Examination Management MCP Tools.
"""

import logging
from typing import Any

from database.database import db_session
from utils.date_helper import now_iso, parse_iso_date, today_date
from utils.validators import require_non_empty, validate_iso_date

logger = logging.getLogger("study-planner-mcp.tools.exams")


def register_exam_tools(mcp: Any) -> None:
    """Register examination management tools on the given MCPServer instance."""

    @mcp.tool()
    def add_exam(
        subject_id: int,
        name: str,
        exam_date: str,
        exam_type: str = "Final",
        notes: str = "",
    ) -> dict[str, Any]:
        """Add an examination for a subject (exam_date in YYYY-MM-DD format)."""
        try:
            clean_name = require_non_empty(name, "Examination name")
            clean_date = validate_iso_date(exam_date, "Examination date")
            clean_type = require_non_empty(exam_type, "Examination type")
            now = now_iso()

            with db_session() as conn:
                subj = conn.execute("SELECT id FROM subjects WHERE id = ?", (subject_id,)).fetchone()
                if not subj:
                    return {"status": "error", "message": f"Subject with id {subject_id} not found."}

                cursor = conn.execute(
                    """
                    INSERT INTO examinations (subject_id, name, exam_type, exam_date, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (subject_id, clean_name, clean_type, clean_date, notes.strip(), now, now),
                )
                row = conn.execute("SELECT * FROM examinations WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return {"status": "success", "examination": dict(row)}
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to add exam")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def get_upcoming_exams(
        subject_id: int | None = None,
        include_past: bool = False,
    ) -> dict[str, Any]:
        """List examinations with days_remaining calculated. By default returns only upcoming exams."""
        try:
            query = """
                SELECT e.*, s.name AS subject_name, s.code AS subject_code
                FROM examinations e
                JOIN subjects s ON e.subject_id = s.id
                WHERE 1=1
            """
            params: list[Any] = []
            if subject_id is not None:
                query += " AND e.subject_id = ?"
                params.append(subject_id)
            query += " ORDER BY e.exam_date ASC"

            with db_session() as conn:
                rows = conn.execute(query, params).fetchall()

            today = today_date()
            exams = []
            for r in rows:
                item = dict(r)
                days_rem = (parse_iso_date(item["exam_date"]) - today).days
                item["days_remaining"] = days_rem
                if not include_past and days_rem < 0:
                    continue
                exams.append(item)

            return {"status": "success", "count": len(exams), "examinations": exams}
        except Exception as exc:
            logger.exception("Failed to get exams")
            return {"status": "error", "message": f"Unexpected error: {exc}"}
