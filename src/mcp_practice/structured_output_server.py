"""Structured output practice. See STRUCTURED_OUTPUT_README.md in this folder.

Run: uv run mcp dev src/mcp_practice/structured_output_server.py
"""
import math

from pydantic import BaseModel, Field

from mcp.server import MCPServer

mcp = MCPServer("Weather")

READINGS = {"London": 17, "Cairo": 34, "Reykjavik": 4}
HUMIDITY = {"London": 0.83, "Reykjavik": math.nan}      # Reykjavik's sensor is broken


# The one class: its fields become the tool's output schema.
class WeatherData(BaseModel):
    temperature: float = Field(description="Degrees Celsius.")
    humidity: float = Field(description="Relative humidity, 0 to 1.")
    conditions: str


@mcp.tool()
def get_temperature(city: str) -> int:
    """Current temperature in a city, in whole degrees Celsius."""
    # -> int is not a JSON object, so the SDK wraps the schema and the value as {"result": ...}
    return READINGS[city]


@mcp.tool()
def get_weather(city: str) -> WeatherData:
    """Current weather for a city."""
    # -> WeatherData is already an object, so there is no wrapper: the fields are the result
    return WeatherData(temperature=float(READINGS[city]), humidity=0.83, conditions="Overcast")


@mcp.tool()
def get_humidity(city: str) -> float | None:
    """Relative humidity in a city, if its sensor is working."""
    # float | None is a union, so it is wrapped as {"result": ...}. The "| None" is what lets
    # an undefined value (nan) travel as null instead of breaking the client's schema check.
    return HUMIDITY[city]
