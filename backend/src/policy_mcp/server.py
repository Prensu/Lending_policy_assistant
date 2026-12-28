"""Policy MCP service: gives bank employees access to the policy documents.

This is the only service that reads the documents, and it refuses customers.
"""

import asyncio
import json
from pathlib import Path
from typing import Any
from config import POLICY_PORT

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from starlette.requests import Request
from starlette.responses import JSONResponse

# Go up from this file to the project folder, then into data/documents.
PROJECT_DIR = Path(__file__).resolve().parents[3]
MANIFEST_FILE = PROJECT_DIR / "data" / "documents" / "manifest.json"

server = MCPServer("policy")


def require_employee(ctx: Context) -> None:
    """Stop the tool if the user is not a bank employee."""
    # Our own code sends the role in a request header. It is not a tool input,
    # so the AI model can never see it or change it.
    role = (ctx.headers or {}).get("x-user-role")

    # A missing role is refused too, so a mistake in our code stays safe.
    if role != "employee":
        # ToolError sends this message back to the caller without a crash.
        raise ToolError("Policy documents are for bank employees only.")


async def read_manifest() -> list[dict[str, Any]]:
    """Read the list of policy documents from manifest.json."""
    # Reading a file normally makes everything else wait. to_thread() does it
    # in the background, so the server can keep handling other requests.
    text = await asyncio.to_thread(MANIFEST_FILE.read_text, encoding="utf-8")
    return json.loads(text)


# MCP fills in "ctx" by itself. It holds details about the current request.
@server.tool()
async def list_documents(ctx: Context) -> dict[str, Any]:
    """List policy documents with their version, status and dates."""
    # Every policy tool must start with this check.
    require_employee(ctx)

    return {"documents": await read_manifest()}


# A normal web address that our API will call to check this service.
@server.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    """Report whether this service can read its documents."""
    try:
        await read_manifest()
    except (OSError, ValueError):
        # OSError: the file is missing. ValueError: the JSON inside is broken.
        return JSONResponse(
            {"service": "policy", "status": "documents error"},
            status_code=503,
        )

    return JSONResponse({"service": "policy", "status": "ok"})


if __name__ == "__main__":
    # Port 8002, because the bank service already uses 8001.
    server.run("streamable-http", host="127.0.0.1", port=POLICY_PORT)