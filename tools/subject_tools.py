"""
Module 01: Subject Management MCP Tools.
"""

import logging
import sqlite3
from typing import Any

from database.database import db_session
from utils.date_helper import now_iso
from utils.validators import require_non_empty

logger = logging.getLogger("study-planner-mcp.tools.subjects")


def register_subject_tools(mcp: Any) -> None:
    """Register subject management tools on the given MCPServer instance."""

    @mcp.tool()
    def add_subject(
        name: str,
        code: str,
        description: str = "",
    ) -> dict[str, Any]:
        """Add a new academic subject (e.g., Financial Accounting, ACC101)."""
        try:
            clean_name = require_non_empty(name, "Subject name")
            clean_code = require_non_empty(code, "Subject code").upper()
            clean_desc = description.strip()
            now = now_iso()

            with db_session() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO subjects (name, code, description, is_archived, created_at, updated_at)
                    VALUES (?, ?, ?, 0, ?, ?)
                    """,
                    (clean_name, clean_code, clean_desc, now, now),
                )
                subject_id = cursor.lastrowid
                row = conn.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,)).fetchone()

            return {"status": "success", "subject": dict(row)}
        except sqlite3.IntegrityError:
            return {
                "status": "error",
                "message": f"A subject with code '{code.strip().upper()}' already exists.",
            }
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to add subject")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def get_subjects(include_archived: bool = False) -> dict[str, Any]:
        """List all academic subjects. Set include_archived=True to include archived subjects."""
        try:
            with db_session() as conn:
                if include_archived:
                    rows = conn.execute("SELECT * FROM subjects ORDER BY name ASC").fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM subjects WHERE is_archived = 0 ORDER BY name ASC"
                    ).fetchall()
            subjects = [dict(r) for r in rows]
            return {"status": "success", "count": len(subjects), "subjects": subjects}
        except Exception as exc:
            logger.exception("Failed to get subjects")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def update_subject(
        subject_id: int,
        name: str | None = None,
        code: str | None = None,
        description: str | None = None,
        is_archived: bool | None = None,
    ) -> dict[str, Any]:
        """Update an existing subject's name, code, description, or archive status."""
        try:
            with db_session() as conn:
                existing = conn.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,)).fetchone()
                if not existing:
                    return {"status": "error", "message": f"Subject with id {subject_id} not found."}

                new_name = require_non_empty(name, "Subject name") if name is not None else existing["name"]
                new_code = (
                    require_non_empty(code, "Subject code").upper()
                    if code is not None
                    else existing["code"]
                )
                new_desc = description.strip() if description is not None else existing["description"]
                new_archived = int(is_archived) if is_archived is not None else existing["is_archived"]
                now = now_iso()

                conn.execute(
                    """
                    UPDATE subjects
                    SET name = ?, code = ?, description = ?, is_archived = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (new_name, new_code, new_desc, new_archived, now, subject_id),
                )
                updated = conn.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,)).fetchone()
            return {"status": "success", "subject": dict(updated)}
        except sqlite3.IntegrityError:
            return {"status": "error", "message": f"Subject code '{code}' is already in use."}
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to update subject")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def delete_subject(subject_id: int, confirm: bool = False) -> dict[str, Any]:
        """
        Safely delete a subject and its related records.
        Requires confirm=True to prevent accidental deletion.
        """
        if not confirm:
            return {
                "status": "confirmation_required",
                "message": (
                    f"Deleting subject {subject_id} will also delete its topics, assignments, "
                    "examinations, and study sessions. Call again with confirm=True to proceed, "
                    "or use update_subject(is_archived=True) to archive it safely."
                ),
            }
        try:
            with db_session() as conn:
                existing = conn.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,)).fetchone()
                if not existing:
                    return {"status": "error", "message": f"Subject with id {subject_id} not found."}
                conn.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))
            return {
                "status": "success",
                "message": f"Subject '{existing['name']}' ({existing['code']}) deleted.",
            }
        except Exception as exc:
            logger.exception("Failed to delete subject")
            return {"status": "error", "message": f"Unexpected error: {exc}"}
