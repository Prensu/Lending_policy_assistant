"""Bank MCP service: starts the server and lists the tools it offers.

The AI model never writes SQL. It picks a tool and fills in the inputs.
"""

import aiosqlite
from mcp.server import MCPServer
from starlette.requests import Request
from starlette.responses import JSONResponse

from bank_mcp.database import run_query
from bank_mcp.tools.locations import find_atms, find_branches
from bank_mcp.tools.products import get_product,search_products
from config import BANK_PORT, SERVICE_HOST

server = MCPServer("bank")

# add_tool() does the same job as @server.tool(). Using it here keeps the
# full list of tools in one place.
server.add_tool(find_branches)
server.add_tool(find_atms)
server.add_tool(search_products)
server.add_tool(get_product)

# A normal web address, not an MCP tool. Our API calls it to check this service.
@server.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    """Report whether this service can read its database."""
    try:
        await run_query("SELECT 1 FROM branches LIMIT 1")
    except (aiosqlite.Error, OSError):
        # We leave out the error details because they could reveal file paths.
        return JSONResponse(
            {"service": "bank", "status": "database error"}, status_code=503
        )

    return JSONResponse({"service": "bank", "status": "ok"})


# True only when we run this file directly, not when another file imports it.
if __name__ == "__main__":
    server.run("streamable-http", host=SERVICE_HOST, port=BANK_PORT)