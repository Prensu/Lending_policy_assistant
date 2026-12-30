"""Quick check: ask the bank service for branches in any district."""

import asyncio

from mcp import Client
from config import BANK_URL

async def show_branches(district: str) -> None:
    """Call both location tools and print what they return."""
    # "async with" opens the connection and closes it when we are done.
    async with Client(BANK_URL) as client:
        # Ask the service which tools it has. Our agents will do this too.
        tools_result = await client.list_tools()
        print("Tools found:", [tool.name for tool in tools_result.tools])

        # Send the district to each tool. Later, the AI model will fill this in.
        result = await client.call_tool("find_branches", {"district": district})
        atm_result = await client.call_tool("find_atms", {"district": district})

    # structured_content is the dictionary that the tool returned.
    branches = result.structured_content["branches"]

    if not branches:
        print(result.structured_content["note"])
        print("Districts:", result.structured_content["known_districts"])

    for branch in branches:
        print(branch["name"], "-", branch["phone"])

    atms = atm_result.structured_content["atms"]

    if not atms:
        print("No ATMs found:", atm_result.structured_content["note"])

    for atm in atms:
        print(atm["name"], "-", atm["district"])


if __name__ == "__main__":
    # Ask in the terminal, so we can test any district without editing the code.
    chosen_district = input("Which district? ")

    # asyncio.run() starts the async function and waits for it to finish.
    asyncio.run(show_branches(chosen_district))
