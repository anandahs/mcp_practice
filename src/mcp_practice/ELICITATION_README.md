# Elicitation: asking the user a question in the middle of a tool call

Source page: https://py.sdk.modelcontextprotocol.io/handlers/elicitation/
(it lives under "Inside your handler", not "Servers")
Code: [elicitation_server.py](elicitation_server.py) · Tests: [test_elicitation_server.py](test_elicitation_server.py)

## The idea

| Feature | When | Who answers |
|---|---|---|
| Prompt arguments and completions | before anything runs | the user, filling a form |
| **Elicitation** | **while a tool is running** | the user, asked by the server |

Example in the code: `reserve_book("Dune")` finds the book out of stock. It pauses and asks
"Order it from the publisher instead?". The user answers, and the tool carries on.

## Two modes

- **Form mode:** the server describes some fields, and the client draws a form and sends values back.
- **URL mode:** the server sends the user to a web page (payment, OAuth). Whatever they do there
  does **not** come back through MCP. `accept` only means "I'll open the link", not "I paid".
  Completion is signalled separately with `ctx.session.send_elicit_complete(elicitation_id)`.

## Three ways to ask (all in the code file)

1. **`await ctx.elicit(message=..., schema=Model)`** (`reserve_book`)
   Simple and direct. It is a server-to-client request, so it only works on a **legacy** connection
   (protocol 2025-11-25 or earlier). On a 2026-07-28 connection it fails, because that version has
   no server-initiated requests.
2. **A resolver** (`delete_folder`), the page's recommended way
   `confirm: Annotated[ElicitationResult[Confirm], Resolve(confirm_delete)]`. The framework runs
   `confirm_delete` *before* the tool body. The resolver returns either a ready value (no question
   asked, no round trip) or `Elicit(message, Model)` (ask). Works on every connection.
3. **`await ctx.elicit_url(...)`** (`pay_deposit`): URL mode.

## The answer

`result.action` is one of:

| action | meaning | `result.data` |
|---|---|---|
| `"accept"` | user filled the form and submitted | yes, already validated against your model |
| `"decline"` | user said no | none |
| `"cancel"` | user dismissed it | none |

**Decline is not an error.** Your tool decides what it means. In the code, both decline and cancel
give "Nothing reserved or ordered.". If the submitted values fail validation, `ctx.elicit` raises `ValueError`.

## The schema must be flat

Allowed fields: `str`, `int`, `float`, `bool`, or a `Literal`/`Enum` of strings (shown as a dropdown).
A list of those gives multi-select. A **nested model** fails before anything is sent, with
`TypeError: Elicitation schema field 'address' rendered as {'$ref': ...}`, and the tool call returns
"Error executing tool ...". Don't ask for secrets (passwords, API keys) this way.

## The client side

The client must opt in by passing an `elicitation_callback`. Passing it is what declares the
`elicitation` capability. With no callback, the tool call fails with "Elicitation not supported".
That's an error, not a decline.

```python
async def handle(context, params) -> ElicitResult:
    print(params.message)
    return ElicitResult(action="accept", content={"order_it": True, "copies": 1})

async with Client("http://127.0.0.1:8000/mcp", mode="legacy", elicitation_callback=handle) as client:
    ...
```

Note `mode="legacy"`, which is needed for `ctx.elicit`. A real app would draw a form from
`params.requested_schema`. The test callback just answers with canned data.

## How to test it

The test client plays the user, with a callback that answers for it. The tests check:
- in stock: the callback is **never** called
- out of stock + accept: the book is ordered (2 copies)
- accept with `order_it=False`, decline and cancel: nothing ordered, and no error
- resolver: an empty folder skips the question (callback not called); a non-empty folder asks;
  accepting deletes it, declining keeps it
- URL mode: accept gives the "complete the payment" message

```bash
PYTHONPATH=src/mcp_practice uv run pytest src/mcp_practice/test_elicitation_server.py
```

**The Inspector probably can't do this**, like completions: it needs a client that answers
elicitation requests. Use the tests.

Ideas to extend:
- Add a `Literal["paperback", "hardback"]` field to `OrderInstead` and test it.
- Add a nested model to the schema and watch the `TypeError`.
- Remove the callback in a test and see "Elicitation not supported".
- Try the same tools with the default (non-legacy) client mode and see which fail.

## Recap

- `ctx.elicit` (direct, legacy only), `Resolve`/`Elicit` (recommended, everywhere), `ctx.elicit_url` (send to a web page).
- Handle accept, decline and cancel. Flat schemas only.
- The client opts in with `elicitation_callback`.
