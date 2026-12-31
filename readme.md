# Lending Policy Assistant

Lending Policy Assistant is a banking chat application for customers who need branch and product information, and for employees who need to check lending rules.

A customer might ask, **“Which branches are in Kaski?”** The answer comes from the bank’s database. An employee might ask, **“Which home loan rule applied when this application was submitted?”** That question needs the policy version in force on the application date, including any amendments. The employee gets a citation they can check, and customers never see internal policy documents.

**Available today**

- A chat page where the user picks a role, employee or customer, before asking.
- A main agent that answers from the bank database, and a research agent that searches the policy papers for employees.
- Version-aware policy search and memo retrieval, with citations for policy answers.
- A status page, and Langfuse traces with time, tokens, and cost.

The final end-to-end tests are not finished. See [Known limits](#known-limits) and the [Roadmap](#roadmap).

[Architecture](#architecture) · [Project structure](#project-structure) · [Run locally](#run-locally) · [Commands](#commands) · [Tests](#tests) · [Known limits](#known-limits) · [Troubleshooting](#troubleshooting)

### RAG pipeline

![Lending Policy Assistant RAG pipeline](docs/Lending-Policy-RAG-Pipeline.jpg)

## Architecture

![The chat page sends the question and role to FastAPI. The main agent uses Bank MCP for bank questions and, for employees only, asks the research agent, which uses Policy MCP. Both MCP servers read SQLite databases.](docs/architecture-final-design.jpg)

| Service    | Local address           | What it does                                                        |
| ---------- | ----------------------- | ------------------------------------------------------------------- |
| Web page   | `http://localhost:3000` | Chat page, and a service status page at `/status`                   |
| FastAPI    | `127.0.0.1:8000`        | `POST /chat` runs the main agent. `GET /health` checks the services |
| Bank MCP   | `127.0.0.1:8001/mcp`    | Tools that read branches, ATMs, and products                        |
| Policy MCP | `127.0.0.1:8002/mcp`    | Tools that read the policy papers. Refuses anyone but employees     |

### How a question is answered

1. The page sends the message and the role to FastAPI. Our code passes the role on, and the model never sets it.
2. The main agent picks tools. Bank questions go to Bank MCP. For an employee’s policy question, it calls `ask_policy`, which runs the research agent.
3. The research agent searches or opens policy clauses, recorded changes, and memo sections as needed, then answers with citations returned by the tools.
4. Code checks that each citation really came from a tool. After two failed corrections, the user is told that the source could not be confirmed.

Both agents use the same LangGraph loop in `agents/shared/tool_loop.py`. They find their tools at run time over the Model Context Protocol (MCP). The model picks a tool and its inputs, but never writes SQL.

### Tools

| Server     | Tool              | What it returns                                        |
| ---------- | ----------------- | ------------------------------------------------------ |
| Bank MCP   | `find_branches`   | Branches in a district                                 |
| Bank MCP   | `find_atms`       | ATMs in a district                                     |
| Bank MCP   | `search_products` | Product names that match a few keywords                |
| Bank MCP   | `get_product`     | The full description of one product                    |
| Policy MCP | `list_documents`  | Policy documents with their versions and dates         |
| Policy MCP | `list_clauses`    | Clause numbers and titles of the paper valid on a date |
| Policy MCP | `search_policy`   | The five clauses that best match some words            |
| Policy MCP | `get_clause`      | The full text of one clause, with any amendment        |
| Policy MCP | `list_changes`    | What changed in a version, and why                     |
| Policy MCP | `read_memos`      | Memo sections, including purpose and signatures        |

### How the policy papers are prepared

This runs once, before the first start, and again when a paper changes.

1. **Docling** reads the policy PDFs and saves converted JSON. For policy papers it identifies headings, text, and table locations.
2. **PyMuPDF** reads the content of tables and extracts memo sections. It also finds the Home Loan checklist that Docling identifies as a form.
3. **`clauses.py`** splits each paper so that one clause or annex is one chunk. Memo sections and recorded changes are extracted separately.
4. **`build_database.py`** saves the results in `policy.db`: `documents`, `clauses`, `changes`, and `memo_parts`. It also builds an SQLite FTS5 index for keyword search and stops if the expected clause counts do not match.

Keep `data/converted/`: the database build reads the saved Docling JSON. Its original table content is not the final table extraction; the rebuilt database contains the PyMuPDF results. `make export_markdown` exports the Docling representation, not the updated PyMuPDF tables.

The versions and dates come from a list kept by hand in `policy_mcp/documents.py`. SQL uses those dates to pick the right paper before anything is searched.

> **Local development only.** There is no login. The user chooses a role on the page, and Policy MCP trusts the `X-User-Role` header. Keep the servers on this computer until the application can verify who the user is.

> **Data leaves this computer.** Questions, bank results, and the policy text that the agents read are sent to the model provider. Langfuse receives step names, time, tokens, cost, the role, and a random chat ID, but no questions, answers, or policy text.

## Project structure

```text
lending_policy_assistant/
├── backend/
│   ├── scripts/                   # Manual checks, run with make
│   ├── src/
│   │   ├── agents/
│   │   │   ├── main_agent/        # Talks to the user and picks tools
│   │   │   ├── research_agent/    # Finds policy clauses and checks citations
│   │   │   └── shared/            # The LangGraph loop and tracing
│   │   ├── api/                   # FastAPI: /chat and /health
│   │   ├── bank_mcp/              # Branch, ATM, and product tools
│   │   ├── policy_mcp/
│   │   │   ├── ingestion/         # PDFs to policy.db, run once
│   │   │   ├── tools/             # Search and change tools
│   │   │   ├── access.py          # Employee-only check
│   │   │   └── documents.py       # Versions and dates of each document
│   │   └── config.py              # Reads the settings from .env
│   ├── tests/test_health.py       # Integration tests
│   └── pyproject.toml             # Python dependencies
├── data/                          # Private local files, excluded from Git
│   ├── bank_info.db
│   ├── documents/*.pdf
│   ├── converted/                 # Created by make convert_pdfs
│   └── policy.db                  # Created by make build_policy_db
├── docs/                          # Spec, domain guide, reading notes, diagrams
├── frontend/                      # Next.js chat and status pages
├── .env                           # Local settings, excluded from Git
├── .env.example
├── Makefile
└── readme.md
```

See the [project specification](docs/Spec.md), [domain guide](docs/domain-guide.md), and [reading notes](docs/reading.md) for more context.

## Run locally

Run all commands from the directory containing the `Makefile`. You’ll need:

- [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.12
- Node.js 22.13 or newer and [pnpm](https://pnpm.io/installation)
- GNU Make and curl. On Ubuntu, install them with `sudo apt install make curl`
- An API key for the model provider, and Langfuse keys for tracing

### 1. Install the packages

```bash
uv python install 3.12
make install
cd frontend && pnpm install && cd ..
```

### 2. Add the settings

```bash
cp -n .env.example .env
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > frontend/.env.local
```

Open `.env` and fill in `OPENAI_API_KEY` and the Langfuse keys. If you change `API_PORT`, change the address in `frontend/.env.local` too.

### 3. Prepare the data

Obtain the private data bundle from the project maintainer and place `bank_info.db` and the policy PDFs under `data/` as shown above. A fresh clone excludes these files. Then build the policy database.

```bash
make convert_pdfs
make build_policy_db
```

`make convert_pdfs` is slow, and downloads Docling’s models the first time. With the supplied bundle, the second command should report 6 documents, 84 clauses and annexes, 14 changes, and 15 memo sections.

### 4. Start the application

```bash
make dev
```

Open `http://localhost:3000`, pick a role, and ask a question. Use `localhost`, not `127.0.0.1`, because the API only accepts calls from that address. Press **Ctrl+C** to stop everything.

### 5. Try it

| Role     | Question                                           | What should happen                                   |
| -------- | -------------------------------------------------- | ---------------------------------------------------- |
| Customer | Which branches are in Kaski?                       | The matching branches, with a note about the sample  |
| Employee | Who approves a home loan?                          | The rule, with document, version, and clause         |
| Employee | What changed in the current securities loan paper? | The changes, with citations                          |
| Customer | Who approves a home loan?                          | A reply that lending policies are for employees only |

To check the services without the chat page, request the health report.

```bash
curl -fsS http://127.0.0.1:8000/health
```

```json
{ "api": "ok", "bank": "ok", "policy": "ok" }
```

Check all three fields. The API can respond with HTTP 200 while a service reports `down`.

## Commands

| Command                                                 | What it does                                                                   |
| ------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `make dev`                                              | Starts the three services and the web page                                     |
| `make services`                                         | Starts only the three services                                                 |
| `make bank`, `make policy`, `make api`, `make frontend` | Starts one part, which makes its errors easier to read                         |
| `make ask`                                              | Asks one agent in the terminal and shows each step                             |
| `make convert_pdfs`, `make build_policy_db`             | Prepares the policy papers                                                     |
| `make export_markdown`                                  | Saves the converted papers as Markdown for reading                             |
| `make check_bank`, `make check_products`                | Tries the bank tools                                                           |
| `make check_policy`                                     | Shows that employees get the list and customers don’t                          |
| `make check_search`, `make check_changes`               | Tries the policy tools                                                         |
| `make check_clauses`                                    | Re-extracts clauses, compares them with the PDFs, and prints a selected clause |
| `make compare_search`                                   | Scores the search on 16 test questions                                         |
| `make test`                                             | Runs the automatic tests                                                       |

The check commands that call a service need `make services` running in another terminal. `make ask` and `make compare_search` also call the model, which costs money.

## Tests

```bash
make test
```

The integration tests start their own processes on ports `9000–9002`. They need `.env` and the local data files, but don’t call the model. They check that `/health` is right when everything works, when the policy server is off, and when two servers accept connections but never respond.

Expected result for this version is **3 passed**. The agents and the chat page have no automatic tests yet.

**Search test.** On 16 test questions, word search found the right clause for 11, choosing from clause titles found 12, and at least one of the two was right for 14. The research agent can use both, so the project doesn’t use a vector database.

## Known limits

- The citation check verifies that a citation was returned by a tool. It does not prove that the answer matches the cited text.
- Chat history is kept in the API’s memory, so restarting the API clears it.
- `/health` checks that the policy PDFs exist, but not `policy.db`.
- The Home Loan checklist is extracted with PyMuPDF; empty forms in Annexes 3 and 4 of the securities papers can still be messy.
- Memo lookup uses the rule start date rather than the date written on the memo. The research agent can run out of steps, and the current error message can incorrectly say the policy service is unavailable.
- An explicit request for an older version without a date once returned the current version. Version selection needs further testing.
- The Home Loan amendment PDF does not record board approval; do not describe it as confirmed approved or unapproved.
- Document versions and dates are entered by hand, so each new paper needs a new entry in `documents.py`.
- Answers can be long and slow.

## Troubleshooting

| Symptom                                | First check                                                                                   |
| -------------------------------------- | --------------------------------------------------------------------------------------------- |
| `Make: command not found`              | Use lowercase `make help` from the project root.                                              |
| `... is missing. Add it to .env`       | Copy that setting from `.env.example` into `.env`, then restart.                              |
| The page can’t reach the API           | Open `http://localhost:3000`, and check `frontend/.env.local` and `WEB_URL` in `.env`.        |
| “The assistant could not answer”       | Read the error in the terminal. Check `MODEL` and `OPENAI_API_KEY`.                           |
| “The answer took too long”             | An answer stops after 60 seconds. Ask a shorter question, or use `make ask` to see each step. |
| Policy answers fail, bank answers work | Check that `data/policy.db` exists. If not, run the two commands in step 3.                   |
| Bank reports `down`                    | Run `curl -i http://127.0.0.1:8001/health`. Check `data/bank_info.db`.                        |
| Policy reports `down`                  | Run `curl -i http://127.0.0.1:8002/health`. Check that all the PDFs are in `data/documents/`. |
| Port already in use                    | Stop duplicate processes or choose other ports in `.env`. Tests use fixed ports.              |

After a change in the code or in `.env`, restart and click **New chat**.

## Roadmap

- [x] Show live service status in a Next.js interface.
- [x] Route branch questions to Bank MCP through a LangGraph agent.
- [x] Add an employee research agent that checks policy versions and amendments by date, then cites the document, version, and clause.
- [x] Trace model calls and tool calls, with their cost, in Langfuse.
- [ ] Run every final test in the [specification](docs/Spec.md) and record the results.
- [ ] Make answers shorter and faster.
- [x] Extract the Home Loan checklist and policy tables with PyMuPDF.
- [x] Extract memo sections and expose them through `read_memos`.
- [ ] Investigate memo dates and explicit version selection, and report agent step-limit errors accurately.
- [ ] Improve extraction of securities annex forms and add `policy.db` to the health check.
- [ ] Add automatic tests for the agents.
- [ ] Write the design note.

## Daily log — Week 2

### 2026-12-31

- **Did:** Added PyMuPDF extraction for policy tables and memos. Stored memo sections and changes in SQLite, added `read_memos`, and connected memo retrieval to the research agent. Tested answers about amendments, exceptions, tables, and historical versions.
- **Learned:** How table extraction, memo sections, and recorded changes support policy research and citations. Learned why explicit policy versions and dates matter when answering historical questions.
- **Stuck on:** Some securities annex forms remain messy. A memo question reached the research agent's step limit and produced a misleading service-unavailable message. One request naming an older version without a date returned the current version.
- **Next:** Investigate memo dates and version selection, improve the step-limit error message, review annex extraction, and finish end-to-end tests and documentation.
