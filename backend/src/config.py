"""Settings for the whole backend, read from the .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Go up from this file to the project folder: src -> backend -> project folder.
PROJECT_DIR = Path(__file__).resolve().parents[2]

# Copy the values from .env into the program, so os.environ can read them.
load_dotenv(PROJECT_DIR / ".env")


def read_setting(name: str) -> str:
    """Return a setting from .env, or stop with a clear message."""
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is missing. Add it to .env (see .env.example).")
    return value


SERVICE_HOST = read_setting("SERVICE_HOST")

# .env values are always text, so we turn the ports into numbers with int().
API_PORT = int(read_setting("API_PORT"))
BANK_PORT = int(read_setting("BANK_PORT"))
POLICY_PORT = int(read_setting("POLICY_PORT"))

# The address of our web page. The API accepts browser calls only from here.
WEB_URL = read_setting("WEB_URL")

# The addresses our scripts and agents use to reach each service.
BANK_URL = f"http://{SERVICE_HOST}:{BANK_PORT}/mcp"
POLICY_URL = f"http://{SERVICE_HOST}:{POLICY_PORT}/mcp"

MODEL=read_setting("MODEL")
REASONING_EFFORT=read_setting("REASONING_EFFORT")


