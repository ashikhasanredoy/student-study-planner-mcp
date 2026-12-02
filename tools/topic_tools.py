"""
Module 02: Topic and Chapter Management MCP Tools.
"""

import logging
import sqlite3
from typing import Any

from database.database import db_session
from database.models import TopicStatus
from utils.date_helper import now_iso
from utils.validators import require_non_empty, validate_positive_int

logger = logging.getLogger("study-planner-mcp.tools.topics")


def register_topic_tools(mcp: Any) -> None:
    """Register topic/chapter management tools on the given MCPServer instance."""

    @mcp.tool()
    def add_topic(
        subject_id: int,
        name: str,
        estimated_minutes: int = 60,
        display_order: int = 1,
    ) -> dict[str, Any]:
        """Add a chapter or topic to an existing subject."""
        try:
            clean_name = require_non_empty(name, "Topic name")
            est_mins = validate_positive_int(estimated_minutes, "Estimated minutes")
            order = validate_positive_int(display_order, "Display order")
            now = now_iso()

            with db_session() as conn:
                subj = conn.execute("SELECT id FROM subjects WHERE id = ?", (subject_id,)).fetchone()
                if not subj:
                    return {"status": "error", "message": f"Subject with id {subject_id} not found."}

                cursor = conn.execute(
                    """
                    INSERT INTO topics (subject_id, name, estimated_minutes, status, display_order, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (subject_id, clean_name, est_mins, TopicStatus.NOT_STARTED.value, order, now, now),
                )
                row = conn.execute("SELECT * FROM topics WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return {"status": "success", "topic": dict(row)}
        except sqlite3.IntegrityError:
            return {
                "status": "error",
                "message": f"Topic '{name.strip()}' already exists for subject {subject_id}.",
            }
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to add topic")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def get_topics(subject_id: int | None = None, status: str | None = None) -> dict[str, Any]:
        """List topics/chapters, optionally filtered by subject_id and/or status."""
        try:
            query = """
                SELECT t.*, s.name AS subject_name, s.code AS subject_code
                FROM topics t
                JOIN subjects s ON t.subject_id = s.id
                WHERE 1=1
            """
            params: list[Any] = []
            if subject_id is not None:
                query += " AND t.subject_id = ?"
                params.append(subject_id)
            if status is not None:
                valid_status = TopicStatus(status).value
                query += " AND t.status = ?"
                params.append(valid_status)
            query += " ORDER BY t.subject_id ASC, t.display_order ASC, t.id ASC"

            with db_session() as conn:
                rows = conn.execute(query, params).fetchall()
            topics = [dict(r) for r in rows]
            return {"status": "success", "count": len(topics), "topics": topics}
        except ValueError:
            valid = [s.value for s in TopicStatus]
            return {"status": "error", "message": f"Invalid status. Must be one of: {valid}"}
        except Exception as exc:
            logger.exception("Failed to get topics")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def update_topic_status(
        topic_id: int,
        status: str,
        estimated_minutes: int | None = None,
    ) -> dict[str, Any]:
        """Update a topic's completion status ('Not Started', 'In Progress', 'Completed') and optionally estimated_minutes."""
        try:
            valid_status = TopicStatus(status).value
            with db_session() as conn:
                existing = conn.execute("SELECT * FROM topics WHERE id = ?", (topic_id,)).fetchone()
                if not existing:
                    return {"status": "error", "message": f"Topic with id {topic_id} not found."}

                new_est = (
                    validate_positive_int(estimated_minutes, "Estimated minutes")
                    if estimated_minutes is not None
                    else existing["estimated_minutes"]
                )
                now = now_iso()
                conn.execute(
                    "UPDATE topics SET status = ?, estimated_minutes = ?, updated_at = ? WHERE id = ?",
                    (valid_status, new_est, now, topic_id),
                )
                updated = conn.execute("SELECT * FROM topics WHERE id = ?", (topic_id,)).fetchone()
            return {"status": "success", "topic": dict(updated)}
        except ValueError as exc:
            valid = [s.value for s in TopicStatus]
            return {"status": "error", "message": f"{exc}. Valid statuses: {valid}"}
        except Exception as exc:
            logger.exception("Failed to update topic status")
            return {"status": "error", "message": f"Unexpected error: {exc}"}
