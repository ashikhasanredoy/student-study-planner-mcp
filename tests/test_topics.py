"""Unit tests for Topic Management tools."""

from mcp.server.mcpserver import MCPServer
from tools.subject_tools import register_subject_tools
from tools.topic_tools import register_topic_tools


def _get_tools():
    mcp = MCPServer("test")
    register_subject_tools(mcp)
    register_topic_tools(mcp)
    return {t.name: t.fn for t in mcp._tool_manager.list_tools()}


def test_topic_lifecycle():
    tools = _get_tools()
    sid = tools["add_subject"](name="Math", code="MTH101")["subject"]["id"]

    t1 = tools["add_topic"](subject_id=sid, name="Limits", estimated_minutes=45, display_order=1)
    assert t1["status"] == "success"
    tid = t1["topic"]["id"]

    upd = tools["update_topic_status"](topic_id=tid, status="Completed")
    assert upd["status"] == "success"
    assert upd["topic"]["status"] == "Completed"

    invalid = tools["update_topic_status"](topic_id=tid, status="InvalidStatus")
    assert invalid["status"] == "error"
