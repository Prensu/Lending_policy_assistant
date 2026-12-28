"""Tests for the API health page: does it tell the truth about each service?"""

import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]

# Different ports from .env, so tests can run while "make services" is on.
API_PORT, BANK_PORT, POLICY_PORT = 9000, 9001, 9002
HEALTH_URL = f"http://127.0.0.1:{API_PORT}/health"

TEST_SETTINGS = {
    **os.environ,  # ** copies every existing setting into this dictionary.
    "PYTHONPATH": "src",
    "API_PORT": str(API_PORT),
    "BANK_PORT": str(BANK_PORT),
    "POLICY_PORT": str(POLICY_PORT),
}


def wait_until_ready(port: int, program: subprocess.Popen) -> None:
    """Wait until a program accepts connections, for at most 30 seconds."""
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        # poll() gives None while the program is still running.
        assert program.poll() is None, f"The program for port {port} stopped early."
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            return
        except OSError:
            time.sleep(0.2)
    raise AssertionError(f"Nothing started on port {port}.")


# @contextmanager lets us write "with running(...)". The code before "yield"
# runs at the start, and the code after it runs at the end.
@contextmanager
def running(services: dict[str, int]) -> Iterator[None]:
    """Start real services for one test, then stop them."""
    programs: list[subprocess.Popen] = []
    try:
        for file, port in services.items():
            # sys.executable is the Python that is running this test.
            program = subprocess.Popen(
                [sys.executable, file], cwd=BACKEND_DIR, env=TEST_SETTINGS
            )
            programs.append(program)
            wait_until_ready(port, program)
        yield
    finally:
        # "finally" runs even if the test fails, so nothing is left running.
        for program in programs:
            program.terminate()
            program.wait(timeout=10)


API = {"src/api/main.py": API_PORT}
BANK = {"src/bank_mcp/server.py": BANK_PORT}
POLICY = {"src/policy_mcp/server.py": POLICY_PORT}


def test_all_services_are_up() -> None:
    """Everything is running, so everything is reported as ok."""
    with running(BANK | POLICY | API):  # | joins the dictionaries.
        response = httpx.get(HEALTH_URL, timeout=10)

    assert response.status_code == 200
    assert response.json() == {"api": "ok", "bank": "ok", "policy": "ok"}


def test_policy_service_is_off() -> None:
    """One service is off, but the API still answers and says which one."""
    with running(BANK | API):
        response = httpx.get(HEALTH_URL, timeout=10)

    assert response.status_code == 200
    assert response.json() == {"api": "ok", "bank": "ok", "policy": "down"}


def test_silent_services_do_not_block_the_api() -> None:
    """Both services accept a connection but never reply."""
    # These sockets listen but never answer, like services that are stuck.
    with (
        socket.create_server(("127.0.0.1", BANK_PORT)),
        socket.create_server(("127.0.0.1", POLICY_PORT)),
        running(API),
    ):
        start = time.monotonic()
        response = httpx.get(HEALTH_URL, timeout=10)
        seconds = time.monotonic() - start

    assert response.json() == {"api": "ok", "bank": "down", "policy": "down"}
    # Each check may take 2 seconds. Together they take about 2 seconds only
    # if they run at the same time. One after the other takes about 4.
    assert seconds < 3