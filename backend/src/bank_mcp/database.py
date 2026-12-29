"""Read-only access to bank_info.db. Every bank tool uses run_query()."""

from pathlib import Path
from typing import Any

import aiosqlite

# parents[3] goes up: bank_mcp -> src -> backend -> project folder.
PROJECT_DIR = Path(__file__).resolve().parents[3]
DATABASE_FILE = PROJECT_DIR / "data" / "bank_info.db"


async def run_query(query: str, values: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """Run one of our own SQL queries and return the matching rows."""
    # mode=ro means read-only, so a bug here can never change the bank's data.
    database_url = f"{DATABASE_FILE.as_uri()}?mode=ro"

    # "async with" closes the database for us, even if an error happens.
    async with aiosqlite.connect(database_url, uri=True) as database:
        # Lets us read columns by name instead of by position.
        database.row_factory = aiosqlite.Row

        async with database.execute(query, values) as cursor:
            rows = await cursor.fetchall()

    return [dict(row) for row in rows]