"""The loop that both agents use: ask the model, run tools, ask again.

This is your Week 1 "while True" loop, drawn as a graph:

    START -> call_model -> does the model want a tool?
                 ^            | yes            | no
                 |            v                v
                 +------- run_tools           END

An agent can have one more node before END, called check_answer. If it finds a
problem, it sends the model back to call_model to correct the answer.
"""

import asyncio
import json
import operator
from collections.abc import Awaitable, Callable
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from litellm import acompletion
from mcp import Client

from agents.shared.tracing import record_usage, start_step
from config import MODEL, REASONING_EFFORT

# How many times the model may correct an answer before we stop.
MAX_CORRECTIONS = 2
# Stop after this many graph steps, in case the agent goes round in circles.
MAX_STEPS = 20

# --- 1. STATE: the data that travels through the graph ---


class AgentState(TypedDict):
    """The shared dictionary. Every node can read it and add to it."""

    # Annotated[type, reducer] tells LangGraph how to save an update.
    # A normal field is replaced. With operator.add, the new list is added to
    # the end of the old one, like messages.append() in Week 1.
    messages: Annotated[list[dict[str, Any]], operator.add]
    # The same reducer on a number counts up: returning 1 adds 1 to the total.
    corrections: Annotated[int, operator.add]
    # No reducer here, so each check replaces the old result.
    problem: str | None


async def discover_tools(client: Client) -> list[dict[str, Any]]:
    """Ask the MCP service for its tools, in the format the model expects."""
    result = await client.list_tools()
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                # The model reads the description to decide which tool fits.
                "description": tool.description,
                "parameters": tool.input_schema,
            },
        }
        for tool in result.tools
    ]


def build_tool_loop(
    client: Client,
    tools: list[dict[str, Any]],
    system_prompt: str,
    find_problem: Callable[[list[dict[str, Any]]], str | None] | None = None,
    local_tools: dict[str, Callable[..., Awaitable[str]]] | None = None,
):
    """Create the nodes, connect them, and return a graph we can run.

    find_problem is optional: a function that checks the final answer.
    local_tools is optional: tools that are our own functions, not on the service.

    The nodes are inside this function so they can use client and tools.
    LangGraph itself gives a node only the state.
    """

    # --- 2. NODES: functions that read the state and return an update ---

    async def call_model(state: AgentState) -> AgentState:
        """Node 1: the model answers, or asks for a tool."""
        system_message = {"role": "system", "content": system_prompt}
        with start_step("call_model", "generation", model=MODEL) as step:
            response = await acompletion(
                model=MODEL,
                # * puts every earlier message into this list. The model remembers
                # nothing by itself, so we send the whole conversation each time.
                messages=[system_message, *state["messages"]],
                tools=tools,
                reasoning_effort=REASONING_EFFORT,
            )
            record_usage(step, response)
        reply = response.choices[0].message

        # Keep only the parts that the model needs to see again later.
        fields = {"role", "content", "tool_calls"}
        message = reply.model_dump(include=fields, exclude_none=True)

        # We return only the new message. The reducer adds it to the old ones.
        return {"messages": [message]}

    async def run_one_tool(tool_call: dict[str, Any]) -> dict[str, Any]:
        """Run one tool, ours or the MCP service's. This is a helper, not a node."""
        name = tool_call["function"]["name"]
        # The model sends its inputs as JSON text, so we turn it into a dict.
        inputs = json.loads(tool_call["function"]["arguments"])

        with start_step(name, "tool"):
            if local_tools and name in local_tools:
                text = await local_tools[name](**inputs)
            else:
                result = await client.call_tool(name, inputs)
                text = "\n".join(
                    part.text for part in result.content if part.type == "text"
                )
        # The id tells the model which of its requests this result answers.
        return {"role": "tool", "tool_call_id": tool_call["id"], "content": text}

    async def run_tools(state: AgentState) -> AgentState:
        """Node 2: run every tool the model asked for, all at the same time."""
        # [-1] is the newest message: the model's request from call_model.
        tool_calls = state["messages"][-1]["tool_calls"]
        results = await asyncio.gather(*[run_one_tool(call) for call in tool_calls])
        return {"messages": results}

    async def check_answer(state: AgentState) -> AgentState:
        """Node 3: check the answer with plain code, not with the model."""
        with start_step("check_answer", "guardrail") as step:
            problem = find_problem(state["messages"])
            step.update(metadata={"passed": problem is None})
        if not problem:
            return {"problem": None}

        if state["corrections"] >= MAX_CORRECTIONS:
            # An honest message is better than an answer we can't trust.
            text = "I couldn't confirm the source of my answer, so I can't give it."
            return {
                "problem": None,
                "messages": [{"role": "assistant", "content": text}],
            }

        # Tell the model what is wrong. "system" means our code wrote this, so
        # it can't be mistaken for a question from the user.
        return {
            "problem": problem,
            "corrections": 1,
            "messages": [{"role": "system", "content": problem}],
        }

    # --- 3. ROUTERS: decide where to go next. They don't change the state ---

    def should_continue(state: AgentState) -> str:
        """Return the name of the next node, or END to stop."""
        # .get() gives None when the model answered without asking for a tool.
        if state["messages"][-1].get("tool_calls"):
            return "run_tools"
        return "check_answer" if find_problem else END

    def after_check(state: AgentState) -> str:
        """Go back to the model if the check found a problem."""
        return "call_model" if state["problem"] else END

    # --- 4. GRAPH: add the nodes, then connect them with edges ---

    builder = StateGraph(AgentState)

    # We write call_model, not call_model(). LangGraph runs it later.
    builder.add_node("call_model", call_model)
    builder.add_node("run_tools", run_tools)

    # A normal edge always goes to the same place.
    builder.add_edge(START, "call_model")
    # A conditional edge asks should_continue. The list shows its choices.
    after_model = "check_answer" if find_problem else END
    builder.add_conditional_edges(
        "call_model", should_continue, ["run_tools", after_model]
    )
    # This edge makes the loop: the model reads the results and decides again.
    builder.add_edge("run_tools", "call_model")

    # Only an agent with a find_problem function gets the third node.
    if find_problem:
        builder.add_node("check_answer", check_answer)
        builder.add_conditional_edges("check_answer", after_check, ["call_model", END])

    # compile() checks the graph and makes it ready to run.
    return builder.compile()
