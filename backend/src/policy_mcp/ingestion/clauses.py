"""Splits a policy paper into its numbered clauses and annexes."""

import re
from dataclasses import dataclass

from docling_core.types.doc import (
    DocItemLabel,
    DoclingDocument,
    ListItem,
    TableItem,
    TextItem,
)

from policy_mcp.documents import converted_file

# A clause heading, such as "9. LOAN LIMIT". \d{1,2} is a number with one or
# two digits, and [A-Z]{3} means the title starts with three capital letters.
CLAUSE_HEADING = re.compile(r"(\d{1,2})\. ([A-Z]{3}.*)")

# An annex heading, such as "ANNEX A: CHECKLIST" or "Annexure 1: Margin Call".
ANNEX_HEADING = re.compile(r"(?:ANNEX|Annexure) (\w+):.*")

# Annexes 3 and 4 are forms. Their heading is inside a table: "... - ANNEX 3".
FORM_HEADING = re.compile(r"- ?annex (\d)", re.IGNORECASE)


@dataclass
class Clause:
    """One clause or annex, with the PDF page where it starts."""

    number: str
    title: str
    page: int
    text: str


def clean(text: str) -> str:
    """Tidy the spaces and bullet symbols in a piece of text."""
    # The PDFs use private symbols (\ue000 to \uf8ff) as bullets.
    text = re.sub(r"[\ue000-\uf8ff]", "-", text)
    # Long runs of spaces and dashes only draw the table. They cost tokens.
    text = re.sub(r" {2,}", " ", text)
    return re.sub(r"-{4,}", "---", text).strip()


def read_clauses(pdf_name: str) -> list[Clause]:
    """Return every clause of a policy paper, in order."""
    document = DoclingDocument.load_from_json(converted_file(pdf_name))

    # Everything before clause 1: the cover, contents and version history.
    clauses = [Clause(number="front", title="Front pages", page=1, text="")]
    next_number = 1

    # iterate_items() gives headings, paragraphs and tables in reading order.
    # It leaves out page footers. "_" is the nesting level, which we don't use.
    for item, _ in document.iterate_items():
        heading = None

        if isinstance(item, TableItem):
            # Markdown keeps the rows and columns, so the model can read them.
            text = clean(item.export_to_markdown(document))
            title = clean(item.caption_text(document))
            words = " ".join(cell.text for cell in item.data.table_cells)
            annex = ANNEX_HEADING.fullmatch(title) or FORM_HEADING.search(words)
        # A caption is already part of its table's text, so we skip it.
        elif isinstance(item, TextItem) and item.label != DocItemLabel.CAPTION:
            # Docling keeps a list number apart from its text, so we join them.
            marker = item.marker if isinstance(item, ListItem) else ""
            text = title = clean(f"{marker} {item.text}")
            annex = ANNEX_HEADING.fullmatch(text)
            heading = CLAUSE_HEADING.fullmatch(text)
        else:
            continue

        page = item.prov[0].page_no

        # Clauses must come in order: 1, 2, 3... This ignores numbered lists
        # that sit inside a clause.
        if heading and int(heading[1]) == next_number:
            clauses.append(Clause(heading[1], heading[2], page, ""))
            next_number += 1
        # Annexes come after the last clause, called "ATTACHMENTS".
        elif annex and any(clause.title == "ATTACHMENTS" for clause in clauses):
            number = f"Annex {annex[1]}"
            # A table is the annex's first text. A heading is only its title.
            first_text = text + "\n" if isinstance(item, TableItem) else ""
            clauses.append(Clause(number, title or number, page, first_text))
        else:
            clauses[-1].text += text + "\n"

    return clauses