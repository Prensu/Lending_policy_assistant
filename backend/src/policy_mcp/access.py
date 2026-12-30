"""Decides who may use the policy tools."""

from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError


def require_employee(ctx: Context) -> None:
    """Stop the tool if the user is not a bank employee."""
    # Our own code sends the role in a request header. It is not a tool input,
    # so the AI model can never see it or change it.
    role = (ctx.headers or {}).get("x-user-role")

    # A missing role is refused too, so a mistake in our code stays safe.
    if role != "employee":
        # ToolError sends this message back to the caller without a crash.
        raise ToolError("Policy documents are for bank employees only.")