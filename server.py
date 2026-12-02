"""
Student Study Planner MCP Server
Entry point for the FastMCP server.
"""

import logging
import sys
from mcp.server.mcpserver import MCPServer

from database.database import init_db
from tools.subject_tools import register_subject_tools
from tools.topic_tools import register_topic_tools
from tools.assignment_tools import register_assignment_tools
from tools.exam_tools import register_exam_tools
from tools.schedule_tools import register_schedule_tools
from tools.progress_tools import register_progress_tools
from tools.planner_tools import register_planner_tools
from resources.planner_resources import register_planner_resources
from prompts.study_prompts import register_study_prompts

# Configure logging to stderr (NEVER print to stdout in a STDIO MCP server,
# because stdout is reserved for JSON-RPC protocol messages).
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("study-planner-mcp")

# Initialize the MCP server
mcp = MCPServer("Student Study Planner")

# Ensure database tables exist on startup
init_db()

# Register tool modules
register_subject_tools(mcp)
register_topic_tools(mcp)
register_assignment_tools(mcp)
register_exam_tools(mcp)
register_schedule_tools(mcp)
register_progress_tools(mcp)
register_planner_tools(mcp)
register_planner_resources(mcp)
register_study_prompts(mcp)


@mcp.tool()
def health_check() -> dict[str, str]:
    """Verify that the Student Study Planner MCP server is running and responsive."""
    logger.info("health_check tool called")
    return {
        "status": "ok",
        "server": "Student Study Planner MCP",
        "message": "Server is running and ready.",
    }


if __name__ == "__main__":
    logger.info("Starting Student Study Planner MCP server...")
    mcp.run(transport="stdio")
