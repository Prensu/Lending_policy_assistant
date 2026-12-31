"""Builds policy.db from the converted papers. Run it again if a paper changes."""

import sqlite3

from policy_mcp.documents import DATABASE_FILE, DOCUMENTS, PolicyDocument
from policy_mcp.ingestion.clauses import Clause, read_clauses
from policy_mcp.ingestion.changes import read_changes
from policy_mcp.ingestion.memos import read_memo

# clauses_index is the FTS5 word index. "content" tells it to reuse the text in
# our clauses table, and "porter" lets "loans" also match "loan".
CREATE_TABLES = """
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    product TEXT NOT NULL,
    kind TEXT NOT NULL,
    version TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    approval_recorded INTEGER NOT NULL,
    file TEXT NOT NULL UNIQUE
);
CREATE TABLE clauses (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    number TEXT NOT NULL,
    title TEXT NOT NULL,
    page INTEGER NOT NULL,
    text TEXT NOT NULL,
    UNIQUE (document_id, number)
);
CREATE TABLE changes (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    clause_number TEXT NOT NULL,
    page INTEGER NOT NULL,
    old_text TEXT NOT NULL,
    new_text TEXT NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE memo_parts (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    title TEXT NOT NULL,
    page INTEGER NOT NULL,
    text TEXT NOT NULL
);
CREATE VIRTUAL TABLE clauses_index USING fts5(
    title, text, content='clauses', content_rowid='id', tokenize='porter'
);
"""


def check_counts(document: PolicyDocument, clauses: list[Clause]) -> None:
    """Stop the build if a paper has missing or extra clauses."""
    # True counts as 1, so sum() counts the clauses that match.
    clause_count = sum(clause.number.isdigit() for clause in clauses)
    annex_count = sum(clause.number.startswith("Annex") for clause in clauses)

    expected = (document.clause_count, document.annex_count)
    if (clause_count, annex_count) != expected:
        # SystemExit stops the program and prints only this message.
        raise SystemExit(
            f"{document.file}: found {clause_count} clauses and {annex_count} annexes, "
            f"but documents.py expects {expected[0]} and {expected[1]}. "
            "policy.db was not changed."
        )


def build_database() -> None:
    """Read every document, then save them all in a new policy.db."""
    documents, clauses, changes, memo_parts = [], [], [], []

    # enumerate() counts for us, so each document gets an id: 1, 2, 3...
    for document_id, document in enumerate(DOCUMENTS, start=1):
        documents.append(
            (
                document_id,
                document.title,
                document.product,
                document.kind,
                document.version,
                # SQLite has no date type. Text such as "2026-07-02" sorts and
                # compares correctly, so we save dates that way.
                document.valid_from.isoformat(),
                document.valid_to.isoformat() if document.valid_to else None,
                document.approval_recorded,
                document.file,
            )
        )

        # Papers have clauses. The memos and the amendment have change tables.
        if document.kind == "paper":
            paper_clauses = read_clauses(document.file)
            check_counts(document, paper_clauses)
            clauses += [
                (document_id, clause.number, clause.title, clause.page, clause.text)
                for clause in paper_clauses
                # The front pages hold no rules, so we don't search them.
                if clause.number != "front"
            ]
        else:
            changes += [
                (
                    document_id,
                    change.clause_number,
                    change.page,
                    change.old_text,
                    change.new_text,
                    change.reason,
                )
                for change in read_changes(document.file)
            ]
            memo_parts += [
                (document_id, part.title, part.page, part.text)
                for part in read_memo(document.file)
            ]

    # We only remove the old file now, when all the reading has worked.
    DATABASE_FILE.unlink(missing_ok=True)
    database = sqlite3.connect(DATABASE_FILE)

    # "with" saves all the rows together, or none if there is an error.
    with database:
        database.executescript(CREATE_TABLES)
        database.executemany(
            "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", documents
        )
        database.executemany(
            "INSERT INTO clauses (document_id, number, title, page, text)"
            " VALUES (?, ?, ?, ?, ?)",
            clauses,
        )
        database.executemany(
            "INSERT INTO changes"
            " (document_id, clause_number, page, old_text, new_text, reason)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            changes,
        )
        database.executemany(
            "INSERT INTO memo_parts (document_id, title, page, text)"
            " VALUES (?, ?, ?, ?)",
            memo_parts,
        )
        # Fill the word index from the clauses table.
        database.execute("INSERT INTO clauses_index(clauses_index) VALUES ('rebuild')")
    database.close()

    print(f"Saved {len(documents)} documents, {len(clauses)} clauses and annexes,")
    print(f"{len(changes)} changes and {len(memo_parts)} memo parts")
    print(f"in {DATABASE_FILE.name}")


if __name__ == "__main__":
    build_database()