"""Api: the only part of the backend that the web page talks to."""

import asyncio
import httpx
import uvicorn 
from fastapi import FastAPI

from config import API_PORT,BANK_PORT,POLICY_PORT
#How long to wait for a service before we call it "down"

HEALTH_TIMEOUT_SECONDS=2

app=FastAPI(title="Lending policy assistant")

async def check_service(client: httpx.AsyncClient, port: int) -> str:
    """Return "ok" if the service on this port is healthy, or "down" if not."""
    try:
        response = await client.get(f"http://127.0.0.1:{port}/health")
    except httpx.HTTPError:
        # Covers both "nothing is running there" and "it took too long".
        return "down"

    # A service sends 503 when it is running but cannot read its data.
    return "ok" if response.status_code == 200 else "down"

#APP.GET() runs the function when someone opens /health

# @app.get() runs the function below when someone opens /health.
@app.get("/health")
async def health() -> dict[str, str]:
    """Report which parts of the backend are working."""
    async with httpx.AsyncClient(timeout=HEALTH_TIMEOUT_SECONDS) as client:
        # gather() runs both checks at the same time and waits for both,
        # so one slow service does not delay the other check.
        bank_status, policy_status = await asyncio.gather(
            check_service(client, BANK_PORT),
            check_service(client, POLICY_PORT),
        )

    return {"api": "ok", "bank": bank_status, "policy": policy_status}

if __name__ == "__main__":
    # uvicorn is the web server that runs our FastAPI app.
    uvicorn.run(app, host="127.0.0.1", port=API_PORT)