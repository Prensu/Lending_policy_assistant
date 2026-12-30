"""Tools that find where the bank is: branches and ATMs."""

from typing import Any

from bank_mcp.database import run_query

# Without this note, the model might say "there is no branch there".
SAMPLE_NOTE = "This list is only a sample."

# Sent when nothing matches, so the model tries again instead of guessing.
NO_MATCH_NOTE = (
    "Nothing in our sample matches this name. If the user gave a city or short name, "
    "try again with its district from known_districts. If it isn't there, say "
    "our sample has no data for it, not that the bank has nothing there."
)


async def find_branches(district: str) -> dict[str, Any]:
    """Find bank branches in a district of Nepal (Kaski, not Pokhara)."""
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

    if not rows:
        # DISTINCT lists each district once, even if it has many branches.
        known = await run_query("SELECT DISTINCT district FROM branches ORDER BY 1")
        return {
            "branches": [],
            "known_districts": [row["district"] for row in known],
            "note": NO_MATCH_NOTE,
        }

    return {"branches": rows, "note": SAMPLE_NOTE}


async def find_atms(district: str) -> dict[str, Any]:
    """Find the bank's ATMs in a district of Nepal (Kaski, not Pokhara)."""
    query = """
        SELECT name, district, province
        FROM atms
        WHERE district = ? COLLATE NOCASE
        ORDER BY name
    """
    rows = await run_query(query, (district.strip(),))

    if not rows:
        known = await run_query("SELECT DISTINCT district FROM atms ORDER BY 1")
        return {
            "atms": [],
            "known_districts": [row["district"] for row in known],
            "note": NO_MATCH_NOTE,
        }

    return {"atms": rows, "note": SAMPLE_NOTE}