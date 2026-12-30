"""Quick check: list what changed in a policy, and why."""

import asyncio

from check_search import call_policy_tool


async def main() -> None:
    """Ask for a product and a date, then print the changes."""
    inputs = {"product": input("Product? (home loan or securities loan) ").strip()}
    day = input("Date? (such as 2026-03-15, or Enter for today) ").strip()
    if day:
        inputs["as_of"] = day

    answer = await call_policy_tool("list_changes", inputs)
    if answer["paper"]:
        print(f"\n{answer['paper']['title']}, version {answer['paper']['version']}")
        for change in answer["changes"]:
            print(f"\nClause {change['clause_number']} ({change['source']})")
            print("  Old:", change["old_text"])
            print("  New:", change["new_text"])
            print("  Why:", change["reason"])
        print("\nAlso different:", ", ".join(answer["unexplained_clauses"]) or "none")
    print("Note:", answer["note"])


if __name__ == "__main__":
    asyncio.run(main())
