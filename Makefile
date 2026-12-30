# Short commands for this project. Run them from the top folder.

# Lets our Python files find config.py, which lives in backend/src.
export PYTHONPATH := src

# These are command names, not files, so make should always run them.
.PHONY: help install dev services bank policy api frontend check_bank check_policy test check_products check_clauses convert_pdfs export_markdown build_policy_db check_search compare_search check_changes ask

help:
	@echo "make install       Install the Python packages"
	@echo "make dev           Start the backend and the web page together"
	@echo "make services      Start the bank, policy and API services together"
	@echo "make bank          Start only the bank service"
	@echo "make policy        Start only the policy service"
	@echo "make api           Start only the API"
	@echo "make check_bank    Test the bank service"
	@echo "make check_policy  Test the policy service"
	@echo "make convert_pdfs  Read the policy PDFs with Docling (run once)"
	@echo "make export_markdown  Export saved Docling JSON to data/markdown/"
	@echo "make build_policy_db  Save the papers in policy.db"
	@echo "make check_search  Test the policy search tools"
	@echo "make check_clauses Compare extracted clauses with the original PDFs"
	@echo "make test          Run all the automatic tests"

install:
	cd backend && uv sync

# -j4 runs four commands at the same time. Ctrl+C stops them all.
dev:
	$(MAKE) -j4 bank policy api frontend

# -j3 runs three commands at the same time. Ctrl+C stops them all.
services:
	$(MAKE) -j3 bank policy api

bank:
	cd backend && uv run python src/bank_mcp/server.py

policy:
	cd backend && uv run python src/policy_mcp/server.py

api:
	cd backend && uv run python src/api/main.py

check_bank:
	cd backend && uv run python scripts/check_bank.py

check_policy:
	cd backend && uv run python scripts/check_policy.py

test:
	cd backend && uv run pytest

frontend:
	cd frontend && pnpm dev

check_products:
	cd backend && uv run python scripts/check_products.py

check_clauses:
	cd backend && uv run python scripts/check_clauses.py

convert_pdfs:
	cd backend && uv run python src/policy_mcp/ingestion/convert.py

export_markdown:
	cd backend && uv run python scripts/export_markdown.py

build_policy_db:
	cd backend && uv run python src/policy_mcp/ingestion/build_database.py

check_search:
	cd backend && uv run python scripts/check_search.py

compare_search:
	cd backend && uv run python scripts/compare_search.py

check_changes:
	cd backend && uv run python scripts/check_changes.py

ask:
	cd backend && uv run python scripts/ask_agent.py
