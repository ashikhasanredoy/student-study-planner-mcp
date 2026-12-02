"""Unit tests for Study Schedule and Conflict Detection."""

from mcp.server.mcpserver import MCPServer
from tools.subject_tools import register_subject_tools
from tools.schedule_tools import register_schedule_tools


def _get_tools():
    mcp = MCPServer("test")
    register_subject_tools(mcp)
    register_schedule_tools(mcp)
    return {t.name: t.fn for t in mcp._tool_manager.list_tools()}


def test_schedule_conflict_detection():
    tools = _get_tools()
    sid = tools["add_subject"](name="Biology", code="BIO101")["subject"]["id"]

    s1 = tools["create_study_session"](
        subject_id=sid,
        title="Cell Biology",
        scheduled_start="2026-12-10T10:00:00",
        duration_minutes=60,
    )
    assert s1["status"] == "success"

    # Overlapping session should be blocked
    s2 = tools["create_study_session"](
        subject_id=sid,
        title="Genetics",
        scheduled_start="2026-12-10T10:30:00",
        duration_minutes=60,
    )
    assert s2["status"] == "conflict"

    # Explicit allow_overlap=True should succeed
    s3 = tools["create_study_session"](
        subject_id=sid,
        title="Genetics",
        scheduled_start="2026-12-10T10:30:00",
        duration_minutes=60,
        allow_overlap=True,
    )
    assert s3["status"] == "success"
