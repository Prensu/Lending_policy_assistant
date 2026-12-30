"""Api: the only part of the backend that the web page talks to."""

import asyncio
import logging

import httpx
import uvicorn 
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from api.chat import Role, answer_message
from config import API_PORT, BANK_PORT, POLICY_PORT, SERVICE_HOST, WEB_URL

#How long to wait for a service before we call it "down"

HEALTH_TIMEOUT_SECONDS=2
# How long the agent may work on one answer.
CHAT_TIMEOUT_SECONDS = 60

app=FastAPI(title="Lending policy assistant")

# A browser blocks a page from calling another address unless that address
# allows it. This is called CORS. We allow only our own web page.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[WEB_URL],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatIn(BaseModel):
    """What the web page sends."""

    session_id: str = Field(min_length=1, max_length=100)
    # The user picks the role on the page. The model never sets it.
    role: Role
    message: str = Field(min_length=1, max_length=2000)


class ChatOut(BaseModel):
    """What the web page gets back."""

    reply: str


async def check_service(client: httpx.AsyncClient, port: int) -> str:
    """Return "ok" if the service on this port is healthy, or "down" if not."""
    try:
        response = await client.get(f"http://{SERVICE_HOST}:{port}/health")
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


@app.post("/chat")
async def chat(body: ChatIn) -> ChatOut:
    """Answer one chat message, or explain honestly why we can't."""
    async with httpx.AsyncClient(timeout=HEALTH_TIMEOUT_SECONDS) as client:
        if await check_service(client, BANK_PORT) == "down":
            raise HTTPException(503, "The bank service is not available right now.")

    try:
        # timeout() stops the work, so the user never waits forever.
        async with asyncio.timeout(CHAT_TIMEOUT_SECONDS):
            reply = await answer_message(body.session_id, body.role, body.message)
    except TimeoutError:
        raise HTTPException(504, "The answer took too long. Please try again.")
    except Exception:
        # The full error goes to the terminal. The user gets plain words.
        logging.exception("The agent could not answer")
        raise HTTPException(502, "The assistant could not answer. Please try again.")

    return ChatOut(reply=reply)


if __name__ == "__main__":
    # uvicorn is the web server that runs our FastAPI app.
    uvicorn.run(app, host=SERVICE_HOST, port=API_PORT)