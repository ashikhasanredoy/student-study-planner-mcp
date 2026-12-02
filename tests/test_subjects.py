"""Unit tests for Subject Management tools."""

from mcp.server.mcpserver import MCPServer
from tools.subject_tools import register_subject_tools


def _get_tools():
    mcp = MCPServer("test")
    register_subject_tools(mcp)
    return {t.name: t.fn for t in mcp._tool_manager.list_tools()}


def test_add_get_update_delete_subject():
    tools = _get_tools()

    res = tools["add_subject"](name="Financial Accounting", code="acc101", description="Basics")
    assert res["status"] == "success"
    assert res["subject"]["code"] == "ACC101"
    sid = res["subject"]["id"]

    # Duplicate code should fail gracefully
    dup = tools["add_subject"](name="Duplicate", code="ACC101")
    assert dup["status"] == "error"

    listed = tools["get_subjects"]()
    assert listed["count"] == 1

    upd = tools["update_subject"](subject_id=sid, description="Updated")
    assert upd["subject"]["description"] == "Updated"

    # Delete without confirm should ask for confirmation
    no_conf = tools["delete_subject"](subject_id=sid, confirm=False)
    assert no_conf["status"] == "confirmation_required"

    deleted = tools["delete_subject"](subject_id=sid, confirm=True)
    assert deleted["status"] == "success"
