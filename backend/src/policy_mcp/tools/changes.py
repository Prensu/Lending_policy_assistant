"""Tool that shows what changed in a policy, and why."""

import re
from datetime import date
from typing import Any

from mcp.server.mcpserver import Context

from policy_mcp.access import require_employee
from policy_mcp.database import run_query
from policy_mcp.tools.search import NO_PAPER_NOTE, Product, find_paper, make_citation


async def read_words(document_id: int) -> dict[str, list[str]]:
    """Return the words of each clause, using the clause number as the key."""
    query = "SELECT number, text FROM clauses WHERE document_id = ? ORDER BY id"
    rows = await run_query(query, (document_id,))
    # We compare only words, so a different space or bullet is not a change.
    return {row["number"]: re.findall(r"\w+", row["text"].lower()) for row in rows}


async def list_changes(
    ctx: Context, product: Product, as_of: date | None = None
) -> dict[str, Any]:
    """List what changed in the current version of a policy, and why.

    Margin lending and loans against shares are "securities loan".
    Leave as_of empty for today's rules, or give a date such as 2026-03-15.
    """
    require_employee(ctx)
    day = as_of or date.today()
    paper = await find_paper(product, day)
    if not paper:
        return {"as_of": day.isoformat(), "paper": None, "note": NO_PAPER_NOTE}

    # Take the memo and amendments that came with this version or after it.
    query = """
        SELECT documents.title AS source, documents.version, documents.valid_from,
               documents.approval_recorded, changes.clause_number, changes.page,
               changes.old_text, changes.new_text, changes.reason
        FROM changes
        JOIN documents ON documents.id = changes.document_id
        WHERE documents.product = ?
          AND documents.valid_from BETWEEN ? AND ?
        ORDER BY changes.id
    """
    values = (product, paper["valid_from"], day.isoformat())
    changes = await run_query(query, values)
    for change in changes:
        change["citation"] = make_citation(
            change["source"], change["version"], change["clause_number"]
        )

    query = """
        SELECT id, title, version, valid_from, valid_to
        FROM documents
        WHERE kind = 'paper' AND product = ? AND valid_from < ?
        ORDER BY valid_from DESC
        LIMIT 1
    """
    rows = await run_query(query, (product, paper["valid_from"]))
    previous = rows[0] if rows else None

    # The memo leaves out some changes, so we also compare the two papers.
    unexplained = []
    paper_id = paper.pop("id")
    if previous:
        old = await read_words(previous.pop("id"))
        new = await read_words(paper_id)
        explained = {change["clause_number"] for change in changes}
        # old | new has every clause number, even one that was added or removed.
        unexplained = [
            number
            for number in old | new
            if old.get(number) != new.get(number) and number not in explained
        ]

    note = "Copy the citation of each change exactly."
    if not changes and not previous:
        note = "We have no earlier version and no recorded changes. Say so."
    if unexplained:
        note += (
            " Clauses in unexplained_clauses also differ, but no reason is recorded."
            " Some differ only in wording. Read both versions with get_clause, using"
            " the previous paper's valid_to as as_of for the old text."
        )
    if any(not change["approval_recorded"] for change in changes):
        note += " Say that the amendment's approval is not recorded."

    return {
        "as_of": day.isoformat(),
        "paper": paper,
        "previous_paper": previous,
        "changes": changes,
        "unexplained_clauses": unexplained,
        "note": note,
    }