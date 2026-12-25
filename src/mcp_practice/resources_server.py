"""Resources practice. Source: https://py.sdk.modelcontextprotocol.io/servers/resources/

A resource is data the APPLICATION decides to load and show the model. A tool is something the MODEL decides to call.
Run: uv run mcp dev src/mcp_practice/resources_server.py   (then open the Resources tab in the Inspector)
"""
import base64

from mcp.server import MCPServer

mcp = MCPServer("Bookshop")


# 1. A plain resource. It is addressed by its URI. The name comes from the function name,
#    the description from the docstring, and the content from the return value.
#    The function runs only when a client READS it, not when the list is requested.
@mcp.resource("config://app")
def get_config() -> str:
    """The active shop configuration."""
    return "theme=dark\nlanguage=en"


# 2. A resource template. {user_id} in the URI plus a parameter with the same name.
#    It shows up under resources/templates/list (as a pattern), not resources/list.
#    The client fills in the placeholder, for example users://42/profile, and one function serves them all.
#    If the placeholder and the parameter names differ, you get a ValueError when the server is imported.
@mcp.resource("users://{user_id}/profile")
def get_user_profile(user_id: str) -> str:
    """A customer's profile."""
    return f"User {user_id}: 12 orders since 2021."


# 3. What you return decides how it is sent. Set mime_type yourself: the SDK does not guess it.
#    str is sent as it is.
@mcp.resource("docs://readme", mime_type="text/markdown")
def readme() -> str:
    """How to use this server."""
    return "# Bookshop\n\nSearch the catalog with the `search_books` tool."


#    dict (or a list, a Pydantic model, a dataclass) is turned into JSON text.
@mcp.resource("stats://catalog", mime_type="application/json")
def catalog_stats() -> dict[str, int]:
    """Live counts for the catalog."""
    return {"books": 1204, "authors": 391}


#    bytes is sent as a base64 blob.
@mcp.resource("covers://placeholder", mime_type="image/gif")
def placeholder_cover() -> bytes:
    """A 1x1 transparent GIF, shown when a book has no cover."""
    return base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")
