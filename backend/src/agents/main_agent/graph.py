"""Main agent: talks to the user and picks which bank tool to use."""

from attr import fields
import asyncio
import json
import operator
from typing import Annotated,Any,TypedDict

from langgraph.graph import END,START, StateGraph
from litellm import acompletion
from mcp import Client

from config import MODEL,REASONING_EFFORT

SYSTEM_PROMPT="""You help people with questions about a bank.Use the tools to find the fact. Never guess or invent an answer.Tools search by district .If the user names a city, use its district .If a tool returns a note, tell a user what it means."""

class AgentState(TypedDict):
  """The data that every step of the graph can read and add to."""

  #operator.add tells LangGraph to add new messages to the list
  messages:Annotated[list[dict[str,Any]],operator.add]

  async def discover_tools(client: Client) -> list[dict[str,Any]]:
    """Ask the MCP service for its tools, in the format the model expects."""
    result=await client.list_tools()
    return [
      {
        "type":"function",
        "function":{
          "name":tool.name,
          "description":tool.description,
          "parameters":tool.input_schema,
        },
      }
      for tool in result.tools
    ]

def build_graph(client:Client,tools:list[dict[str,Any]]):
  """Connect the steps: the model decides, tools run, the model answers."""

  async def call_model(state:AgentState) -> AgentState:
    """Let the model answer or choose a tool."""
    system_message={"role":"system","content":SYSTEM_PROMPT}
    response=await acompletion(
      model=MODEL,
      messages=[system_message,"state["messages]"],
      tools=tools,
      reasoning_effort=REASONING_EFFORT,
    )

    reply=response.choices[0].message
    #keep only the parts that the model needs to see again later.id
    return {"messages":[reply.model_dump(include=fields,exclude_none=True)]}

  async def run_tool