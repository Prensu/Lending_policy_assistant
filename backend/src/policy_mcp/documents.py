"""Policy documents and the dates their rules apply."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from config import PROJECT_DIR

DOCUMENTS_DIR = PROJECT_DIR / "data" / "documents"
CONVERTED_DIR = PROJECT_DIR / "data" / "converted"
DATABASE_FILE = PROJECT_DIR / "data" / "policy.db"


@dataclass(frozen=True)
class PolicyDocument:
    """Metadata for one policy PDF."""

    title: str
    product: str
    kind: str
    version: str
    valid_from: date
    valid_to: date | None
    approval_recorded: bool
    file: str
    # Count these in the PDF's contents page. Only papers have clauses.
    clause_count: int = 0
    annex_count: int = 0


DOCUMENTS = [
    PolicyDocument(
        title="Home Loan Product Paper",
        product="home loan",
        kind="paper",
        version="7",
        valid_from=date(2025, 8, 15),
        valid_to=None,
        approval_recorded=True,
        file="home-loan-v7.pdf",
        clause_count=23,
        annex_count=1,
    ),
    PolicyDocument(
        title="Memo: revision of Home Loan paper",
        product="home loan",
        kind="memo",
        version="1",
        valid_from=date(2025, 8, 15),
        valid_to=None,
        approval_recorded=True,
        file="home-loan-v7-approval-memo.pdf",
    ),
    PolicyDocument(
        title="Memo: amendment of Home Loan paper",
        product="home loan",
        kind="amendment",
        version="1",
        valid_from=date(2026, 1, 5),
        valid_to=None,
        # The PDF leaves the board meeting blank, so answers must say so.
        approval_recorded=False,
        file="home-loan-amendment.pdf",
    ),
    PolicyDocument(
        title="Margin Lending Product Paper",
        product="securities loan",
        kind="paper",
        version="7",
        valid_from=date(2025, 8, 15),
        # Version 8 starts the next day, so only one version applies.
        valid_to=date(2026, 7, 1),
        approval_recorded=True,
        file="securities-loan-v7.pdf",
        clause_count=25,
        annex_count=5,
    ),
    PolicyDocument(
        title="Securities Loan Product Paper",
        product="securities loan",
        kind="paper",
        version="8",
        valid_from=date(2026, 7, 2),
        valid_to=None,
        approval_recorded=True,
        file="securities-loan-v8.pdf",
        clause_count=25,
        annex_count=5,
    ),
    PolicyDocument(
        title="Memo: revision and renaming to Securities Loan",
        product="securities loan",
        kind="memo",
        version="1",
        valid_from=date(2026, 7, 2),
        valid_to=None,
        approval_recorded=True,
        file="securities-loan-v8-memo.pdf",
    ),
]


def converted_file(pdf_name: str) -> Path:
    """Return where Docling's result for this PDF is saved."""
    # with_suffix() changes "home-loan-v7.pdf" to "home-loan-v7.json".
    return (CONVERTED_DIR / pdf_name).with_suffix(".json")
