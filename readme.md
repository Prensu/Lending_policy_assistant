# Lending Policy Assistant

Lending Policy Assistant is a banking application in development for customers who need branch information and employees who need to check lending rules.

A customer might ask, **“Which branches are in Kaski?”** The answer comes from the bank’s branch directory. An employee might ask, **“Which home loan rule applied when this application was submitted?”** That question requires the policy version in force on the application date, including any amendments. The goal is to give employees a citation they can verify while keeping internal policy documents out of customer responses.

**Available today** — The local backend can look up branches by district, list policy documents for employees, and report service health. You can try these features from the terminal without an LLM API key. Chat, policy text search, and date-specific answers are still in development.

[Architecture](#architecture) · [Project structure](#project-structure) · [Run locally](#run-locally) · [Tests](#tests) · [Troubleshooting](#troubleshooting)

## Architecture

![FastAPI checks both MCP servers. The bank client queries SQLite through Bank MCP, and the policy client requests document metadata through Policy MCP.](docs/Project_Initial_Architecture.jpg)

The two Python clients call their respective Model Context Protocol (MCP) servers directly. FastAPI checks both servers concurrently and combines their health reports into one response.

| Service    | Local endpoint                              | What it does                                                                             |
| ---------- | ------------------------------------------- | ---------------------------------------------------------------------------------------- |
| FastAPI    | [GET /health](http://127.0.0.1:8000/health) | Reports availability of the API and both MCP services                                    |
| Bank MCP   | `127.0.0.1:8001/mcp`                        | `find_branches(district)` runs a parameterized, read-only SQLite query                   |
| Policy MCP | `127.0.0.1:8002/mcp`                        | `list_documents()` checks the role before returning document versions, dates, and status |

> **Local development only.** Policy MCP trusts the caller’s `X-User-Role` header. The check script demonstrates access rules, but callers can set this header themselves. Keep the servers on loopback until the application can verify user identity and role.

## Project structure

```text
lending_policy_assistant/
├── backend/
│   ├── scripts/
│   │   ├── check_bank.py          # Interactive district lookup
│   │   └── check_policy.py        # Employee and customer checks
│   ├── src/
│   │   ├── agents/                # Reserved for LangGraph agents
│   │   ├── api/main.py            # FastAPI health endpoint
│   │   ├── bank_mcp/server.py     # Branch lookup
│   │   ├── policy_mcp/server.py   # Employee-only document listing
│   │   └── config.py              # Shared paths, ports, and URLs
│   ├── tests/test_health.py       # Integration tests
│   └── pyproject.toml             # Python dependencies
├── data/                          # Private local files, excluded from Git
│   ├── bank_info.db
│   └── documents/
│       ├── manifest.json
│       └── *.pdf
├── docs/
│   ├── domain-guide.md
│   ├── Project_Initial_Architecture.jpg
│   ├── reading.md
│   └── Spec.md
├── .env                           # Local settings, excluded from Git
├── .env.example
├── .gitignore
├── Makefile
└── readme.md
```

See the [project specification](docs/Spec.md), [domain guide](docs/domain-guide.md), and [reading notes](docs/reading.md) for more context.

## Run locally

Run all commands from the directory containing the `Makefile`. You’ll need [uv](https://docs.astral.sh/uv/getting-started/installation/), Python 3.12, GNU Make, and curl. On Ubuntu, install missing system tools with `sudo apt install make curl`.

### 1. Prepare the data

Obtain the private data bundle from the project maintainer and place it under `data/` as shown above. A fresh clone excludes these files.

- The bank service expects `data/bank_info.db` with a `branches` table containing `name`, `district`, `province`, and `phone`.
- The policy service reads `data/documents/manifest.json`. It does not yet search the PDFs.

### 2. Start the services

In **terminal 1**, install dependencies and start the backend.

```bash
uv python install 3.12
cp -n .env.example .env
make install
make services
```

The copy preserves existing settings. To change ports, edit `API_PORT`, `BANK_PORT`, or `POLICY_PORT` in `.env` and restart. Leave this terminal running. Press **Ctrl+C** to stop all three services.

### 3. Check the backend

In **terminal 2**, open the same project directory and request the combined health report.

```bash
curl -fsS http://127.0.0.1:8000/health
```

A healthy setup returns the following result.

```json
{ "api": "ok", "bank": "ok", "policy": "ok" }
```

Check all three fields. The API can respond with HTTP 200 while a dependency reports `down`.

### 4. Try both tools

```bash
make check_bank
```

Enter `Kaski` when prompted. The supplied sample should return one branch. An empty result means the sample has no matching record.

```bash
make check_policy
```

The employee request should list six documents with the supplied bundle. The customer request should return `Policy documents are for bank employees only.` This refusal confirms the role check worked.

## Tests

```bash
make test
```

The integration suite starts its own processes on ports `9000–9002` and requires the local data files. It checks normal operation, an offline policy server, and two servers that accept connections but never respond.

Expected result for this version is **3 passed**. The two manual checks above cover the MCP tools separately.

## Troubleshooting

| Symptom                   | First check                                                                                       |
| ------------------------- | ------------------------------------------------------------------------------------------------- |
| `Make: command not found` | Use lowercase `make help` from the project root.                                                  |
| API connection refused    | Check terminal 1 for startup errors and confirm `API_PORT`.                                       |
| Bank reports `down`       | Run `curl -i http://127.0.0.1:8001/health`. Verify database permissions and the `branches` table. |
| Policy reports `down`     | Run `curl -i http://127.0.0.1:8002/health`. Verify the manifest path and JSON syntax.             |
| Port already in use       | Stop duplicate processes or choose distinct ports in `.env`. Tests use fixed ports.               |

To isolate a startup error, stop the combined process and use `make bank`, `make policy`, or `make api` in separate terminals.

## Roadmap

- [ ] Show live service status in a Next.js interface.
- [ ] Route branch questions to Bank MCP through a LangGraph agent.
- [ ] Add an employee research agent that checks policy versions and amendments by date, then cites the relevant document, version, and clause.
- [ ] Trace model calls, tool results, and costs in Langfuse.
