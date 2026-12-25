"""Practice: elicitation (the server asks the user a question in the middle of a tool call).

Page: https://py.sdk.modelcontextprotocol.io/handlers/elicitation/
Notes: ELICITATION_README.md
Tests: test_elicitation_server.py

Three ways to ask:
  1. ctx.elicit(...)        direct form question          (legacy connections only)
  2. Resolve(...) resolver  the recommended way           (every connection)
  3. ctx.elicit_url(...)    send the user to a web page   (legacy connections only)
"""

from typing import Annotated

from pydantic import BaseModel, Field

from mcp.server.mcpserver import (
    AcceptedElicitation,
    CancelledElicitation,
    Context,
    DeclinedElicitation,
    Elicit,
    ElicitationResult,
    MCPServer,
    Resolve,
)

mcp = MCPServer("Book Shop")

STOCK = {"Dune": 0, "Emma": 3}
ORDERED: list[str] = []


# ---------------------------------------------------------------- 1. direct form
class OrderInstead(BaseModel):
    """The form the client shows. It must be FLAT: str, int, float, bool, Literal/Enum."""

    order_it: bool = Field(description="Order it from the publisher instead?")
    copies: int = Field(default=1, description="How many copies?")


@mcp.tool()
async def reserve_book(title: str, ctx: Context) -> str:
    """Reserve a book. If it is out of stock, ask whether to order it instead."""
    if STOCK.get(title, 0) > 0:
        STOCK[title] -= 1
        return f"Reserved {title}."

    result = await ctx.elicit(
        message=f"{title} is out of stock. Order it from the publisher instead?",
        schema=OrderInstead,
    )
    # result.action is "accept", "decline" or "cancel". result.data exists only on accept.
    if result.action == "accept" and result.data.order_it:
        ORDERED.extend([title] * result.data.copies)
        return f"Ordered {result.data.copies} x {title}."
    return "Nothing reserved or ordered."


# ---------------------------------------------------------------- 2. resolver
_FOLDERS: dict[str, list[str]] = {"/tmp/empty": [], "/tmp/project": ["main.py", "README.md"]}


class Confirm(BaseModel):
    ok: bool


async def confirm_delete(path: str) -> Confirm | Elicit[Confirm]:
    """Runs BEFORE the tool body. Return a value to skip the question, or Elicit(...) to ask."""
    file_count = len(_FOLDERS.get(path, []))
    if file_count == 0:
        return Confirm(ok=True)  # nothing to confirm, so no round trip to the client
    return Elicit(f"{path} has {file_count} file(s). Delete anyway?", Confirm)


@mcp.tool()
async def delete_folder(
    path: str,
    confirm: Annotated[ElicitationResult[Confirm], Resolve(confirm_delete)],
) -> str:
    """Delete a folder, asking for confirmation when it is not empty."""
    match confirm:
        case AcceptedElicitation(data=Confirm(ok=True)):
            _FOLDERS.pop(path, None)
            return f"deleted {path}"
        case AcceptedElicitation():
            return "kept the folder"
        case DeclinedElicitation():
            return "declined: folder not deleted"
        case CancelledElicitation():
            return "cancelled: folder not deleted"


# ---------------------------------------------------------------- 3. URL mode
@mcp.tool()
async def pay_deposit(booking_id: str, ctx: Context) -> str:
    """Send the user to a payment page. Nothing they type there comes back through MCP."""
    result = await ctx.elicit_url(
        message="A 5 EUR deposit confirms your order.",
        url=f"https://pay.example.com/deposit/{booking_id}",
        elicitation_id=f"deposit-{booking_id}",
    )
    # "accept" only means "the user agreed to open the link", not "they paid".
    if result.action == "accept":
        return "Complete the payment in your browser."
    return "No deposit taken."
