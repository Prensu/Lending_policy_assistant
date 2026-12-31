"""Citation check: plain Python code that checks the sources in an answer."""

import json
import re
from typing import Any

# The model starts with this when it asks something back or finds nothing.
NO_ANSWER = "NO ANSWER:"


def find_citations(text: str) -> set[str]:
    """Return every part in square brackets, such as "[..., clause 7]"."""
    return set(re.findall(r"\[[^\[\]]+\]", text))


def read_citations(messages: list[dict[str, Any]]) -> set[str]:
    """Collect the citation of every clause and change the tools returned."""
    citations = set()
    for message in messages:
        if message["role"] != "tool":
            continue
        try:
            result = json.loads(message["content"])
        except json.JSONDecodeError:
            continue  # A tool error is plain text, so it has no citation.

        # get_clause can also return amendments. list_changes returns changes, and
        # read_memos returns memo parts.
        items = [result]
        for name in ("amendments", "changes", "memo_parts"):
            items += result.get(name, [])
        citations.update(item["citation"] for item in items if "citation" in item)
    return citations


def find_citation_problem(messages: list[dict[str, Any]]) -> str | None:
    """Return what is wrong with the newest answer, or None if it is fine."""
    answer = messages[-1].get("content") or ""
    used = find_citations(answer)
    allowed = read_citations(messages)

    if not used:
        if answer.startswith(NO_ANSWER):
            return None
        return (
            "Your answer has no citation. Open the clause and cite it. If you can't"
            f" answer, or need to ask something, start with {NO_ANSWER}"
        )

    # Sets can be subtracted: this leaves the citations no tool returned.
    wrong = used - allowed
    if wrong:
        return (
            f"No tool returned these citations: {', '.join(sorted(wrong))}."
            f" You can use: {', '.join(sorted(allowed)) or 'none yet'}."
            " Correct the answer, or open the clause you need."
        )
    return None
