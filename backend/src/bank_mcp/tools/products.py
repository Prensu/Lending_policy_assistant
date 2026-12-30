"""Tools that find the bank's products: accounts, loans, cards and more."""

import re
from typing import Any

from bank_mcp.database import run_query

MATCH_NOTE = "Best matches first. Some may not fit, so check with get_product."

# Sent when nothing matches, so the model tries again instead of guessing.
NO_MATCH_NOTE = (
    "No product matches all these words. Try fewer or other words, such as auto "
    "for car, or home for housing. "
    "Do not say the bank has no such product."
)


def split_words(text: str) -> set[str]:
    """Return the different words in a text, in small letters."""
    # [a-z0-9]+ matches whole words, so "car" no longer matches "card".
    # rstrip("s") turns "loans" into "loan", so both forms match.
    words = {word.rstrip("s") for word in re.findall(r"[a-z0-9]+", text.lower())}
    # The "s" left over from "women's" becomes empty text, so we remove it.
    return words - {""}


# Small words that say nothing about the product, so we don't search for them.
FILLER_WORDS = split_words(
    "a an the what which is are do does can i my me you your we of for to in on "
    "and or with about tell show have get want need bank product"
)


async def search_products(keywords: str) -> dict[str, Any]:
    """Find bank products by 1 to 3 keywords, such as "home loan" or "savings".

    Write FCY for foreign currency, and fixed deposit for FD.
    Returns names and categories only. Use get_product for the details.
    """
    # Subtracting one set from another removes the filler words.
    words = split_words(keywords) - FILLER_WORDS

    matches = []
    # An empty search would match every product, so we skip it.
    if words:
        rows = await run_query("SELECT name, category, description FROM products")
        for row in rows:
            title_words = split_words(f"{row['name']} {row['category']}")
            all_words = title_words | split_words(row["description"])

            # <= is True only when every search word is in the product's words.
            if words <= all_words:
                # & keeps the words found in both, so we can count them.
                score = len(words & title_words)
                matches.append((score, row["name"], row["category"]))

    # The minus sign puts the highest score first. Equal scores go A to Z.
    matches.sort(key=lambda match: (-match[0], match[1]))

    return {
        "products": [
            {"name": name, "category": category} for _, name, category in matches
        ],
        "note": MATCH_NOTE if matches else NO_MATCH_NOTE,
    }

async def get_product(name: str) -> dict[str, Any]:
    """Get one product's full description, using its exact name."""
    query = """
        SELECT name, category, description
        FROM products
        WHERE name = ? COLLATE NOCASE
    """
    rows = await run_query(query, (name.strip(),))

    if not rows:
        return {
            "product": None,
            "note": "No product has this exact name. Use search_products first.",
        }

    product = rows[0]
    # Some descriptions are empty or only repeat the name. Say so, or the model
    # might invent the details.
    if product["description"].strip() in ("", product["name"]):
        return {"product": product, "note": "The bank gives no details for this one."}

    return {"product": product, "note": "Do not add details that are not here."}