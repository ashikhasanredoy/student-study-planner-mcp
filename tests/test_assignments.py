"""Unit tests for Assignment Management tools."""

from mcp.server.mcpserver import MCPServer
from tools.subject_tools import register_subject_tools
from tools.assignment_tools import register_assignment_tools


def _get_tools():
    mcp = MCPServer("test")
    register_subject_tools(mcp)
    register_assignment_tools(mcp)
    return {t.name: t.fn for t in mcp._tool_manager.list_tools()}


def test_assignment_lifecycle():
    tools = _get_tools()
    sid = tools["add_subject"](name="CS", code="CS101")["subject"]["id"]

    a1 = tools["add_assignment"](
        subject_id=sid, title="Lab 1", deadline="2020-01-01", priority="High"
    )
    assert a1["status"] == "success"
    aid = a1["assignment"]["id"]

    overdue = tools["get_pending_assignments"](only_overdue=True)
    assert overdue["count"] == 1
    assert overdue["assignments"][0]["is_overdue"] is True

    done = tools["complete_assignment"](assignment_id=aid)
    assert done["assignment"]["status"] == "Completed"
    assert tools["get_pending_assignments"]()["count"] == 0
