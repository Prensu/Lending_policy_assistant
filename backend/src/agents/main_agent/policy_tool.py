"""ask_policy: lets the main agent use the research agent like a tool.

This connects the two agents. The main agent asks for ask_policy as it asks for
any other tool, and the research agent runs its own graph to find the answer.
"""

import asyncio
import logging
import re
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from agents.research_agent.citations import find_citations
from agents.research_agent.graph import build_research_agent
from agents.shared.tool_loop import MAX_STEPS
from agents.shared.tracing import trace
from config import POLICY_URL

# Shorter than the API's 60 seconds, so the main agent can still reply.
POLICY_TIMEOUT_SECONDS = 40

# The model reads this to know when and how to use the tool.
ASK_POLICY = {
    "type": "function",
    "function": {
        "name": "ask_policy",
        "description": (
            "Ask the policy expert about the bank's lending rules: limits, approval,"
            " conditions, what changed, or what a memo proposes and who signed it."
            " The expert can't see this chat, so write a complete question with the"
            " loan type and any date."
        ),
        "parameters": {
            "type": "object",
            "properties": {"question": {"type": "string"}},
            "required": ["question"],
        },
    },
}


@trace("research_agent", "agent")
async def ask_policy(question: str) -> str:
    """Run the research agent and return its final answer."""
    state = {"messages": [{"role": "user", "content": question}]}
    # Our code sends the role. The policy service refuses everyone without it.
    headers = {"X-User-Role": "employee"}
    try:
        async with (
            asyncio.timeout(POLICY_TIMEOUT_SECONDS),
            httpx2.AsyncClient(headers=headers) as http_client,
            Client(
                streamable_http_client(POLICY_URL, http_client=http_client)
            ) as client,
        ):
            agent = await build_research_agent(client)
            result = await agent.ainvoke(state, {"recursion_limit": MAX_STEPS})
    except Exception:
        # The bank part of the answer must still work, so we don't stop here.
        logging.exception("The research agent could not answer")
        return "The policy service is not available right now. Tell the user."

    # The research agent's other messages stay here. Only its answer goes back.
    return result["messages"][-1]["content"]


def find_policy_problem(messages: list[dict[str, Any]]) -> str | None:
    """Check that the main agent kept the research agent's citations."""
    allowed: set[str] = set()  # From the whole chat.
    new: set[str] = set()  # Only from the newest question.
    for message in messages:
        if message["role"] == "user":
            new = set()
        elif message["role"] == "tool":
            # Bank results also have square brackets, but never ", version ".
            found = {
                citation
                for citation in find_citations(message["content"])
                if re.search(r", version \S+, ", citation)
            }
            allowed |= found
            new |= found

    used = find_citations(messages[-1].get("content") or "")
    wrong = used - allowed
    if wrong:
        return (
            f"These citations are not from ask_policy: {', '.join(sorted(wrong))}."
            " Use only its citations, copied exactly, and no other square brackets."
        )
    if new and not used:
        return (
            "Your answer lost its sources. Put these after the facts they support:"
            f" {', '.join(sorted(new))}."
        )
    return None
