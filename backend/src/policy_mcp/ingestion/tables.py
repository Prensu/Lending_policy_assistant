"""Reads one table with PyMuPDF, with or without drawn lines.

Docling tells us where a table is. PyMuPDF reads what is inside it. We put every
word in a cell by its place on the page, so no word is lost or read twice.
"""

import re

import pymupdf
from docling_core.types.doc import TableItem

# A PyMuPDF word: left, top, right, bottom, text, and three numbers we don't use.
Word = tuple

# Two columns have at least this much empty space between them, in points.
COLUMN_GAP = 7
# Words whose middles are closer than this in height are on the same line.
LINE_GAP = 5
# A line to sign on, such as "--------" or "........".
SIGNATURE_LINE = re.compile(r"[-.…]{8,}")
# The first line of a signature, such as "Supported By".
SIGNER = re.compile(r"(Submitted|Recommended|Supported|Approved) By")
# A list number, such as "ii.". It starts a new row in a table without labels.
LIST_NUMBER = re.compile(r"[ivx]+\.")


def read_docling_table(pdf: pymupdf.Document, table: TableItem) -> list[list[str]]:
    """Read a table that Docling found, using its page and its place."""
    place = table.prov[0]
    page = pdf[place.page_no - 1]  # PyMuPDF counts pages from 0.
    # Docling measures from the bottom of the page, and PyMuPDF from the top.
    box = place.bbox.to_top_left_origin(page.rect.height)
    # We add 2 points at the sides, so words on the edge are inside.
    return read_table(page, pymupdf.Rect(box.l - 2, box.t, box.r + 2, box.b))


def to_markdown(rows: list[list[str]]) -> str:
    """Write the rows as text that the model can read as a table."""
    return "\n".join("| " + " | ".join(row) + " |" for row in rows)


def read_table(page: pymupdf.Page, box: pymupdf.Rect) -> list[list[str]]:
    """Return the rows of the table inside this box."""
    words = [word for word in page.get_text("words") if middle(word) in box]

    # First try the drawn lines. "lines_strict" ignores background colours, and we
    # ignore lines under 12 points, because tick boxes would look like cells.
    tables = page.find_tables(
        clip=box, strategy="lines_strict", edge_min_length=12
    ).tables
    rows, used = read_by_lines(tables, words)
    # Use this only if it caught every word. If not, the table has no lines.
    if used == len(words):
        return rows
    return read_by_position(words)


def middle(word: Word) -> pymupdf.Point:
    """Return the middle point of a word."""
    return pymupdf.Point((word[0] + word[2]) / 2, (word[1] + word[3]) / 2)


def join_words(words: list[Word]) -> str:
    """Join the words of one cell in reading order."""
    return " ".join(word[4] for line in find_lines(words) for word in line)


def find_lines(words: list[Word]) -> list[list[Word]]:
    """Group words into lines, then sort each line from left to right."""
    lines: list[list[Word]] = []
    for word in sorted(words, key=lambda word: middle(word).y):
        if lines and middle(word).y - middle(lines[-1][-1]).y < LINE_GAP:
            lines[-1].append(word)
        else:
            lines.append([word])
    return [sorted(line) for line in lines]


# --- Tables with drawn lines ---


def read_by_lines(tables: list, words: list[Word]) -> tuple[list[list[str]], int]:
    """Put each word in the drawn cell around it. Also count the words we used."""
    rows, left_over = [], list(words)
    for table in tables:
        for row in table.rows:
            cells = []
            # A merged cell is None, because its text is in another cell.
            for area in row.cells:
                inside = [
                    word
                    for word in left_over
                    if area and middle(word) in pymupdf.Rect(area)
                ]
                left_over = [word for word in left_over if word not in inside]
                cells.append(join_words(inside))
            if any(cells):
                rows.append(cells)
    return remove_empty_columns(rows), len(words) - len(left_over)


def remove_empty_columns(rows: list[list[str]]) -> list[list[str]]:
    """Remove the columns that have no text in any row."""
    width = max((len(row) for row in rows), default=0)
    rows = [row + [""] * (width - len(row)) for row in rows]
    kept = [number for number in range(width) if any(row[number] for row in rows)]
    return [[row[number] for number in kept] for row in rows]


# --- Tables without lines ---


def read_by_position(words: list[Word]) -> list[list[str]]:
    """Read a table from the empty space between its columns and rows."""
    lines = find_lines(words)
    columns = find_columns(lines)
    has_signatures = any(SIGNER.search(join_words(line)) for line in lines)

    rows: list[list[list[Word]]] = []  # Each row is a group of lines.
    label_top = None  # Where the newest line of the first column starts.
    for line in lines:
        labels = [word for word in line if word[0] < columns[0][1]]
        if has_signatures:
            is_new_row = bool(SIGNER.search(join_words(line)))
        elif labels:
            # A label can take two lines. A bigger space means a new label.
            height = labels[0][3] - labels[0][1]
            is_new_row = label_top is None or labels[0][1] - label_top > height * 1.08
            label_top = labels[0][1]
        else:
            is_new_row = bool(LIST_NUMBER.fullmatch(line[0][4]))
        if is_new_row or not rows:
            rows.append([])
        rows[-1].append(line)

    return remove_empty_columns(
        [[read_cell(row, column) for column in columns] for row in rows]
    )


def read_cell(row: list[list[Word]], column: tuple[float, float]) -> str:
    """Return the text of one row in one column."""
    left, right = column
    words = [word for line in row for word in line if left <= word[0] < right]
    # The ":" and the signature lines only separate things, so we leave them out.
    text = join_words([w for w in words if not SIGNATURE_LINE.fullmatch(w[4])])
    return text.removeprefix(":").strip()


def find_columns(lines: list[list[Word]]) -> list[tuple[float, float]]:
    """Find where each column starts and ends."""
    words = sorted(word for line in lines for word in line)
    starts = [0.0]

    # In "Tenure : 25 years", the second column starts at the ":". We trust it
    # only if the same place has a ":" in two or more lines.
    colons = [word for word in words if word[4] == ":"]
    for colon in colons:
        if sum(abs(other[0] - colon[0]) < 2 for other in colons) > 1:
            starts.append(colon[0] - 2)
            break

    # Empty space from top to bottom also starts a column.
    right = None
    for word in words:
        if word[0] < starts[-1]:
            continue
        if right is not None and word[0] - right > COLUMN_GAP:
            # One wide space inside a single line is not a column.
            if sum(any(other[0] >= word[0] for other in line) for line in lines) > 1:
                starts.append(word[0])
        right = max(right or 0, word[2])
    return list(zip(starts, [*starts[1:], float("inf")]))
