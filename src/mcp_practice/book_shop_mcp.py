from typing import Annotated, Literal

from pydantic import Field, BaseModel

from mcp.server import MCPServer
from mcp.types import ToolAnnotations

mcp = MCPServer(
    "Bookshop",
    instructions="Call check_stock before reserve_book. If a book is out of stock,If a book is out of stock, offer order_book instead.",
)


@mcp.tool()
def search_books(
    query: Annotated[str, Field(description="Title or author to search for.")],
    limit: Annotated[int, Field(ge=1, le=50, description="Maximum number of results.")] = 10,
    genre: Literal["fiction", "non-fiction", "poetry"] | None = None,
) -> str:
    """Search the catalog by title or author."""
    where = f" in {genre}" if genre else ""
    return f"Found 3 books matching {query!r}{where} (showing up to {limit})."

@mcp.tool()
def books_published(from_: Annotated[int, Field(alias="from")], to: int) -> str:
    """List the books published between two years."""
    return f"Found 3 books published from {from_} to {to}."

class Book(BaseModel):
    title: str
    author: str
    year: int = Field(ge=1450, description="Year of first publication.")


@mcp.tool()
def add_book(book: Book) -> str:
    """Add a book to the catalog."""
    return f"Added {book.title!r} by {book.author} ({book.year})."


@mcp.tool(
    title="Search the catalog",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def search_books_override(query: str) -> str:
    """Search the catalog by title or author."""
    return f"Found 3 books matching {query!r}."


