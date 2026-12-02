"""
Module 03: Assignment Management MCP Tools.
"""

import logging
from typing import Any

from database.database import db_session
from database.models import AssignmentPriority, AssignmentStatus
from utils.date_helper import now_iso, parse_iso_date, today_date
from utils.validators import require_non_empty, validate_iso_date

logger = logging.getLogger("study-planner-mcp.tools.assignments")


def register_assignment_tools(mcp: Any) -> None:
    """Register assignment management tools on the given MCPServer instance."""

    @mcp.tool()
    def add_assignment(
        subject_id: int,
        title: str,
        deadline: str,
        description: str = "",
        priority: str = "Medium",
    ) -> dict[str, Any]:
        """Create a new assignment with a deadline (YYYY-MM-DD) and priority (Low, Medium, High, Urgent)."""
        try:
            clean_title = require_non_empty(title, "Assignment title")
            clean_deadline = validate_iso_date(deadline, "Deadline")
            valid_priority = AssignmentPriority(priority).value
            now = now_iso()

            with db_session() as conn:
                subj = conn.execute("SELECT id FROM subjects WHERE id = ?", (subject_id,)).fetchone()
                if not subj:
                    return {"status": "error", "message": f"Subject with id {subject_id} not found."}

                cursor = conn.execute(
                    """
                    INSERT INTO assignments (subject_id, title, description, deadline, priority, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        subject_id,
                        clean_title,
                        description.strip(),
                        clean_deadline,
                        valid_priority,
                        AssignmentStatus.PENDING.value,
                        now,
                        now,
                    ),
                )
                row = conn.execute("SELECT * FROM assignments WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return {"status": "success", "assignment": dict(row)}
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to add assignment")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def get_assignments(
        subject_id: int | None = None,
        status: str | None = None,
        include_overdue_flag: bool = True,
    ) -> dict[str, Any]:
        """List assignments, optionally filtered by subject_id and/or status."""
        try:
            query = """
                SELECT a.*, s.name AS subject_name, s.code AS subject_code
                FROM assignments a
                JOIN subjects s ON a.subject_id = s.id
                WHERE 1=1
            """
            params: list[Any] = []
            if subject_id is not None:
                query += " AND a.subject_id = ?"
                params.append(subject_id)
            if status is not None:
                valid_status = AssignmentStatus(status).value
                query += " AND a.status = ?"
                params.append(valid_status)
            query += " ORDER BY a.deadline ASC, a.id ASC"

            with db_session() as conn:
                rows = conn.execute(query, params).fetchall()

            today = today_date()
            assignments = []
            for r in rows:
                item = dict(r)
                if include_overdue_flag:
                    is_done = item["status"] == AssignmentStatus.COMPLETED.value
                    item["is_overdue"] = (not is_done) and (parse_iso_date(item["deadline"]) < today)
                assignments.append(item)

            return {"status": "success", "count": len(assignments), "assignments": assignments}
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to get assignments")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def get_pending_assignments(only_overdue: bool = False) -> dict[str, Any]:
        """List all uncompleted assignments (Pending or In Progress). Set only_overdue=True for overdue ones."""
        try:
            with db_session() as conn:
                rows = conn.execute(
                    """
                    SELECT a.*, s.name AS subject_name, s.code AS subject_code
                    FROM assignments a
                    JOIN subjects s ON a.subject_id = s.id
                    WHERE a.status != ?
                    ORDER BY a.deadline ASC
                    """,
                    (AssignmentStatus.COMPLETED.value,),
                ).fetchall()

            today = today_date()
            results = []
            for r in rows:
                item = dict(r)
                overdue = parse_iso_date(item["deadline"]) < today
                item["is_overdue"] = overdue
                if only_overdue and not overdue:
                    continue
                results.append(item)

            return {"status": "success", "count": len(results), "assignments": results}
        except Exception as exc:
            logger.exception("Failed to get pending assignments")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def update_assignment(
        assignment_id: int,
        title: str | None = None,
        description: str | None = None,
        deadline: str | None = None,
        priority: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        """Update an assignment's title, description, deadline, priority, or status."""
        try:
            with db_session() as conn:
                existing = conn.execute(
                    "SELECT * FROM assignments WHERE id = ?", (assignment_id,)
                ).fetchone()
                if not existing:
                    return {"status": "error", "message": f"Assignment with id {assignment_id} not found."}

                new_title = require_non_empty(title, "Title") if title is not None else existing["title"]
                new_desc = description.strip() if description is not None else existing["description"]
                new_deadline = (
                    validate_iso_date(deadline, "Deadline")
                    if deadline is not None
                    else existing["deadline"]
                )
                new_priority = (
                    AssignmentPriority(priority).value
                    if priority is not None
                    else existing["priority"]
                )
                new_status = (
                    AssignmentStatus(status).value
                    if status is not None
                    else existing["status"]
                )
                now = now_iso()

                conn.execute(
                    """
                    UPDATE assignments
                    SET title = ?, description = ?, deadline = ?, priority = ?, status = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (new_title, new_desc, new_deadline, new_priority, new_status, now, assignment_id),
                )
                updated = conn.execute(
                    "SELECT * FROM assignments WHERE id = ?", (assignment_id,)
                ).fetchone()
            return {"status": "success", "assignment": dict(updated)}
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to update assignment")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def complete_assignment(assignment_id: int) -> dict[str, Any]:
        """Mark an assignment as Completed."""
        return update_assignment(assignment_id=assignment_id, status=AssignmentStatus.COMPLETED.value)
