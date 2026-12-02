"""Unit tests for Examination Management tools."""

from mcp.server.mcpserver import MCPServer
from tools.subject_tools import register_subject_tools
from tools.exam_tools import register_exam_tools


def _get_tools():
    mcp = MCPServer("test")
    register_subject_tools(mcp)
    register_exam_tools(mcp)
    return {t.name: t.fn for t in mcp._tool_manager.list_tools()}


def test_exam_creation_and_listing():
    tools = _get_tools()
    sid = tools["add_subject"](name="Physics", code="PHY101")["subject"]["id"]

    e1 = tools["add_exam"](subject_id=sid, name="Midterm", exam_date="2099-05-01")
    assert e1["status"] == "success"

    upcoming = tools["get_upcoming_exams"](subject_id=sid)
    assert upcoming["count"] == 1
    assert upcoming["examinations"][0]["days_remaining"] > 0
