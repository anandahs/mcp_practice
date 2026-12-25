# Resources

Code: [resources_server.py](resources_server.py)
Source page: <https://py.sdk.modelcontextprotocol.io/servers/resources/>

## The idea

A **resource** is data the *application* decides to load and put in front of the model. A **tool** is something the *model* decides to call.

| | Who decides to use it | Example |
| --- | --- | --- |
| Tool | the model | `add(1, 2)` |
| Resource | the application | the shop's config file, a user's profile |

You make one by putting `@mcp.resource(uri)` on a plain Python function.

## Your first resource

```python
@mcp.resource("config://app")
def get_config() -> str:
    """The active shop configuration."""
    return "theme=dark\nlanguage=en"
```

- It is addressed by its **URI** (`config://app`), not by name.
- The **name** comes from the function name, the **description** from the docstring, and the **content** from the return value.
- The function runs only when a client **reads** it. Listing resources does not call it, so listing is cheap.

What a client sees in `resources/list`:

```json
{"name": "get_config", "uri": "config://app",
 "description": "The active shop configuration.", "mimeType": "text/plain"}
```

## Resource templates

Put a placeholder in the URI and a parameter with the **same name** in the function:

```python
@mcp.resource("users://{user_id}/profile")
def get_user_profile(user_id: str) -> str:
    """A customer's profile."""
    return f"User {user_id}: 12 orders since 2021."
```

- A template is listed under `resources/templates/list` as a pattern, not under `resources/list`.
- The client fills in the placeholder and reads a real address, for example `users://42/profile`. One function serves every matching address.
- The `uri` in the result is the real address that was read, not the template.
- If the names differ (`{user_id}` in the URI but `user` in the function), importing the server fails with a `ValueError` that names both sets.

## What you return

Set `mime_type` yourself: the default is `text/plain`, and the SDK does not guess from the value.

| You return | Sent as | In `resources_server.py` |
| --- | --- | --- |
| `str` | text, as it is | `docs://readme` (`text/markdown`) |
| `dict`, list, Pydantic model, dataclass | JSON text | `stats://catalog` (`application/json`) |
| `bytes` | base64 blob (`BlobResourceContents`) | `covers://placeholder` (`image/gif`) |

`@mcp.resource()` also accepts `name=`, `title=` and `description=` if you do not want the function name and docstring.

There are also ready-made resource classes (`TextResource`, `BinaryResource`, `FileResource`, `HttpResource`, `DirectoryResource`) in `mcp.server.mcpserver.resources`, added with `mcp.add_resource(...)`. They are not used in the practice file.

## Try it

```bash
uv run mcp dev src/mcp_practice/resources_server.py
```

In the Inspector, open the **Resources** tab:
1. The list shows four resources: `config://app`, `docs://readme`, `stats://catalog` and `covers://placeholder`. The template is **not** there.
2. Open the templates view, fill in `user_id`, and read `users://42/profile`.
3. Read `stats://catalog` and compare it with `covers://placeholder`: JSON text versus a base64 blob.

## Recap

- `@mcp.resource(uri)`: URI is the address, return value is the content, docstring is the description.
- `{placeholder}` makes a template. Placeholder names must match parameter names.
- The function runs on read, not on list.
- `str` is text, `bytes` is a base64 blob, anything else is JSON text. `mime_type=` labels it.
- Tools are for the model to act. Resources are for the application to read. Prompts are the third kind.
