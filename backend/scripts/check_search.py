"""Quick check: list the clauses that applied on a date, then open one."""

import asyncio
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from config import POLICY_URL


async def call_policy_tool(name: str, inputs: dict[str, Any]) -> dict[str, Any]:
    """Call one policy tool as an employee and return its answer."""
    async with httpx2.AsyncClient(headers={"X-User-Role": "employee"}) as http_client:
        connection = streamable_http_client(POLICY_URL, http_client=http_client)
        async with Client(connection) as client:
            result = await client.call_tool(name, inputs)

    # Stop with the tool's own message if it refused the call.
    if result.is_error:
        raise SystemExit(result.content[0].text)
    return result.structured_content


async def main() -> None:
    """Ask for a product and a date, as our research agent will do later."""
    inputs = {"product": input("Product? (home loan or securities loan) ").strip()}
    day = input("Date? (such as 2026-03-15, or Enter for today) ").strip()
    if day:
        inputs["as_of"] = day

    words = input("Words to search? (or Enter to see all titles) ").strip()
    if words:
        answer = await call_policy_tool("search_policy", inputs | {"words": words})
    else:
        answer = await call_policy_tool("list_clauses", inputs)
    if not answer["paper"]:
        print(answer["note"])
        return

    print(f"\n{answer['paper']['title']}, version {answer['paper']['version']}")
    for clause in answer["clauses"]:
        print(f"  {clause['number']}. {clause['title']}")

    inputs["number"] = input("\nOpen which clause? ")
    answer = await call_policy_tool("get_clause", inputs)
    if answer["clause"]:
        print(f"\nPage {answer['clause']['page']}\n{answer['clause']['text']}")
        for amendment in answer["amendments"]:
            print(f"AMENDED FROM {amendment['valid_from']}: {amendment['new_text']}")
    print("Note:", answer["note"])


if __name__ == "__main__":
    asyncio.run(main())
