"""Chat: sends the user's message to the main agent and remembers the chat."""

from typing import Any

from langfuse import propagate_attributes
from mcp import Client

from agents.main_agent.graph import Role, build_main_agent
from agents.shared.tool_loop import MAX_STEPS
from agents.shared.tracing import trace
from config import BANK_URL

# Every chat so far, kept in memory, so restarting the API clears them.
# The role is part of the key, so a customer can never open an employee's chat.
chats: dict[tuple[str, Role], list[dict[str, Any]]] = {}


@trace("chat", "agent")
async def answer_message(session_id: str, role: Role, message: str) -> str:
    """Ask the main agent and return its answer."""
    history = chats.get((session_id, role), [])
    # The old messages let the agent understand "and in Pokhara?".
    state = {"messages": [*history, {"role": "user", "content": message}]}

    # The session ID groups all the questions of one chat in Langfuse.
    with propagate_attributes(session_id=session_id, tags=[role]):
        return await run_agent(session_id, role, state)


async def run_agent(session_id: str, role: Role, state: dict[str, Any]) -> str:
    """Run the main agent and save the chat."""
    async with Client(BANK_URL) as client:
        agent = await build_main_agent(client, role)
        # ainvoke() runs the whole graph and returns the final state.
        result = await agent.ainvoke(state, {"recursion_limit": MAX_STEPS})

    # We save only after success, so a failed run can't damage the chat.
    chats[(session_id, role)] = result["messages"]
    return result["messages"][-1]["content"]
