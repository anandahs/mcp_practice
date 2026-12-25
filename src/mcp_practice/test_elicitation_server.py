"""The test client plays the user: its elicitation_callback answers the server's question."""

import pytest
from mcp import Client
from mcp.client import ClientRequestContext
from mcp.types import ElicitRequestParams, ElicitResult

import elicitation_server as es
from elicitation_server import mcp


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_state():
    es.STOCK.clear()
    es.STOCK.update({"Dune": 0, "Emma": 3})
    es.ORDERED.clear()
    es._FOLDERS.clear()
    es._FOLDERS.update({"/tmp/empty": [], "/tmp/project": ["main.py", "README.md"]})


def user_says(action: str, content: dict | None = None):
    """Build a callback that always answers the same way and records what was asked."""
    asked: list[str] = []

    async def callback(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
        asked.append(params.message)
        return ElicitResult(action=action, content=content)

    callback.asked = asked  # type: ignore[attr-defined]
    return callback


def make_client(callback):
    # Direct ctx.elicit needs a legacy connection (see the README).
    return Client(mcp, mode="legacy", elicitation_callback=callback, raise_exceptions=True)


def text(result) -> str:
    return result.content[0].text


# ---------------------------------------------------------------- direct form
@pytest.mark.anyio
async def test_in_stock_never_asks():
    cb = user_says("accept", {"order_it": True, "copies": 1})
    async with make_client(cb) as client:
        result = await client.call_tool("reserve_book", {"title": "Emma"})
    assert text(result) == "Reserved Emma."
    assert cb.asked == []


@pytest.mark.anyio
async def test_out_of_stock_user_accepts_order():
    cb = user_says("accept", {"order_it": True, "copies": 2})
    async with make_client(cb) as client:
        result = await client.call_tool("reserve_book", {"title": "Dune"})
    assert text(result) == "Ordered 2 x Dune."
    assert es.ORDERED == ["Dune", "Dune"]
    assert "out of stock" in cb.asked[0]


@pytest.mark.anyio
async def test_accept_but_says_no():
    cb = user_says("accept", {"order_it": False})
    async with make_client(cb) as client:
        result = await client.call_tool("reserve_book", {"title": "Dune"})
    assert text(result) == "Nothing reserved or ordered."
    assert es.ORDERED == []


@pytest.mark.anyio
@pytest.mark.parametrize("action", ["decline", "cancel"])
async def test_decline_and_cancel_are_not_errors(action):
    cb = user_says(action)
    async with make_client(cb) as client:
        result = await client.call_tool("reserve_book", {"title": "Dune"})
    assert text(result) == "Nothing reserved or ordered."
    assert es.ORDERED == []


# ---------------------------------------------------------------- resolver
@pytest.mark.anyio
async def test_empty_folder_needs_no_question():
    cb = user_says("decline")
    async with make_client(cb) as client:
        result = await client.call_tool("delete_folder", {"path": "/tmp/empty"})
    assert text(result) == "deleted /tmp/empty"
    assert cb.asked == []  # the resolver skipped the round trip


@pytest.mark.anyio
async def test_non_empty_folder_confirmed():
    cb = user_says("accept", {"ok": True})
    async with make_client(cb) as client:
        result = await client.call_tool("delete_folder", {"path": "/tmp/project"})
    assert text(result) == "deleted /tmp/project"
    assert "2 file(s)" in cb.asked[0]
    assert "/tmp/project" not in es._FOLDERS


@pytest.mark.anyio
async def test_non_empty_folder_declined_keeps_it():
    cb = user_says("decline")
    async with make_client(cb) as client:
        result = await client.call_tool("delete_folder", {"path": "/tmp/project"})
    assert text(result) == "declined: folder not deleted"
    assert "/tmp/project" in es._FOLDERS


# ---------------------------------------------------------------- URL mode
@pytest.mark.anyio
async def test_url_mode_accept_means_agreed_to_open():
    cb = user_says("accept")
    async with make_client(cb) as client:
        result = await client.call_tool("pay_deposit", {"booking_id": "b1"})
    assert text(result) == "Complete the payment in your browser."
