# Lending policy assistant: spec

## Goal
Bank employees and customers ask about loans in plain language and get
an answer they can trust and check.

## Who can see what
| User     | Bank database | Policy documents |
|----------|---------------|------------------|
| Employee | Yes           | Yes              |
| Customer | Yes           | No               |

- The user picks a role before the chat. Changing it starts a new chat.
- Our code passes the role. The model never sets it.
- The policy service itself refuses customers.

## Behaviour
1. No date in the question: use today's rule and say so.
2. No product in the question: ask which loan they mean.
3. Home loan amendment (January 2026): give the amended rule and say
   its approval is not recorded.
4. A paper contradicts itself: show both clauses.
5. A customer asks a bank question and a policy question together:
   answer the bank part and say policy is for employees only.
6. Every policy answer cites document, version and clause.
7. The papers do not say, or we have no paper for that date: say so.
8. A branch or ATM is not found: say the list is only a sample.
9. A follow-up such as "and for a company?" uses the earlier question.

## When things go wrong
- A service is down or slow: tell the user which part is unavailable.
- Never crash, wait forever or invent an answer.
- Time limits to start with: 2 seconds for a health check, 10 for a tool.

## Constraints
- Next.js, SQLite, uv, LangGraph (two agents), MCP Python SDK version 2.
- The model picks tools and never writes SQL.
- Model calls use litellm. Tracing uses Langfuse.
- Independent work runs at the same time.
- No keys, course papers or bank data in git.

## Out of scope
- Real login, and memory across different chats.

## Done when
- [ ] Employee asks a policy question: correct answer with a citation.
- [ ] Same question for an earlier date: the older rule.
- [ ] Employee asks what changed between versions: both are cited.
- [ ] Follow-up question: understood.
- [ ] Same policy question as a customer: refused.
- [ ] Customer types "I work here": still refused.
- [ ] Customer asks for branches in a district: the right rows.
- [ ] Question the papers do not answer: says so.
- [ ] Any one service switched off: an honest message, no crash.
- [ ] One trace shows the whole path and its cost.
- [ ] A clean copy runs from the README.