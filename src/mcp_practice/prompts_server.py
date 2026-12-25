"""Prompts practice. Source: https://py.sdk.modelcontextprotocol.io/servers/prompts/

A prompt is a message template the USER picks (a menu item or slash command), fills in, and sends.
A tool is something the MODEL calls. Run: uv run mcp dev src/mcp_practice/prompts_server.py  (Prompts tab)
"""
from contextlib import suppress
from typing import Annotated

from pydantic import Field

from mcp.server import MCPServer
from mcp.server.mcpserver import Context, Message, UserMessage
from mcp.server.mcpserver.prompts import Prompt
from mcp.server.mcpserver.prompts.base import AssistantMessage
from mcp.types import EmbeddedResource, TextResourceContents

mcp = MCPServer("Code Helper")

STYLE_GUIDE = "* Prefer early returns.\n* Name things for what they hold."


# 1. The simplest prompt. The name is the function name, the description is the docstring, and each
#    parameter is an argument. `code` has no default, so it is required. A returned str is ONE user message.
@mcp.prompt()
def review_code(code: str) -> str:
    """Review a piece of code."""
    return f"Please review this code:\n\n{code}"


# 2. More than one message. A list of UserMessage / AssistantMessage seeds a conversation.
#    The assistant line is pre-filled, so it steers the model's next reply without the user typing it.
@mcp.prompt()
def debug_error(error: str) -> list[Message]:
    """Start a debugging conversation."""
    return [
        UserMessage("I'm seeing this error:"),
        UserMessage(error),
        AssistantMessage("I'll help debug that. What have you tried so far?"),
    ]


# 3. Title, argument descriptions and an optional argument. title= is the name shown to people.
#    Annotated[..., Field(description=...)] puts a description on the argument.
#    A parameter with a default (language) becomes optional (required: false).
#    meta= is sent to the client as _meta, for example to group prompts in a menu.
@mcp.prompt(title="Code review (detailed)", meta={"com.example/category": "review"})
def review_code_detailed(
    code: Annotated[str, Field(description="The code to review.")],
    language: Annotated[str, Field(description="The language the code is written in.")] = "python",
) -> str:
    """Review a piece of code, naming the language."""
    return f"Please review this {language} code:\n\n{code}"


# 4. More than text. Wrap an EmbeddedResource in a UserMessage to attach a document.
#    (The page's version reads the guide from a file; here it is a string, so nothing else is needed.)
@mcp.prompt()
def review_with_style_guide(code: str) -> list[Message]:
    """Review a piece of code against the team style guide."""
    guide = TextResourceContents(uri="style://python", mime_type="text/markdown", text=STYLE_GUIDE)
    return [
        UserMessage(EmbeddedResource(resource=guide)),
        UserMessage(f"Review this code against the style guide above:\n\n{code}"),
    ]


# 5. Changing the list while clients are connected. A tool adds a prompt, then tells clients the list changed.
#    add_prompt keeps an existing prompt with the same name, so the old one is removed first.
@mcp.tool()
async def save_template(name: str, instruction: str, ctx: Context) -> str:
    """Save an instruction as a prompt the user can pick from the menu."""

    def template(code: str) -> str:
        return f"{instruction}\n\n{code}"

    with suppress(ValueError):  # nothing to remove the first time
        mcp.remove_prompt(name)
    mcp.add_prompt(Prompt.from_function(template, name=name, description=instruction))
    await ctx.notify_prompts_changed()                 # for newer clients
    await ctx.session.send_prompt_list_changed()       # for older clients
    return f"Saved '{name}' to the prompt menu."
