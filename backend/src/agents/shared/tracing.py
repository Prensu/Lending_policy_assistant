"""Tracing: sends each step's name, time, tokens and cost to Langfuse.

We never send questions, answers or policy text, because the papers are
confidential. Langfuse reads its keys from .env by itself.
"""

from typing import Any

from langfuse import get_client, observe
from litellm import completion_cost


def trace(name: str, kind: str):
    """Decorator: record one function as a step in the trace.

    A step that runs inside another step is placed under it, so one question
    becomes one tree in Langfuse.
    """
    # Without these two settings, Langfuse would also save the text.
    return observe(name=name, as_type=kind, capture_input=False, capture_output=False)


def start_step(name: str, kind: str, **details: Any):
    """Do the same for a block of code: with start_step(...) as step."""
    return get_client().start_as_current_observation(
        name=name, as_type=kind, **details
    )


def record_usage(step: Any, response: Any) -> None:
    """Add the tokens and the cost of one model call to its step."""
    step.update(
        usage_details={
            "input": response.usage.prompt_tokens,
            "output": response.usage.completion_tokens,
        }
    )
    try:
        cost = completion_cost(response)
    except Exception:
        return  # LiteLLM doesn't know this model's price, so we leave it out.
    step.update(cost_details={"total": cost})
