"""Compare two ways to find the right clause, using our 16 test questions."""

import asyncio
import csv
from pathlib import Path
from typing import Any

# pyrefly: ignore[missing-import]
from check_search import call_policy_tool
from litellm import acompletion

from config import MODEL, REASONING_EFFORT

QUESTIONS_FILE = Path(__file__).with_name("search_questions.csv")

PROMPT = (
    "Pick the one clause that most likely answers the question. "
    "Reply with only its number, such as 12 or Annex 2."
)


async def choose_from_titles(question: str, clauses: list[dict[str, Any]]) -> str:
    """Let the model pick a clause number after reading only the titles."""
    titles = "\n".join(f"{clause['number']}: {clause['title']}" for clause in clauses)
    response = await acompletion(
        model=MODEL,
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": f"Question: {question}\n\n{titles}"},
        ],
        reasoning_effort=REASONING_EFFORT,
    )
    # "or ''" is needed because an empty reply arrives as None.
    return (response.choices[0].message.content or "").strip(" .\n")


async def main() -> None:
    """Try both ways on every question, then print the scores."""
    # DictReader turns each line into a dictionary, using the first line as keys.
    with QUESTIONS_FILE.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    word_score = title_score = either_score = 0
    print(f"{'Right':<10}{'Words':<10}{'Titles':<10}Question")

    for row in rows:
        inputs = {"product": row["product"], "as_of": row["as_of"]}
        found = await call_policy_tool(
            "search_policy", inputs | {"words": row["question"]}
        )
        contents = await call_policy_tool("list_clauses", inputs)

        by_words = found["clauses"][0]["number"] if found["clauses"] else "-"
        by_titles = await choose_from_titles(row["question"], contents["clauses"])

        # True counts as 1 and False as 0, so we can add them to a score.
        words_right = by_words.lower() == row["clause"].lower()
        titles_right = by_titles.lower() == row["clause"].lower()
        word_score += words_right
        title_score += titles_right
        either_score += words_right or titles_right
        print(f"{row['clause']:<10}{by_words:<10}{by_titles:<10}{row['question']}")

    print(f"\nWord search: {word_score} of {len(rows)}")
    print(f"Choosing from titles: {title_score} of {len(rows)}")
    print(f"At least one of them: {either_score} of {len(rows)}")


if __name__ == "__main__":
    asyncio.run(main())
