"""Reads the first page of a memo: its details, its sections and who signed it."""

import re
from dataclasses import dataclass

import pymupdf

from policy_mcp.documents import DOCUMENTS_DIR
from policy_mcp.ingestion.tables import (
    SIGNATURE_LINE,
    SIGNER,
    find_lines,
    join_words,
    read_by_position,
)

# A section heading, such as "3. Recommendation".
SECTION_HEADING = re.compile(r"\d\. ([A-Z][A-Za-z ]+)")
# The board's stamp, such as "Approved on: 2nd July, 2026", and the page number.
STAMP = re.compile(r"Approved (?:by|on):.*")
PAGE_NUMBER = re.compile(r"Page \d+ of \d+")


@dataclass
class MemoPart:
    """One part of a memo, such as "Recommendation" or "Signatures"."""

    title: str
    page: int
    text: str


def read_memo(pdf_name: str) -> list[MemoPart]:
    """Return the parts of a memo, in order."""
    parts = [MemoPart("Memo details", 1, "")]  # To, From, Subject and Date.
    signature_words = []
    stamps = []

    with pymupdf.open(DOCUMENTS_DIR / pdf_name) as pdf:
        words = pdf[0].get_text("words")
        words = [word for word in words if not SIGNATURE_LINE.fullmatch(word[4])]
        for line in find_lines(words):
            text = join_words(line)
            heading = SECTION_HEADING.fullmatch(text)
            if PAGE_NUMBER.search(text) or STAMP.match(text):
                continue
            # Everything after the first "Submitted By" is a signature.
            if signature_words or SIGNER.search(text):
                signature_words += line
            elif heading:
                parts.append(MemoPart(heading[1], 1, ""))
            else:
                parts[-1].text += text + "\n"

        # The stamp can be on the last page.
        for page in pdf:
            stamps += [stamp.strip() for stamp in STAMP.findall(page.get_text())]

    signatures = [
        cell for row in read_by_position(signature_words) for cell in row if cell
    ]
    parts.append(MemoPart("Signatures", 1, "\n".join([*signatures, *stamps])))
    return parts
