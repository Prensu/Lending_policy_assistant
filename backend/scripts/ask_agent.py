"""Quick check: ask one of our agents a question and watch each node run."""

import asyncio

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from agents.main_agent.graph import build_main_agent
from agents.research_agent.graph import build_research_agent
from agents.shared.tool_loop import MAX_STEPS
from agents.shared.tracing import trace
from config import BANK_URL, POLICY_URL


async def ask_main(question: str) -> None:
    """Ask the main agent as an employee, so it can also ask the research agent."""
    async with Client(BANK_URL) as client:
        await watch(await build_main_agent(client, "employee"), question)


async def ask_research(question: str) -> None:
    """Ask the research agent, which has the policy tools."""
    # The policy service refuses everyone who doesn't send this role.
    async with httpx2.AsyncClient(headers={"X-User-Role": "employee"}) as http_client:
        connection = streamable_http_client(POLICY_URL, http_client=http_client)
        async with Client(connection) as client:
            await watch(await build_research_agent(client), question)


# This puts every step of one question into one trace.
@trace("ask_agent", "agent")
async def watch(graph, question: str) -> None:
    """Run the graph once and print what each node adds to the state."""
    # The first state: a conversation with only the user's question.
    state = {"messages": [{"role": "user", "content": question}]}
    settings = {"recursion_limit": MAX_STEPS}

    # ainvoke() gives only the final state. astream() with "updates" gives
    # each node's update as it finishes, so we can watch the loop.
    async for update in graph.astream(state, settings, stream_mode="updates"):
        for node, change in update.items():
            print(f"\n[{node}]")
            # check_answer adds no message when the answer passes.
            if not change.get("messages"):
                print("  passed")
            for message in change.get("messages", []):
                print_message(message)


def print_message(message: dict) -> None:
    """Print a tool request, a tool result, a problem or an answer."""
    if message.get("tool_calls"):
        for call in message["tool_calls"]:
            function = call["function"]
            print(f"  wants {function['name']}({function['arguments']})")
    elif message["role"] == "tool":
        # Results can be long, so we show only the start.
        print(f"  result: {message['content'][:150]}...")
    elif message["role"] == "system":
        print(f"  problem: {message['content']}")
    else:
        print(f"  answer: {message['content']}")


if __name__ == "__main__":
    agent = input("Which agent? (main or research) ").strip()
    question = input("Your question: ")
    asyncio.run(ask_research(question) if agent == "research" else ask_main(question))
