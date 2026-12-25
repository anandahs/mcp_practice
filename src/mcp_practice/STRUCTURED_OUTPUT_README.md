# Structured output

Code: [structured_output_server.py](structured_output_server.py)
Source page: <https://py.sdk.modelcontextprotocol.io/servers/structured-output/>

## The idea

A tool's **return type annotation is its output schema**. You return one Python value and the SDK fills three things:

| Part | For whom | What it holds |
| --- | --- | --- |
| `content` | the model | the result as text |
| `structured_content` | the application | the result as data (a JSON object) |
| `output_schema` | both | the contract, published in `tools/list` before the tool is called |

## The one class

```python
class WeatherData(BaseModel):
    temperature: float = Field(description="Degrees Celsius.")
    humidity: float = Field(description="Relative humidity, 0 to 1.")
    conditions: str


@mcp.tool()
def get_weather(city: str) -> WeatherData:
    ...
```

The fields of `WeatherData` are the schema, and `Field(description=...)` becomes the field's description in it. The result in `structured_content` is the object itself:

```python
{"temperature": 17.0, "humidity": 0.83, "conditions": "Overcast"}
```

## Wrapped or not

| Return type | Schema | `structured_content` |
| --- | --- | --- |
| `int`, `str`, `float`, `bool` | wrapped in `{"result": ...}` | `{"result": 17}` |
| `list[WeatherData]`, `tuple[...]`, `set[...]`, unions | wrapped in `{"result": ...}` | `{"result": [...]}` |
| a Pydantic model, `TypedDict`, dataclass, class with type hints | not wrapped | the object, field for field |
| `dict[str, float]` | not wrapped | the dict |
| bare `dict` / `list`, content blocks (`Image`, `Audio`), class without type hints | none | `None` (text only) |

In the code, `get_temperature -> int` shows the wrapped case and `get_weather -> WeatherData` shows the plain object.

## Validation

The returned value is checked against the schema before it leaves the server. If a required field is missing, the call fails with a tool error (`is_error=True`) instead of returning a half-empty object.

### When a number may be undefined: `float | None`

JSON has no way to write `nan` (not a number) or `inf` (infinity). When the SDK builds `structured_content`, it sends them as `null`. The SDK does not stop you from doing this.

The trouble is the schema. A plain `-> float` publishes `{"result": {"type": "number"}}`, and `null` is not a number. A client that checks the reply against the schema rejects it: this SDK's `Client` raises a `RuntimeError`, so the caller sees a failure even though your tool ran fine.

The fix is to say in the return type that "no value" is allowed:

```python
HUMIDITY = {"London": 0.83, "Reykjavik": math.nan}   # Reykjavik's sensor is broken


@mcp.tool()
def get_humidity(city: str) -> float | None:
    """Relative humidity in a city, if its sensor is working."""
    return HUMIDITY[city]
```

`float | None` is a union, so it is wrapped like any other union, and the schema allows both:

```json
{
  "properties": {"result": {"anyOf": [{"type": "number"}, {"type": "null"}]}},
  "required": ["result"],
  "type": "object"
}
```

| Call | `structured_content` | Passes the client's check? |
| --- | --- | --- |
| `get_humidity("London")` | `{"result": 0.83}` | yes |
| `get_humidity("Reykjavik")` (nan) | `{"result": None}` | yes, because `null` is allowed |
| same call if the type were `-> float` | `{"result": None}` | no, `null` is not a number |

Rule of thumb: if a number can be missing, broken or not computable, put `| None` in the return type, so the schema tells the truth.

## Opting out

`@mcp.tool(structured_output=False)` makes a tool text-only: no schema, no `structured_content`.
`structured_output=True` does the opposite: a return type that cannot give a schema raises an error at import time.

## Try it

```bash
uv run mcp dev src/mcp_practice/structured_output_server.py
```

In the Inspector, open the Tools tab and look at both tools. Compare the output schema of `get_temperature` (has `result`) with `get_weather` (no `result`), then run each one.
