"""Practice: MCP completions (autocomplete for prompt arguments and resource template parameters).

Page: https://py.sdk.modelcontextprotocol.io/servers/completions/
Notes: COMPLETIONS_README.md
Tests: test_completions_server.py

Run it (Inspector):  uv run mcp dev src/mcp_practice/completions_server.py
"""

from mcp.server.mcpserver import MCPServer
from mcp.types import (
    Completion,
    CompletionArgument,
    CompletionContext,
    PromptReference,
    ResourceTemplateReference,
)

mcp = MCPServer("GitHub Explorer")

LANGUAGES = ["go", "javascript", "python", "rust", "typescript"]

REPOS_BY_OWNER = {
    "modelcontextprotocol": ["python-sdk", "typescript-sdk", "inspector"],
    "pydantic": ["pydantic", "pydantic-ai", "logfire"],
}


# 1. Something worth completing: a template parameter and a prompt argument.
@mcp.resource("github://repos/{owner}/{repo}")
def github_repo(owner: str, repo: str) -> str:
    """A GitHub repository."""
    return f"Repository: {owner}/{repo}"


@mcp.prompt()
def review_code(language: str, code: str) -> str:
    """Review a snippet of code."""
    return f"Review this {language} code:\n{code}"


# 2. ONE handler for the whole server. It must branch on what is being completed.
@mcp.completion()
async def handle_completion(
    ref: PromptReference | ResourceTemplateReference,
    argument: CompletionArgument,  # .name = which argument, .value = what the user typed so far
    context: CompletionContext | None,  # arguments already filled in
) -> Completion | None:
    # Prompt argument: language
    if isinstance(ref, PromptReference) and argument.name == "language":
        # The SDK does NOT filter by prefix. That is the handler's job.
        return Completion(values=[lang for lang in LANGUAGES if lang.startswith(argument.value)])

    # 3. Dependent argument: repo depends on owner (sent in context.arguments)
    if isinstance(ref, ResourceTemplateReference) and argument.name == "repo":
        if context is None or context.arguments is None:
            return None  # owner not known yet -> no suggestions
        repos = REPOS_BY_OWNER.get(context.arguments.get("owner", ""), [])
        return Completion(values=[r for r in repos if r.startswith(argument.value)])

    return None  # anything else (e.g. the `code` argument): no suggestions, not an error
