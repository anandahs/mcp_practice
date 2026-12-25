# Completions: autocomplete for arguments

Source page: https://py.sdk.modelcontextprotocol.io/servers/completions/
Code: [completions_server.py](completions_server.py) · Tests: [test_completions_server.py](test_completions_server.py)

## The idea

When a user fills in a prompt argument or a resource template parameter, the client can ask the
server "what could go here?". The server answers with suggestions, like autocomplete in a search box.

- Only **prompt arguments** and **resource template parameters** can be completed. Tools cannot.
- Suggestions are hints. The user can still type something else.

## One handler for everything

```python
@mcp.completion()
async def handle_completion(ref, argument, context) -> Completion | None:
    ...
```

There is **one** handler per server. Every completion request arrives there, so you branch on it.

| Parameter | What it holds |
|---|---|
| `ref` | What is being completed: `PromptReference(name=...)` or `ResourceTemplateReference(uri=...)` |
| `argument.name` | Which argument or parameter (`language`, `repo`, ...) |
| `argument.value` | What the user has typed so far (the prefix) |
| `context.arguments` | Arguments already filled in (or `None`) |

It returns `Completion(values=[...])` or `None`.

Rules worth remembering:
- **The SDK does not filter for you.** If the user typed `py`, your handler must return only values starting with `py`.
- **`None` means "no suggestions"**, not an error. The client sees an empty list.
- The handler is `async` because the SDK awaits it.

## Dependent arguments

`github://repos/{owner}/{repo}`: which repos make sense depends on the owner. The client sends the
owner it already has in `context.arguments`, and the handler uses it:

```python
repos = REPOS_BY_OWNER.get(context.arguments.get("owner", ""), [])
```

Until `owner` is known, the handler returns `None`.

## The capability is declared for you

You never write "I support completions". Registering `@mcp.completion()` adds the `completions`
capability to the `initialize` response. Without a handler, the capability is absent and a
`completion/complete` request fails with "Method not found". (Compare with the capabilities
practice in the main README.)

## Long lists

A response holds at most **100** values. If you return more, the SDK sends the first 100 with `total`
and `has_more=True`. If you cut the list yourself, set them on the `Completion`:

```python
Completion(values=first_100, total=len(all_matches), has_more=True)
```

## How to test it

The nice thing about completions is that they are a plain function of (ref, argument, context), so
they test well without a running server. Use the in-memory client, as in
`test_calculator_server.py`.

1. **Automated (recommended).** Needs pytest (see "Run the tests" in the main README):
   ```bash
   PYTHONPATH=src/mcp_practice uv run pytest src/mcp_practice/test_completions_server.py
   ```
   The tests cover: capability declared, prefix filtering (`py` gives `python`), empty prefix gives all,
   unknown argument gives `[]`, `repo` depends on `owner`, and no owner gives `[]`.

2. **Quick script**, with the server running over HTTP (like `client.py`):
   ```python
   from mcp import Client
   from mcp.types import PromptReference

   async with Client("http://localhost:8000/mcp") as client:
       result = await client.complete(
           ref=PromptReference(name="review_code"),
           argument={"name": "language", "value": "py"},
       )
       print(result.completion.values)   # ['python']
   ```

3. **Not the Inspector.** The Inspector (checked by hand) has no completions UI: typing in a prompt
   argument shows no suggestions. The server still declares the capability, so use the tests or a
   client script to see completions working.

Ideas to extend the tests:
- Return more than 100 values and assert `has_more` and `total`.
- Make matching case-insensitive (`"PY"` finds `python`) and add a test first.
- Complete the `code` argument with something and watch the "unknown argument" test fail.

## Recap

- One `@mcp.completion()` handler, branching on `ref` and `argument.name`.
- Filter by prefix yourself. Return `None` for "nothing to suggest".
- `context.arguments` makes one argument depend on another.
- The capability is declared automatically. Max 100 values per response.
