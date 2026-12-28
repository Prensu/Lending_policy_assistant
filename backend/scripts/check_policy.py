"""Quick check: employees can see the policy documents, customers cannot."""

import asyncio

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from config import POLICY_URL



async def try_as(role: str) -> None:
    """Ask for the document list as one kind of user."""
    # Attach the role to every request, the same way our API will do later.
    headers = {"X-User-Role": role}

    async with httpx2.AsyncClient(headers=headers) as http_client:
        # Give MCP our own HTTP client, so the role header is sent with each call.
        connection = streamable_http_client(POLICY_URL, http_client=http_client)

        async with Client(connection) as client:
            result = await client.call_tool("list_documents", {})

    print(f"\nRole: {role}")

    # A refused call does not crash. It comes back marked as an error.
    if result.is_error:
        print(result.content[0].text)
        return

    for document in result.structured_content["documents"]:
        print(document["title"], "- version", document["version"])


async def main() -> None:
    """Try the only two roles our app has."""
    await try_as("employee")
    await try_as("customer")


if __name__ == "__main__":
    asyncio.run(main())