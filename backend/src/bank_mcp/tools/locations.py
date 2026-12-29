"""Tools that find where the bank is: branches and ATMs."""

from typing import Any

from bank_mcp.database import run_query

# Without this note, the model might say "there is no branch there".
SAMPLE_NOTE = "This list is only a sample."


async def find_branches(district: str) -> dict[str, Any]:
    """Find bank branches in a given district of Nepal."""
    # The ? keeps user input separate from the SQL, which prevents SQL injection.
    # COLLATE NOCASE ignores upper and lower case, so "kaski" matches "Kaski".
    query = """
        SELECT name, district, province, phone
        FROM branches
        WHERE district = ? COLLATE NOCASE
        ORDER BY name
    """
    # The comma makes this a tuple with one value.
    rows = await run_query(query, (district.strip(),))
    return {"branches": rows, "note": SAMPLE_NOTE}


async def find_atms(district: str) -> dict[str, Any]:
    """Find the bank's ATMs in a given district of Nepal."""
    query = """
        SELECT name, district, province
        FROM atms
        WHERE district = ? COLLATE NOCASE
        ORDER BY name
    """
    rows = await run_query(query, (district.strip(),))
    return {"atms": rows, "note": SAMPLE_NOTE}