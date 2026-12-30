"""Tools that find clauses in the policy paper that applied on a date."""

from datetime import date
from typing import Any, Literal
import re

from mcp.server.mcpserver import Context

from policy_mcp.access import require_employee
from policy_mcp.database import run_query

# Literal means the model can only choose one of these two values.
Product = Literal["home loan", "securities loan"]

NO_PAPER_NOTE = (
    "We have no paper for this product on this date. Say so, and do not answer "
    "from another version."
)
# Small words that appear in most questions, so they don't help the search.
FILLER_WORDS = set(
    "a an and are be can do does for from how i if in is it me much my need of on "
    "or our take that the they this to us we what when which who will with you".split()
)

def make_citation(title: str, version: str, number: str) -> str:
    """Write the source that the model copies into its answer."""
    # An annex number already has its name, such as "Annex 1".
    place = number if number.startswith("Annex") else f"clause {number}"
    return f"[{title}, version {version}, {place}]"


async def find_paper(product: Product, day: date) -> dict[str, Any] | None:
    """Return the paper whose rules applied on this day, or None."""
    # An empty valid_to means the paper is still in use.
    query = """
        SELECT id, title, version, valid_from, valid_to
        FROM documents
        WHERE kind = 'paper'
          AND product = ?
          AND valid_from <= ?
          AND (valid_to IS NULL OR valid_to >= ?)
    """
    rows = await run_query(query, (product, day.isoformat(), day.isoformat()))
    return rows[0] if rows else None


async def list_clauses(
    ctx: Context, product: Product, as_of: date | None = None
) -> dict[str, Any]:
    """List the clause numbers and titles of a policy paper, like a contents page.

    Margin lending and loans against shares are "securities loan".
    Leave as_of empty for today's rules, or give a date such as 2026-03-15.
    """
    require_employee(ctx)
    day = as_of or date.today()
    paper = await find_paper(product, day)
    if not paper:
        return {"as_of": day.isoformat(), "paper": None, "note": NO_PAPER_NOTE}

    query = "SELECT number, title FROM clauses WHERE document_id = ? ORDER BY id"
    # pop() takes the id out, because the model does not need it.
    clauses = await run_query(query, (paper.pop("id"),))

    return {
        "as_of": day.isoformat(),
        "paper": paper,
        "clauses": clauses,
        "note": "These are only titles. Open a clause with get_clause.",
    }


async def get_clause(
    ctx: Context, product: Product, number: str, as_of: date | None = None
) -> dict[str, Any]:
    """Get the full text of one clause or annex, such as "8" or "Annex 1".

    Margin lending and loans against shares are "securities loan".
    Leave as_of empty for today's rules, or give a date such as 2026-03-15.
    """
    require_employee(ctx)
    day = as_of or date.today()
    paper = await find_paper(product, day)
    if not paper:
        return {"as_of": day.isoformat(), "paper": None, "note": NO_PAPER_NOTE}

    query = """
        SELECT number, title, page, text
        FROM clauses
        WHERE document_id = ? AND number = ? COLLATE NOCASE
    """
    # strip(" .") also accepts "8." and " 8 ".
    clauses = await run_query(query, (paper.pop("id"), number.strip(" .")))
    if not clauses:
        return {
            "as_of": day.isoformat(),
            "paper": paper,
            "clause": None,
            "note": "This paper has no such clause. Use list_clauses to see them.",
        }

    # An amendment changes some clauses without replacing the whole paper.
    query = """
        SELECT documents.title, documents.version, documents.valid_from,
               documents.approval_recorded,
               changes.page, changes.old_text, changes.new_text, changes.reason
        FROM changes
        JOIN documents ON documents.id = changes.document_id
        WHERE documents.kind = 'amendment'
          AND documents.product = ?
          AND documents.valid_from <= ?
          AND changes.clause_number = ?
    """
    clause = clauses[0]
    values = (product, day.isoformat(), clause["number"])
    amendments = await run_query(query, values)

    for amendment in amendments:
        amendment["citation"] = make_citation(
            amendment["title"], amendment["version"], clause["number"]
        )

    note = "Copy the citation exactly after each fact."
    if amendments:
        note += (
            " This clause was amended: new_text replaces old_text, and the rest of"
            " the clause still applies. Cite the amendment for the new text."
        )
    # SQLite saves False as 0, so "not" is True when approval is missing.
    if any(not amendment["approval_recorded"] for amendment in amendments):
        note += " Say that the amendment's approval is not recorded."

    return {
        "as_of": day.isoformat(),
        "paper": paper,
        "clause": clause,
        "citation": make_citation(paper["title"], paper["version"], clause["number"]),
        "amendments": amendments,
        "note": note,
    }

async def search_policy(
    ctx: Context, product: Product, words: str, as_of: date | None = None
) -> dict[str, Any]:
    """Find the 5 clauses that best match some words, such as "margin call".

    Margin lending and loans against shares are "securities loan".
    Leave as_of empty for today's rules, or give a date such as 2026-03-15.
    """
    require_employee(ctx)
    day = as_of or date.today()
    paper = await find_paper(product, day)
    if not paper:
        return {"as_of": day.isoformat(), "paper": None, "note": NO_PAPER_NOTE}

    search_words = [
        word
        for word in re.findall(r"[a-z0-9]+", words.lower())
        if word not in FILLER_WORDS
    ]
    # OR finds clauses with any of the words. The quotes make FTS5 treat each
    # one as a plain word, never as a search command.
    search_text = " OR ".join(f'"{word}"' for word in search_words)

    # bm25() scores each match: a word in the title counts 5 times as much as a
    # word in the text. snippet() returns only the part around the match.
    query = """
        SELECT clauses.number, clauses.title, clauses.page,
               snippet(clauses_index, 1, '', '', '...', 30) AS preview
        FROM clauses_index
        JOIN clauses ON clauses.id = clauses_index.rowid
        WHERE clauses_index MATCH ?
          AND clauses.document_id = ?
        ORDER BY bm25(clauses_index, 5, 1)
        LIMIT 5
    """
    document_id = paper.pop("id")
    # FTS5 gives an error for an empty search, so we skip it.
    clauses = await run_query(query, (search_text, document_id)) if search_words else []

    if clauses:
        note = "Best match first. Read the full text with get_clause before you answer."
    else:
        note = "Nothing matches. Try other words, or choose a title from list_clauses."

    return {
        "as_of": day.isoformat(),
        "paper": paper,
        "clauses": clauses,
        "note": note,
    }