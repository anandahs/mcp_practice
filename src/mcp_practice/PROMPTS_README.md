# Prompts

Code: [prompts_server.py](prompts_server.py)
Source page: <https://py.sdk.modelcontextprotocol.io/servers/prompts/>
Related: [RESOURCES_README.md](RESOURCES_README.md), [URI_TEMPLATES_README.md](URI_TEMPLATES_README.md)

## The idea

A **prompt** is a message template the **user** picks, usually from a menu or a slash command. The user fills in its arguments, and the rendered messages go into the conversation as if the user had typed them.

| | Who decides to use it | What it does |
| --- | --- | --- |
| Tool | the model | does something and returns a result |
| Resource | the application | supplies data |
| Prompt | the user | supplies ready-made messages |

You make one with `@mcp.prompt()` on a function that returns the text.

## Your first prompt

```python
@mcp.prompt()
def review_code(code: str) -> str:
    """Review a piece of code."""
    return f"Please review this code:\n\n{code}"
```

- The **name** is the function name, the **description** is the docstring, and each parameter is an **argument**.
- `code` has no default, so it is **required**.
- Prompt arguments are a flat list of named **strings**. There is no JSON Schema, unlike tool inputs.

`prompts/list` shows:

```json
{"name": "review_code", "description": "Review a piece of code.",
 "arguments": [{"name": "code", "required": true}]}
```

`prompts/get` with `code = "def add(a, b): return a + b"` renders the returned `str` as one user message:

```json
{"role": "user", "content": {"type": "text", "text": "Please review this code:\n\ndef add(a, b): return a + b"}}
```

If a required argument is missing, the request fails with a JSON-RPC error `-32602` (Invalid params): `Missing required arguments: {'code'}`. There is no tool-style error result, because no model is in the loop.

## More than one message

Return a list of `UserMessage` and `AssistantMessage` (from `mcp.server.mcpserver`) to seed a conversation:

```python
@mcp.prompt()
def debug_error(error: str) -> list[Message]:
    return [
        UserMessage("I'm seeing this error:"),
        UserMessage(error),
        AssistantMessage("I'll help debug that. What have you tried so far?"),
    ]
```

The role is the class name. A `str` inside them becomes text content. Pre-filling an assistant line steers the model's next reply without the user typing it.

## Titles, argument descriptions, optional arguments

```python
@mcp.prompt(title="Code review (detailed)", meta={"com.example/category": "review"})
def review_code_detailed(
    code: Annotated[str, Field(description="The code to review.")],
    language: Annotated[str, Field(description="The language the code is written in.")] = "python",
) -> str:
```

| Part | Effect |
| --- | --- |
| `title=` | the human-readable name shown in a menu |
| `Field(description=...)` | the description of that argument |
| a default value (`= "python"`) | the argument becomes optional (`required: false`) |
| `meta={...}` | sent to the client as `_meta`; a Python client reads it as `prompt.meta` |

## More than text

`UserMessage` and `AssistantMessage` accept a content block wherever they accept a `str`.

- **A document:** `UserMessage(EmbeddedResource(resource=TextResourceContents(uri=..., mime_type=..., text=...)))`. The client can show it as an attachment and reopen the URI later. For a binary file use `BlobResourceContents` with base64 `blob`. See `review_with_style_guide`.
- **An image:** `UserMessage(Image(path=...))` is converted to an image content block (base64, MIME type guessed from the file name). `Audio` works the same way. Because prompt arguments are strings, the image always comes from the server and the argument only supplies the text. The practice file does not include one, since it needs an image file.

## Changing the list at runtime

```python
mcp.remove_prompt(name)                                              # add_prompt keeps an existing name
mcp.add_prompt(Prompt.from_function(template, name=name, description=instruction))
await ctx.notify_prompts_changed()                                   # newer clients
await ctx.session.send_prompt_list_changed()                         # older clients
```

`prompts/list` shows the change at once. The notification tells connected clients to ask for the list again. The practice file has a `save_template` tool that does this: call it, then look at the Prompts tab.

## Prompt, resource or tool?

- The **user** chooses it and the result goes into the chat: a prompt.
- The **app** loads data to show the model: a resource.
- The **model** decides to act: a tool.

## Try it

```bash
uv run mcp dev src/mcp_practice/prompts_server.py
```

In the Inspector, open the **Prompts** tab:
1. List the prompts. Look at which arguments are required and which are not.
2. Render `review_code`, then try it with `code` empty to see the error.
3. Render `debug_error` and look at the three messages and their roles.
4. Render `review_with_style_guide` and look at the first message: a resource block, not plain text.
5. In the Tools tab, run `save_template`, then list the prompts again.

## Recap

- `@mcp.prompt()` makes a function a user-picked message template.
- A `str` is one user message. A list of `UserMessage` / `AssistantMessage` seeds a conversation.
- Arguments are flat strings. A default makes one optional.
- A missing required argument fails the whole request with `-32602`.
- `EmbeddedResource` and `Image` attach a document or a picture.
- `add_prompt` / `remove_prompt` plus the two notifications change the list while clients are connected.
