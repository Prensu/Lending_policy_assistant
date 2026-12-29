# Short commands for this project. Run them from the top folder.

# Lets our Python files find config.py, which lives in backend/src.
export PYTHONPATH := src

# These are command names, not files, so make should always run them.
.PHONY: help install services bank policy api frontend check_bank check_policy test check_products

help:
	@echo "make install       Install the Python packages"
	@echo "make services      Start the bank, policy and API services together"
	@echo "make bank          Start only the bank service"
	@echo "make policy        Start only the policy service"
	@echo "make api           Start only the API"
	@echo "make check_bank    Test the bank service"
	@echo "make check_policy  Test the policy service"
	@echo "make test          Run all the automatic tests"

install:
	cd backend && uv sync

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
