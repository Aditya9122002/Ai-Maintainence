"""Our own MCP servers: python -m maintenance_agent.mcp_servers evidence | workorders

They are separate so that a client can be given evidence without being able to create drafts.
There is deliberately no approve tool.
"""

import sys
from functools import cache

from mcp.server import MCPServer

from maintenance_agent import sql_tool
from maintenance_agent.approvals import create_draft
from maintenance_agent.db import connect_app
from maintenance_agent.versions import build_index, search_tool

evidence = MCPServer("maintenance-evidence")
workorders = MCPServer("maintenance-workorders")


@cache
def _search():
    return search_tool(build_index(), k=4)


@evidence.tool()
def search_manuals(question: str) -> str:
    """Search equipment manuals for general guidance. Returns passages with their page."""
    return _search()(question)


@evidence.tool()
def describe_records() -> str:
    """Show the tables and columns that query_records can use."""
    return sql_tool.SCHEMA


@evidence.tool()
def query_records(query: str) -> list[dict]:
    """Run one read-only SELECT on equipment, parts and repair history. At most 50 rows."""
    return sql_tool.run(query)


@workorders.tool()
def draft_work_order(equipment_id: str, problem: str, action: str) -> dict:
    """Create a draft work order. A person must approve it before it becomes real."""
    with connect_app() as conn:
        draft_id = create_draft(conn, equipment_id, problem, action, created_by="mcp")
    return {"draft_id": draft_id, "status": "pending"}


if __name__ == "__main__":
    servers = {"evidence": evidence, "workorders": workorders}
    if len(sys.argv) != 2 or sys.argv[1] not in servers:
        sys.exit(__doc__)
    servers[sys.argv[1]].run(transport="stdio")
