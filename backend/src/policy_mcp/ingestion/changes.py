"""Reads the change tables in the memo and the amendment."""

import re
from dataclasses import dataclass

import pymupdf
from docling_core.types.doc import DoclingDocument

from policy_mcp.documents import DOCUMENTS_DIR, converted_file
from policy_mcp.ingestion.tables import read_docling_table


@dataclass
class Change:
    """One change to a clause, with the PDF page where it starts."""

    clause_number: str
    page: int
    old_text: str
    new_text: str
    reason: str


def read_changes(pdf_name: str) -> list[Change]:
    """Return every change in the document's change table, in order."""
    document = DoclingDocument.load_from_json(converted_file(pdf_name))
    pdf = pymupdf.open(DOCUMENTS_DIR / pdf_name)
    changes: list[Change] = []

    for table in document.tables:
        # The change tables have five columns. Other tables have fewer.
        if table.data.num_cols != 5:
            continue

        for row in read_docling_table(pdf, table):
            # The columns are: number, clause, old text, new text, reason.
            number, clause, old_text, new_text, reason = row

            # A row that starts with a number, such as "4." or "10", is a change.
            if re.fullmatch(r"\d+\.?", number):
                # The memo writes "9. Loan Limit", so the clause number is in the
                # second column. The amendment puts it in the first.
                in_title = re.match(r"\d+", clause)
                changes.append(
                    Change(
                        clause_number=in_title[0] if in_title else number,
                        page=table.prov[0].page_no,
                        old_text=old_text,
                        new_text=new_text,
                        reason=reason,
                    )
                )
            # A row without a number is the rest of the change above it, because
            # a page break cut the row. Before the first change, it's the header.
            elif changes:
                changes[-1].old_text += f" {old_text}" if old_text else ""
                changes[-1].new_text += f" {new_text}" if new_text else ""
                changes[-1].reason += f" {reason}" if reason else ""

    return changes
