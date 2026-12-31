"""Research agent: finds the right policy clause and answers with its source."""

from datetime import date

from mcp import Client

from agents.research_agent.citations import NO_ANSWER, find_citation_problem
from agents.shared.tool_loop import build_tool_loop, discover_tools

# {today} and {no_answer} are filled in below. The model doesn't know the date.
SYSTEM_PROMPT = """You answer bank employees' questions from the bank's policy papers.
Today is {today}.

How to work:
1. Decide which product it is: home loan or securities loan. If it isn't clear, ask.
2. Find the clause with search_policy. If the results don't fit, try other words
   or choose from list_clauses. For what changed, use list_changes. For what a
   memo proposes, or who submitted, supported or approved it, use read_memos.
3. Open the clause with get_clause and read it. If it doesn't answer the question,
   open another one. Stop after 3 clauses that don't help.
4. Answer only from clauses you opened, or changes and memos you read, never from
   your own knowledge.

In the answer:
- After each fact, copy the citation from the tool result exactly, with its square
  brackets. Use square brackets for nothing else.
- If the question has no date, use today's rules and say so.
- Follow the notes that the tools return, such as when an approval is not recorded.
- If two clauses disagree, show both.
- If the papers don't have the answer, or you need to ask something, start with
  {no_answer} and give no policy facts. Don't guess."""


async def build_research_agent(policy_client: Client):
    """Return the research agent: the shared loop with the policy tools."""
    tools = await discover_tools(policy_client)
    prompt = SYSTEM_PROMPT.format(today=date.today().isoformat(), no_answer=NO_ANSWER)
    # We pass the function itself, without (). The loop runs it on each answer.
    return build_tool_loop(policy_client, tools, prompt, find_citation_problem)
