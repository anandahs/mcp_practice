import pytest
from mcp import Client
from mcp.types import PromptReference, ResourceTemplateReference

from completions_server import mcp


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c


@pytest.mark.anyio
async def test_capability_is_declared(client: Client):
    assert client.server_capabilities.completions is not None


@pytest.mark.anyio
async def test_prefix_filters_languages(client: Client):
    result = await client.complete(
        ref=PromptReference(name="review_code"),
        argument={"name": "language", "value": "py"},
    )
    assert result.completion.values == ["python"]


@pytest.mark.anyio
async def test_empty_prefix_returns_all(client: Client):
    result = await client.complete(
        ref=PromptReference(name="review_code"),
        argument={"name": "language", "value": ""},
    )
    assert result.completion.values == ["go", "javascript", "python", "rust", "typescript"]


@pytest.mark.anyio
async def test_unknown_argument_returns_empty_list(client: Client):
    result = await client.complete(
        ref=PromptReference(name="review_code"),
        argument={"name": "code", "value": "x"},
    )
    assert result.completion.values == []


@pytest.mark.anyio
async def test_repo_depends_on_owner(client: Client):
    ref = ResourceTemplateReference(uri="github://repos/{owner}/{repo}")
    with_owner = await client.complete(
        ref=ref,
        argument={"name": "repo", "value": ""},
        context_arguments={"owner": "modelcontextprotocol"},
    )
    assert with_owner.completion.values == ["python-sdk", "typescript-sdk", "inspector"]

    without_owner = await client.complete(ref=ref, argument={"name": "repo", "value": ""})
    assert without_owner.completion.values == []


@pytest.mark.anyio
async def test_repo_prefix_filter_with_owner(client: Client):
    result = await client.complete(
        ref=ResourceTemplateReference(uri="github://repos/{owner}/{repo}"),
        argument={"name": "repo", "value": "pydantic-"},
        context_arguments={"owner": "pydantic"},
    )
    assert result.completion.values == ["pydantic-ai"]
