"""Tool that reads the memos behind a policy: what they propose and who signed."""

from datetime import date
from typing import Any

from mcp.server.mcpserver import Context

from policy_mcp.access import require_employee
from policy_mcp.database import run_query
from policy_mcp.tools.search import NO_PAPER_NOTE, Product, find_paper


async def read_memos(
    ctx: Context, product: Product, as_of: date | None = None
) -> dict[str, Any]:
    """Read the memos of a policy: purpose, recommendation, and who submitted,
    supported or approved them. For changed rules, use list_changes.

    Margin lending and loans against shares are "securities loan".
    Leave as_of empty for today's rules, or give a date such as 2026-03-15.
    """
    require_employee(ctx)
    day = as_of or date.today()
    paper = await find_paper(product, day)
    if not paper:
        return {"as_of": day.isoformat(), "paper": None, "note": NO_PAPER_NOTE}

    # Take the memos that came with this version of the paper or after it.
    query = """
        SELECT documents.title AS memo, documents.version, documents.kind,
               documents.approval_recorded, memo_parts.title AS part,
               memo_parts.page, memo_parts.text
        FROM memo_parts
        JOIN documents ON documents.id = memo_parts.document_id
        WHERE documents.product = ?
          AND documents.valid_from BETWEEN ? AND ?
        ORDER BY memo_parts.id
    """
    values = (product, paper["valid_from"], day.isoformat())
    parts = await run_query(query, values)
    for part in parts:
        part["citation"] = (
            f"[{part['memo']}, version {part['version']}, {part['part']}]"
        )

    note = (
        "Copy the citation of each part exactly. Name only the memo that was asked"
        " about. A person who supported a memo did not approve it."
    )
    if not parts:
        note = "We have no memo for this version. Say so."
    if any(not part["approval_recorded"] for part in parts):
        note += (
            " When approval_recorded is 0, say that the approval is not recorded."
            " Don't say that the memo is unapproved."
        )
    return {
        "as_of": day.isoformat(),
        "paper": {"title": paper["title"], "version": paper["version"]},
        "memo_parts": parts,
        "note": note,
    }
