"""
Reusable MCP Prompts for common student workflows.
"""

from typing import Any


def register_study_prompts(mcp: Any) -> None:
    """Register reusable study prompts on the given MCPServer instance."""

    @mcp.prompt()
    def create_weekly_study_plan(daily_hours: float = 2.0) -> str:
        """Guide the AI to build a balanced weekly study plan."""
        return (
            f"Please review my active subjects, pending assignments, and upcoming exams. "
            f"Then use generate_study_plan with {daily_hours} hours/day to propose a realistic "
            f"weekly study schedule. Present the preview to me before saving."
        )

    @mcp.prompt()
    def review_weekly_progress() -> str:
        """Guide the AI to summarize weekly study progress and generate a report."""
        return (
            "Please call get_study_progress and generate_weekly_report to summarize my "
            "completed topics, planned vs. actual study time, and subjects needing attention."
        )

    @mcp.prompt()
    def prepare_for_examination(subject_name: str) -> str:
        """Guide the AI to create an exam preparation plan for a specific subject."""
        return (
            f"I need to prepare for my upcoming {subject_name} examination. "
            "Check get_upcoming_exams and get_topics for this subject, then propose a "
            "realistic study plan using generate_study_plan."
        )

    @mcp.prompt()
    def review_pending_assignments() -> str:
        """Guide the AI to prioritize pending and overdue assignments."""
        return (
            "Please call get_pending_assignments and get_smart_reminders, then list my "
            "overdue and upcoming assignments ordered by urgency and deadline."
        )
