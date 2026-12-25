# mcp_practice

Hands-on notes and runnable code for learning the [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/) (2.x).
Each topic follows one page of the official docs and has a small server, a plain-language README, and tests where they help.

## Quick start

You need [uv](https://docs.astral.sh/uv/) (it installs the right Python and packages for you).

```bash
git clone https://github.com/anandahs/mcp_practice.git
cd mcp_practice
uv sync                                       # creates .venv with everything from uv.lock
uv run pytest                                 # runs all the tests (16 should pass)
uv run mcp dev src/mcp_practice/server.py     # starts a server and opens the MCP Inspector
```

You never activate the `.venv`. Put `uv run` in front of commands instead.

## Learning path

Go in this order. Each row has the notes first, then the code to read.

| # | Topic | Notes | Code | Try it |
| --- | --- | --- | --- | --- |
| 1 | The basics: tool, resource, prompt | [What the server has](#what-the-server-has) | [server.py](src/mcp_practice/server.py) | Inspector |
| 2 | Capabilities and server instructions | [Practice: Capabilities](#practice-capabilities) | [client.py](src/mcp_practice/client.py) | Run `client.py` |
| 3 | Structured output | [STRUCTURED_OUTPUT_README.md](src/mcp_practice/STRUCTURED_OUTPUT_README.md) | [structured_output_server.py](src/mcp_practice/structured_output_server.py) | Inspector |
| 4 | Resources | [RESOURCES_README.md](src/mcp_practice/RESOURCES_README.md) | [resources_server.py](src/mcp_practice/resources_server.py) | Inspector |
| 5 | URI templates | [URI_TEMPLATES_README.md](src/mcp_practice/URI_TEMPLATES_README.md) | [uri_templates_server.py](src/mcp_practice/uri_templates_server.py) | Inspector |
| 6 | Prompts | [PROMPTS_README.md](src/mcp_practice/PROMPTS_README.md) | [prompts_server.py](src/mcp_practice/prompts_server.py) | Inspector |
| 7 | Completions | [COMPLETIONS_README.md](src/mcp_practice/COMPLETIONS_README.md) | [completions_server.py](src/mcp_practice/completions_server.py) | Tests only (the Inspector has no completions UI) |
| 8 | Elicitation | [ELICITATION_README.md](src/mcp_practice/ELICITATION_README.md) | [elicitation_server.py](src/mcp_practice/elicitation_server.py) | Tests only |

To open any server in the Inspector: `uv run mcp dev src/mcp_practice/<file>.py`.
To run one test file: `uv run pytest src/mcp_practice/test_completions_server.py -v`.

## Extra examples

Small servers from the tools and server-instructions pages, kept in [examples/](examples/):

| File | What it shows |
| --- | --- |
| [calculator_server.py](examples/calculator_server.py) | The smallest possible server: one `add` tool |
| [book_server.py](examples/book_server.py) | Tools, a resource, and `ToolError` for a clean failure message |
| [book_shop_mcp.py](examples/book_shop_mcp.py) | Tool arguments (`Field`, `Literal`, a Pydantic model), annotations, and server `instructions` |

Run one with `uv run mcp dev examples/book_server.py`.

## Setup

Requires [uv](https://docs.astral.sh/uv/). The project has its own `.venv`; you never activate it, just put `uv run` in front of commands.

```bash
cd mcp_practice
uv sync          # creates .venv and installs the versions in uv.lock
```

How this project was created (for a new practice project): `uv init --no-workspace`, then `uv add "mcp[cli]>=2.3"`.
`--no-workspace` keeps the project isolated if a parent folder is also a uv project.

## Run it

```bash
uv run mcp dev src/mcp_practice/server.py
```

| Part | Meaning |
| --- | --- |
| `uv run` | Runs the command inside this project's `.venv` |
| `mcp` | The command-line tool installed by `mcp[cli]` |
| `dev` | Development mode: starts the server and opens the MCP Inspector |

Other modes: `mcp run <file>` starts only the server (no Inspector); `mcp install <file>` registers it with Claude Desktop.

## Run the tests

```bash
uv run pytest                                    # everything
uv run pytest src/mcp_practice/test_elicitation_server.py -v   # one file
```

`pytest` and `inline-snapshot` are in the `dev` group of `pyproject.toml`, so `uv sync` already installs them.
The `pythonpath` setting in `pyproject.toml` lets the tests do `from server import mcp` without any extra flags.
The tests use the in-memory `Client(mcp)`, so no server needs to be running.

## The MCP Inspector

`mcp dev` prints a local address (`http://127.0.0.1:6274?MCP_INSPECTOR_API_TOKEN=...`). Open it in your browser.
The Inspector is a web page for testing an MCP server by hand, without an AI client.
The token in the address is a temporary local password for that session: do not share it or commit it.

- **Tools** tab: lists tools and their input schemas. Fill in the arguments and press Run.
- **Resources** tab: read a resource by its address.
- **Prompts** tab: fill in a prompt's arguments and see the text it produces.

Stop it with Ctrl+C in the terminal.

## What the server has

The code is in `src/mcp_practice/server.py`. The server object must be a global named `mcp`, `server` or `app`, or `mcp dev` cannot find it.

| Kind | Name | What it does |
| --- | --- | --- |
| Tool | `add(a, b)` | Adds two numbers |
| Resource | `greeting://{name}` | Returns "Hello, {name}!" |
| Prompt | `summarize(text)` | Builds a one-sentence summary request |

Try in the Inspector: run `add` with `a = 2`, `b = 3` (result 5); read `greeting://Ana`.

## Common problems

- **"No server object found"**: `server.py` is empty or unsaved, or the `MCPServer(...)` is created inside a function. Keep it at the top level and name it `mcp`.
- **Import error on `from mcp.server import MCPServer`**: the installed `mcp` is older than 2.x. Run `uv run python -c "import sys; print(sys.prefix)"`; the path should end in this project's `.venv`. If it points to a parent folder, the project is part of that folder's workspace.
- **Warning about `VIRTUAL_ENV`**: your terminal has another environment active. It is ignored; run `unset VIRTUAL_ENV` to silence it.
- **Editor shows the import as an error**: select `.venv/bin/python` as the interpreter (VS Code: "Python: Select Interpreter").

## MCP cheat sheet

One line per feature. "Done" means there is a practice file and notes in this folder. Docs: https://py.sdk.modelcontextprotocol.io/

**What a server offers**

| Feature | One line | Who uses it | Status |
|---|---|---|---|
| Tools | Functions the model calls to do things (`@mcp.tool()`) | model | basics in `server.py` |
| Structured output | The return type is the output schema; use `float \| None` if a number may be undefined | model | [done](src/mcp_practice/STRUCTURED_OUTPUT_README.md) |
| Resources | Data loaded by URI, run on read not on list (`@mcp.resource(uri)`) | app | [done](src/mcp_practice/RESOURCES_README.md) |
| URI templates | `{placeholders}` in a resource URI, plus path-safety checks | app | [done](src/mcp_practice/URI_TEMPLATES_README.md) |
| Prompts | Message templates the user picks and fills in (`@mcp.prompt()`) | user | [done](src/mcp_practice/PROMPTS_README.md) |
| Completions | Autocomplete for prompt arguments and template parameters (`@mcp.completion()`) | user | [done](src/mcp_practice/COMPLETIONS_README.md) |

**Talking back during a call**

| Feature | One line | Status |
|---|---|---|
| Elicitation | The server asks the user a question mid-tool-call (`ctx.elicit`, or a `Resolve` resolver) | [done](src/mcp_practice/ELICITATION_README.md) |
| Sampling | The server asks the *model* to generate something | to do |
| Progress | Report how far a long tool call has got | to do |
| Logging | Send log messages to the client | to do |
| Cancellation | Stop a running call | to do |
| Subscriptions | Tell the client a resource changed | to do |

**Plumbing**

| Feature | One line | Status |
|---|---|---|
| Context (`ctx`) | The object a handler gets to talk to the client | used in prompts and elicitation, own page to do |
| Handling errors | What the client sees when a handler fails | to do |
| Images, audio, icons | Return non-text content | to do |
| Lifespan, Dependencies | Start-up and shut-down work; shared things injected into handlers | to do |
| Authorization, Deployment | Securing and hosting a server | later |

**Commands**

| Command | What it does |
|---|---|
| `uv run mcp dev <file>` | Server plus Inspector (needs a global named `mcp`, `server` or `app`) |
| `uv run mcp run <file>` | Server only (stdio; add `--transport streamable-http` for http://localhost:8000/mcp) |
| `uv run pytest src/mcp_practice/test_<name>.py -v` | Run one test file |

**Rules I keep forgetting**
- A prompt or resource is a *request from the app or user*. A tool is a *decision by the model*.
- Completions and elicitation are not shown by the Inspector; test them with the in-memory `Client`.
- The SDK does not filter completions by prefix. The handler does.
- Declining an elicitation is not an error. Elicitation schemas must be flat.
- Registering a handler declares its capability. You never declare it yourself.

## Practice: Capabilities

You saw three tabs in the Inspector (Tools, Resources, Prompts). How did it know there were three?

When a client connects, the server declares its capabilities: which families of requests it will answer. The client uses that declaration to decide what to even ask for. You never wrote it; `MCPServer` declares it for you.

Look at it yourself. Leave `server.py` running over HTTP in one terminal:

```bash
uv run mcp run src/mcp_practice/server.py --transport streamable-http
```

(The lesson text says `mcp run server.py`; from the project root the file is at `src/mcp_practice/server.py`.)

Then point a client at it from another terminal:

`src/mcp_practice/client.py`:

```python
import anyio

from mcp import Client


async def main() -> None:
    async with Client("http://localhost:8000/mcp") as client:
        print(client.server_capabilities.model_dump(exclude_none=True))


if __name__ == "__main__":
    anyio.run(main)
```

```bash
uv run src/mcp_practice/client.py
```

Output (reformatted onto several lines):

```python
{
    'prompts': {'list_changed': True},
    'resources': {'subscribe': True, 'list_changed': True},
    'tools': {'list_changed': True},
}
```

Reading it: the server declared three families, `prompts`, `resources` and `tools`. That is why the Inspector showed three tabs. `list_changed` means the server can tell a client when its list changes, and `subscribe` means a client can ask to be told when a resource changes. There is no `logging` or `completions` entry because this server does not offer them, so a client would not ask for them.

The client only works while the server from the first command is running. If it is not, you get a connection error.

## Practice: Server instructions

Server instructions are a short text the server sends to the client once, when the connection starts. It is part of the handshake reply (`initialize`), together with the server's name, version and capabilities. An AI client usually adds it to the model's context, so it tells the model how to use the tools together.

Set it when you create the server (`examples/book_shop_mcp.py`):

```python
mcp = MCPServer(
    "Bookshop",
    instructions="Call check_stock before reserve_book. If a book is out of stock, offer order_book instead.",
)
```

Where to see it in the Inspector: it is not one of the Tools, Resources or Prompts tabs, because it is not a tool, resource or prompt. Look in the server info area for the connected server, or open the history panel and click the `initialize` message: its response has the `instructions` field.

## Practice: Structured output

A tool's return type is its output schema. Notes and code: [STRUCTURED_OUTPUT_README.md](src/mcp_practice/STRUCTURED_OUTPUT_README.md) (code in [structured_output_server.py](src/mcp_practice/structured_output_server.py)).

## Practice: Resources

A resource is data the application loads for the model, addressed by URI. Notes and code: [RESOURCES_README.md](src/mcp_practice/RESOURCES_README.md) (code in [resources_server.py](src/mcp_practice/resources_server.py)).

## Practice: URI templates

Resource templates and path safety, plus what the low-level server is. Notes and code: [URI_TEMPLATES_README.md](src/mcp_practice/URI_TEMPLATES_README.md) (code in [uri_templates_server.py](src/mcp_practice/uri_templates_server.py)).

## Practice: Prompts

A prompt is a message template the user picks and fills in. Notes and code: [PROMPTS_README.md](src/mcp_practice/PROMPTS_README.md) (code in [prompts_server.py](src/mcp_practice/prompts_server.py)).

## Practice: Completions

Autocomplete for prompt arguments and resource template parameters, with tests. Notes and code: [COMPLETIONS_README.md](src/mcp_practice/COMPLETIONS_README.md) (code in [completions_server.py](src/mcp_practice/completions_server.py), tests in [test_completions_server.py](src/mcp_practice/test_completions_server.py)).

## Practice: Elicitation

The server asks the user a question in the middle of a tool call, with tests where the test client answers. Notes and code: [ELICITATION_README.md](src/mcp_practice/ELICITATION_README.md) (code in [elicitation_server.py](src/mcp_practice/elicitation_server.py), tests in [test_elicitation_server.py](src/mcp_practice/test_elicitation_server.py)).

## License

[MIT](LICENSE). The examples follow the official [MCP Python SDK docs](https://py.sdk.modelcontextprotocol.io/) (the SDK is MIT-licensed, copyright Anthropic, PBC); the notes and tests are my own.
