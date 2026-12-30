"""Read-only access to policy.db. Every policy tool uses run_query()."""

from typing import Any

import aiosqlite

from policy_mcp.documents import DATABASE_FILE


async def run_query(query: str, values: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """Run one of our own SQL queries and return the matching rows."""
    # mode=ro means read-only, so a tool can never change the policy data.
    database_url = f"{DATABASE_FILE.as_uri()}?mode=ro"

    async with aiosqlite.connect(database_url, uri=True) as database:
        # Lets us read columns by name instead of by position.
        database.row_factory = aiosqlite.Row
        async with database.execute(query, values) as cursor:
            rows = await cursor.fetchall()

    return [dict(row) for row in rows]