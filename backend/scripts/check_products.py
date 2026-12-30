"""Quick check: search the bank's products and open the best match."""

import asyncio

from mcp import Client

from config import BANK_URL


async def show_products(keywords: str) -> None:
    """Search for products, then print the details of the first one."""
    async with Client(BANK_URL) as client:
        result = await client.call_tool("search_products", {"keywords": keywords})
        products = result.structured_content["products"]

        for product in products:
            print("-", product["name"], f"({product['category']})")

        if not products:
            print(result.structured_content["note"])
            return

        # Use a name from the first tool as the input of the second tool.
        # Our agent will chain the two tools in the same way.
        details = await client.call_tool("get_product", {"name": products[0]["name"]})

    print("\nBest match:", details.structured_content["product"]["name"])
    # [:300] prints only the first 300 letters, because some texts are very long.
    print(details.structured_content["product"]["description"][:300])
    print("Note:", details.structured_content["note"])


if __name__ == "__main__":
    asyncio.run(show_products(input("Which product? ")))