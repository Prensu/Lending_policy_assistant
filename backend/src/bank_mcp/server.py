"""Bank MCP service: gives agents safe, read-only access to bank_info.db.

The AI model never writes SQL. It picks a tool from this file and fills in
the inputs, and our own fixed queries do the rest.
"""

from pathlib import Path
from typing import Any
from config import BANK_PORT

import aiosqlite
from mcp.server import MCPServer
from starlette.requests import Request
from starlette.responses import JSONResponse

# Build the path from this file's location, so the service finds the database
# no matter which folder we start it from.
# parents[3] goes up: bank_mcp -> src -> backend -> project folder.
PROJECT_DIR = Path(__file__).resolve().parents[3]
DATABASE_FILE = PROJECT_DIR / "data" / "bank_info.db"

# The MCP server that holds our tools. Agents connect to it and ask
# "which tools do you have?" while the program is running.
server = MCPServer("bank")


async def run_query(query: str, values: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """Run one of our own SQL queries and return the matching rows.

    Args:
        query: SQL text, with a ? wherever a value belongs.
        values: The values that replace each ?, in the same order.

    Returns:
        One dictionary per row, such as {"name": "...", "district": "..."}.
    """
    # mode=ro means read-only, so a bug here can never change the bank's data.
    database_url = f"{DATABASE_FILE.as_uri()}?mode=ro"

    # "async with" closes the database for us, even if an error happens.
    async with aiosqlite.connect(database_url, uri=True) as database:
        # Lets us read columns by name instead of by position.
        database.row_factory = aiosqlite.Row

        # "await" lets the server handle other requests while this one waits.
        async with database.execute(query, values) as cursor:
            rows = await cursor.fetchall()

    return [dict(row) for row in rows]


# @server.tool() registers the function below as an MCP tool. The model reads
# its name, inputs and docstring, so we keep that docstring short.
@server.tool()
async def find_branches(district: str) -> dict[str, Any]:
    """Find bank branches in a given district.

    Args:
        district: Name of the district in Nepal.

    Returns:
        Matching branches and a data availability note.
    """
    # The ? keeps user input separate from the SQL, which prevents SQL injection.
    # COLLATE NOCASE ignores upper and lower case, so "kaski" matches "Kaski".
    query = """
        SELECT name, district, province, phone
        FROM branches
        WHERE district = ? COLLATE NOCASE
        ORDER BY name
    """

    # strip() removes extra spaces. The comma makes this a tuple with one value.
    rows = await run_query(query, (district.strip(),))

    return {
        "branches": rows,
        # Without this note, the model might say "there is no branch there".
        "note": "This list is only a sample.",
    }


# A normal web address, not an MCP tool. Our API will call it to check
# whether this service is running.
@server.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    """Report whether this service can read its database.

    Args:
        request: The incoming web request. Required by the server, unused here.

    Returns:
        Status 200 when the database is readable, or 503 when it is not.
    """
    try:
        await run_query("SELECT 1 FROM branches LIMIT 1")
    except (aiosqlite.Error, OSError):
        # Report the problem instead of crashing. We leave out the error
        # details because they could reveal private file paths.
        return JSONResponse(
            {"service": "bank", "status": "database error"},
            status_code=503,
        )

    return JSONResponse({"service": "bank", "status": "ok"})


# True only when we run this file directly, not when another file imports it.
if __name__ == "__main__":
    # 127.0.0.1 means only programs on this computer can connect.
    server.run("streamable-http", host="127.0.0.1", port=BANK_PORT)