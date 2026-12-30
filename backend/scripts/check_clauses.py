"""Quick check: compare our clauses with the original PDFs."""

import re
from collections import Counter

import pymupdf

from policy_mcp.documents import DOCUMENTS, DOCUMENTS_DIR
from policy_mcp.ingestion.clauses import Clause, read_clauses

# Only the papers have clauses. The memos and the amendment have tables.
PAPERS = [document.file for document in DOCUMENTS if document.kind == "paper"]

# The line printed at the bottom of each page, which isn't part of any clause.
PAGE_FOOTER = re.compile(r"Page\s+\d+\s+of\s+\d+|Product Paper\s*/|Product Paper_V")


def count_words(text: str) -> Counter[str]:
    """Count each word and number, so we notice even one missing "not"."""
    # Splitting "10th" into "10" and "th" lets us compare two PDF readers.
    return Counter(re.findall(r"[A-Za-z]+|\d+", text))


def find_lost_words(pdf_name: str, clauses: list[Clause]) -> Counter[str]:
    """Return the words that are in the PDF but not in our clauses."""
    # We read the PDF again with pymupdf, so Docling doesn't check itself.
    with pymupdf.open(DOCUMENTS_DIR / pdf_name) as pdf:
        lines = [line for page in pdf for line in page.get_text(sort=True).splitlines()]
    pdf_text = "\n".join(line for line in lines if not PAGE_FOOTER.search(line))

    our_text = "\n".join(f"{c.number}. {c.title}\n{c.text}" for c in clauses)

    # Subtracting keeps only the words that the PDF has more of.
    return count_words(pdf_text) - count_words(our_text)


def main() -> None:
    """Check every paper, then show one clause to compare by eye."""
    for paper in PAPERS:
        clauses = read_clauses(paper)
        # isdigit() is True for "9" but not for "front" or "Annex 1".
        numbered = [clause for clause in clauses if clause.number.isdigit()]
        annexes = [clause for clause in clauses if clause.number.startswith("Annex")]
        lost = find_lost_words(paper, clauses)

        print(f"{paper}: {len(numbered)} clauses, {len(annexes)} annexes")
        print(f"  {lost.total()} words lost", dict(lost) if lost else "")

    # removesuffix() lets us type the name with or without ".pdf".
    paper = input("\nWhich paper? (file name) ").strip().removesuffix(".pdf") + ".pdf"
    if paper not in PAPERS:
        print("Choose one of:", ", ".join(PAPERS))
        return

    number = input("Which clause? (such as 8 or Annex 1) ").strip()
    for clause in read_clauses(paper):
        if clause.number.lower() == number.lower():
            print(f"\nPage {clause.page}, {clause.number}. {clause.title}")
            print(clause.text)
            return

    # Say it is missing. Our get_clause tool must do the same, never guess.
    print(f"{paper} has no clause {number}.")


if __name__ == "__main__":
    main()