"""Settings for the whole backend, read from the .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Go up from this file to the project folder: src -> backend -> project folder.
PROJECT_DIR = Path(__file__).resolve().parents[2]

# Copy the values from .env into the program, so os.environ can read them.
load_dotenv(PROJECT_DIR / ".env")

# .env values are always text, so we turn the ports into numbers with int().
# The second value is used when .env does not have that setting.
BANK_PORT = int(os.environ.get("BANK_PORT", "8001"))
POLICY_PORT = int(os.environ.get("POLICY_PORT", "8002"))

# The addresses our scripts and agents use to reach each service.
BANK_URL = f"http://127.0.0.1:{BANK_PORT}/mcp"
POLICY_URL = f"http://127.0.0.1:{POLICY_PORT}/mcp"

API_PORT = int(os.environ.get("API_PORT", "8000"))
BANK_PORT = int(os.environ.get("BANK_PORT", "8001"))
POLICY_PORT = int(os.environ.get("POLICY_PORT", "8002"))