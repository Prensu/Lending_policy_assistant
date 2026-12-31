"""Policy MCP service: gives bank employees access to the policy documents.

This is the only service that reads the documents, and it refuses customers.
"""

from dataclasses import asdict
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from starlette.requests import Request
from starlette.responses import JSONResponse

from config import POLICY_PORT, SERVICE_HOST
from policy_mcp.documents import DOCUMENTS, DOCUMENTS_DIR
from policy_mcp.access import require_employee
from policy_mcp.tools.changes import list_changes
from policy_mcp.tools.memos import read_memos
from policy_mcp.tools.search import get_clause, list_clauses, search_policy

server = MCPServer("policy")

server.add_tool(list_clauses)
server.add_tool(get_clause)
server.add_tool(search_policy)
server.add_tool(list_changes)
server.add_tool(read_memos)


# MCP fills in "ctx" by itself. It holds details about the current request.
@server.tool()
async def list_documents(ctx: Context) -> dict[str, Any]:
    """List policy documents with their product, kind, version and dates."""
    # Every policy tool must start with this check.
    require_employee(ctx)

    # asdict() turns each document into a dictionary, which MCP can send.
    return {"documents": [asdict(document) for document in DOCUMENTS]}


# A normal web address that our API will call to check this service.
@server.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    """Report whether this service can read its documents."""
    # all() is True only when every PDF in our list is in the folder.
    if not all((DOCUMENTS_DIR / document.file).is_file() for document in DOCUMENTS):
        return JSONResponse(
            {"service": "policy", "status": "documents error"},
            status_code=503,
        )

    return JSONResponse({"service": "policy", "status": "ok"})


if __name__ == "__main__":
    server.run("streamable-http", host=SERVICE_HOST, port=POLICY_PORT)