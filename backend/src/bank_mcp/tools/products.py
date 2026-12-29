"""Tools that find the bank's products: accounts, loans, cards and more."""

from typing import Any

from bank_mcp.database import run_query


async def search_products(keywords: str) -> dict[str, Any]:
    """Find bank products by keywords, such as "home loan" or "savings".

    Returns names and categories only. Use get_product for the details.
    """
    rows = await run_query("SELECT name, category, description FROM products")

    # rstrip("s") turns "loans" into "loan", so it also matches "Home Loan".
    words = [word.rstrip("s") for word in keywords.lower().split()]

    matches = []
    for row in rows:
        title = f"{row['name']} {row['category']}".lower()
        full_text = f"{title} {row['description']}".lower()

        # all() is True only when every word is somewhere in the text.
        if all(word in full_text for word in words):
            # Count the words in the title, so the closest products come first.
            score = sum(word in title for word in words)
            matches.append((score, row["name"], row["category"]))

    # The minus sign puts the highest score first. Equal scores go A to Z.
    matches.sort(key=lambda match: (-match[0], match[1]))

    return {
        "products": [
            {"name": name, "category": category} for _, name, category in matches
        ],
        "note": "Best matches first. If none fit, try another word (auto, not car).",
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