"""
Module 07: AI Study Plan Generator MCP Tools.
"""

import logging
from typing import Any

from services.study_planner import build_study_plan, persist_study_plan

logger = logging.getLogger("study-planner-mcp.tools.planner")


def register_planner_tools(mcp: Any) -> None:
    """Register study plan generation and saving tools on the given MCPServer instance."""

    @mcp.tool()
    def generate_study_plan(
        subject_id: int,
        daily_hours: float = 2.0,
        preferred_start_time: str = "18:00",
        target_date: str | None = None,
        exam_id: int | None = None,
        include_revision: bool = True,
    ) -> dict[str, Any]:
        """
        Generate a realistic, conflict-free study plan preview for a subject.
        Does NOT save to the database; present the preview to the user and call save_study_plan to confirm.
        """
        try:
            return build_study_plan(
                subject_id=subject_id,
                daily_hours=daily_hours,
                preferred_start_time=preferred_start_time,
                target_date=target_date,
                exam_id=exam_id,
                include_revision=include_revision,
            )
        except ValueError as exc:
            return {"status": "error", "message": str(exc)}
        except Exception as exc:
            logger.exception("Failed to generate study plan")
            return {"status": "error", "message": f"Unexpected error: {exc}"}

    @mcp.tool()
    def save_study_plan(
        sessions: list[dict[str, Any]],
        confirm: bool = False,
    ) -> dict[str, Any]:
        """
        Save a previously generated study plan to the database.
        Requires confirm=True so existing schedules are never silently modified.
        """
        if not confirm:
            return {
                "status": "confirmation_required",
                "message": "Please confirm with the user before saving, then call save_study_plan(sessions=..., confirm=True).",
            }
        try:
            if not sessions:
                return {"status": "error", "message": "sessions list cannot be empty."}
            return persist_study_plan(sessions)
        except Exception as exc:
            logger.exception("Failed to save study plan")
            return {"status": "error", "message": f"Unexpected error: {exc}"}
