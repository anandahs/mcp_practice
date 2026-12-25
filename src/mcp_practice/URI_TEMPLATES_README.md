# URI templates and path safety

Code: [uri_templates_server.py](uri_templates_server.py)
Source page: <https://py.sdk.modelcontextprotocol.io/servers/uri-templates/>
Builds on: [RESOURCES_README.md](RESOURCES_README.md)

## The idea

A resource template is a resource URI with `{placeholders}` in it. The client fills the placeholders in and reads a real address, for example `books://978-0441172719`. The SDK follows the RFC 6570 URI template standard, but supports only a subset of it, used to match the addresses that clients read.

## The operators

| Template | Matches | Handler gets | In the code |
| --- | --- | --- | --- |
| `books://{isbn}` | `books://978-0441172719` | `"978-0441172719"` | `get_book` |
| `orders://{order_id}` | `orders://42` | `42` (an `int`, converted by the annotation) | `get_order` |
| `manuals://{+path}` | `manuals://printing/setup.md` | `"printing/setup.md"` (slashes kept) | `read_manual` |
| `reviews://{isbn}{?limit,sort}` | `reviews://978-0441172719?limit=3` | `limit=3`, `sort` uses its default | `list_reviews` |
| `shelves://browse{/path*}` | `shelves://browse/fiction/scifi` | `["fiction", "scifi"]` | `browse_shelf` |

- Plain `{name}` stops at the first `/`: `books://978/extra` does **not** match.
- `{+name}` is the one to use when the value is a path with slashes.
- Query parameters (`{?a,b}`) are matched loosely: order does not matter, extra parameters are ignored, and a missing one uses the function's default. So these parameters **must** have defaults, or decorating the function raises a `ValueError`.
- Percent-encoded and plain forms both match (accents, spaces).

## What the parser rejects

`UriTemplate.parse()` raises `InvalidUriTemplate` for:
- two variables next to each other with nothing between them (`manuals://{+path}{ext}`; `{+path}{.ext}` is fine, because the dot separates them)
- more than one multi-segment variable in one template
- unclosed braces and duplicate variable names
- features the SDK does not support, such as `{var:3}` or `{?vars*}`

## Path safety

If a template feeds a file path, a client can try `manuals://../../etc/passwd`. Before your function runs, the SDK checks the decoded value and rejects:
- `..` that escapes the starting directory (`v1.0..v2.0` is fine, since the check works on path pieces)
- absolute paths (`/etc/passwd`, `C:\Windows`) and drive-relative ones like `C:foo`
- null bytes
- the encoded forms of all of these (`..%2Fetc`, `%00`)

A rejected URI does **not** fall through to another template. The client gets the same `-32602 Unknown resource` error as for an address that matches nothing, and your function never runs.

These checks are a quick filter, not the real boundary. When you read files, use `safe_join(root, path)` from `mcp.shared.path_security`: it also catches symlinks that point outside the folder, and raises `PathEscapeError` if the path escapes.

| Setting | Default | Meaning |
| --- | --- | --- |
| `reject_path_traversal` | `True` | reject `..` that escapes |
| `reject_absolute_paths` | `True` | reject `/x` and `C:\x` |
| `reject_null_bytes` | `True` | reject null bytes |
| `exempt_params` | none | parameter names the checks skip |

Opt out for one parameter: `@mcp.resource(uri, security=ResourceSecurity(exempt_params={"source"}))` (see `preview_import`). Opt out for a whole server: `MCPServer("Bookshop", resource_security=ResourceSecurity(reject_path_traversal=False))`. Only do this when you really expect such values.

Errors the client sees: `ResourceNotFoundError("...")` gives `-32602` with your message; any unexpected exception becomes a generic `-32603`.

## What "low-level server" means

`MCPServer` is the easy layer you have been using. You write a function, add a decorator such as `@mcp.resource(...)` or `@mcp.tool()`, and the SDK does the protocol work: listing, matching URIs, building the result objects.

The **low-level `Server`** (`from mcp.server import Server`) is the layer underneath. There are no decorators. You write the handler for each protocol request yourself, for example `resources/list` and `resources/read`, and return the protocol result objects yourself (`ListResourcesResult`, `ReadResourceResult`, `TextResourceContents`).

```python
server = Server("Bookshop", on_list_resources=list_resources, on_read_resource=read_resource)
```

| | `MCPServer` | low-level `Server` |
| --- | --- | --- |
| You write | a function per tool or resource | a handler per protocol method |
| Listing and URI matching | done for you | done by you |
| Template matching | automatic, with the path-safety checks | `UriTemplate.parse()` and `.match()`, then call the `path_security` checks yourself |
| Result objects | built from your return value | built by you |
| Use it when | almost always | you need full control over routing or the exact responses |

On the low-level server the matched values are decoded but **not** safety-checked. You must call `contains_path_traversal` and `is_absolute_path` (or `safe_join`) yourself.

More: <https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/>. This practice folder does not use it.

## Try it

```bash
uv run mcp dev src/mcp_practice/uri_templates_server.py
```

In the Inspector, open the templates view of the Resources tab and read these:
1. `books://978-0441172719`
2. `orders://42`
3. `manuals://printing/setup.md`
4. `reviews://978-0441172719?limit=3`
5. `shelves://browse/fiction/scifi`

Then try an unsafe one, `manuals://../secret`, and look at the error. It is the same as for a missing resource.

## Recap

- `{name}` one segment, `{+name}` keeps slashes, `{?a,b}` optional query values (need defaults), `{/name*}` a list of segments.
- Annotations convert types (`int`).
- Unsafe values (`..`, absolute paths, null bytes) are rejected before your function runs, with the same error as an unknown resource.
- `safe_join` is the real protection for files.
- The low-level `Server` is the no-decorator layer under `MCPServer`: you handle routing, matching and safety checks yourself.
