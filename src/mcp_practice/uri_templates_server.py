"""URI templates practice. Source: https://py.sdk.modelcontextprotocol.io/servers/uri-templates/

A template is a resource URI with {placeholders}. The client fills them in and reads a real address.
Run: uv run mcp dev src/mcp_practice/uri_templates_server.py   (Resources tab, then the templates view)
"""
from mcp.server import MCPServer
from mcp.server.mcpserver import ResourceSecurity

mcp = MCPServer("Bookshop")

BOOKS = {
    "978-0441172719": {"title": "Dune", "author": "Frank Herbert"},
    "978-0553293357": {"title": "Foundation", "author": "Isaac Asimov"},
}

MANUALS = {
    "printing/setup.md": "# Printer setup\n\nLoad paper, then power on.",
    "returns.md": "# Returns policy\n\nThirty days with a receipt.",
}


# 1. {name}: one value that stops at the first "/".  books://978-0441172719 matches, books://978/extra does not.
@mcp.resource("books://{isbn}")
def get_book(isbn: str) -> dict[str, str]:
    """A single book by ISBN."""
    return BOOKS[isbn]


# 2. Type conversion: the value arrives as text in the URI, but the annotation (int) converts it for you.
@mcp.resource("orders://{order_id}")
def get_order(order_id: int) -> dict[str, object]:
    """An order by its numeric id."""
    return {"order_id": order_id, "next_order": order_id + 1, "status": "shipped"}


# 3. {+name}: keeps slashes, so manuals://printing/setup.md gives path = "printing/setup.md".
@mcp.resource("manuals://{+path}")
def read_manual(path: str) -> str:
    """A staff manual page. The path keeps its slashes."""
    return MANUALS[path]


# 4. {?limit,sort}: optional query parameters. Order does not matter, extras are ignored,
#    and anything left out uses the function's default (so these parameters MUST have defaults).
@mcp.resource("reviews://{isbn}{?limit,sort}")
def list_reviews(isbn: str, limit: int = 10, sort: str = "newest") -> str:
    """Reviews of a book, optionally limited and sorted."""
    return f"{limit} {sort} reviews of {BOOKS[isbn]['title']}"


# 5. {/path*}: path segments as a list. shelves://browse/fiction/scifi gives path = ["fiction", "scifi"].
@mcp.resource("shelves://browse{/path*}")
def browse_shelf(path: list[str]) -> str:
    """A shelf in the category tree, addressed by segments."""
    return " > ".join(["catalog", *path])


# 6. Path safety. By default the SDK rejects a value that contains ".." (escaping the start directory),
#    an absolute path such as /etc/passwd, or a null byte, BEFORE your function runs. The client sees the
#    same "Unknown resource" error as for a URI that matches nothing.
#    This resource opts one parameter out, because here an absolute path is expected.
@mcp.resource(
    "imports://preview/{+source}",
    security=ResourceSecurity(exempt_params={"source"}),
)
def preview_import(source: str) -> str:
    """Preview a catalog import. `source` may be an absolute path."""
    return f"Would import from {source}"
