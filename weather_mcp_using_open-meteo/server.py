"""
Weather MCP Server
==================
A Model Context Protocol (MCP) server that provides real-time weather data
using the free Open-Meteo API — no API key required!

Tools exposed:
  - get_weather(city)             : Current weather conditions
  - get_forecast(city, days=5)    : Multi-day weather forecast

Usage:
  python server.py

Author: YouTube Tutorial Demo
"""

import asyncio
import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

# ─── Server Initialization ────────────────────────────────────────────────────

server = Server("weather-server")

# Open-Meteo API endpoints (free, open source, no API key needed)
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL   = "https://api.open-meteo.com/v1/forecast"

# Weather code descriptions (WMO standard codes)
WEATHER_CODES = {
    0: "Clear sky ☀️",
    1: "Mainly clear 🌤️", 2: "Partly cloudy ⛅", 3: "Overcast ☁️",
    45: "Foggy 🌫️", 48: "Icy fog 🌫️",
    51: "Light drizzle 🌦️", 53: "Moderate drizzle 🌦️", 55: "Dense drizzle 🌧️",
    61: "Slight rain 🌧️", 63: "Moderate rain 🌧️", 65: "Heavy rain 🌧️",
    71: "Slight snow 🌨️", 73: "Moderate snow 🌨️", 75: "Heavy snow ❄️",
    80: "Slight showers 🌦️", 81: "Moderate showers 🌧️", 82: "Violent showers ⛈️",
    95: "Thunderstorm ⛈️", 96: "Thunderstorm with hail ⛈️", 99: "Heavy thunderstorm ⛈️",
}

# ─── Helper Functions ─────────────────────────────────────────────────────────

async def geocode(city: str) -> dict | None:
    """Convert a city name to geographic coordinates via geocoding API."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            GEOCODING_URL,
            params={"name": city, "count": 1, "language": "en"}
        )
        response.raise_for_status()
        results = response.json().get("results")
        return results[0] if results else None


def describe_weather(code: int) -> str:
    """Return a human-readable description for a WMO weather code."""
    return WEATHER_CODES.get(code, f"Unknown conditions (code {code})")


# ─── Tool Definitions ─────────────────────────────────────────────────────────

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    """Declare all tools this MCP server provides to Claude."""
    return [
        types.Tool(
            name="get_weather",
            description=(
                "Get current real-time weather conditions for any city worldwide. "
                "Returns temperature, humidity, wind speed, and a weather description."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name (e.g., 'London', 'Tokyo', 'New York', 'Sydney')"
                    }
                },
                "required": ["city"]
            }
        ),
        types.Tool(
            name="get_forecast",
            description=(
                "Get a multi-day weather forecast for any city worldwide. "
                "Returns daily max/min temperatures and weather conditions."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name (e.g., 'Paris', 'Berlin', 'Mumbai')"
                    },
                    "days": {
                        "type": "integer",
                        "description": "Number of days to forecast (1–7). Defaults to 5.",
                        "default": 5,
                        "minimum": 1,
                        "maximum": 7
                    }
                },
                "required": ["city"]
            }
        )
    ]


# ─── Tool Implementation ──────────────────────────────────────────────────────

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Route tool calls from Claude to the appropriate handler."""

    if name == "get_weather":
        return await handle_get_weather(arguments)
    elif name == "get_forecast":
        return await handle_get_forecast(arguments)
    else:
        return [types.TextContent(type="text", text=f"Unknown tool: {name}")]


async def handle_get_weather(arguments: dict) -> list[types.TextContent]:
    """Fetch and format current weather for a city."""
    city = arguments.get("city", "").strip()
    if not city:
        return [types.TextContent(type="text", text="Error: city name is required.")]

    # Step 1: Geocode the city name
    location = await geocode(city)
    if not location:
        return [types.TextContent(
            type="text",
            text=f"Could not find city '{city}'. Try a larger nearby city or check the spelling."
        )]

    city_name    = location.get("name", city)
    country_code = location.get("country_code", "")
    latitude     = location["latitude"]
    longitude    = location["longitude"]

    # Step 2: Fetch current weather
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            WEATHER_URL,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": [
                    "temperature_2m",
                    "apparent_temperature",
                    "relative_humidity_2m",
                    "wind_speed_10m",
                    "weather_code",
                    "precipitation"
                ],
                "temperature_unit": "celsius",
                "wind_speed_unit": "kmh",
                "timezone": "auto"
            }
        )
        response.raise_for_status()
        data    = response.json()
        current = data["current"]

    # Step 3: Format the response
    weather_desc = describe_weather(current.get("weather_code", 0))
    result = (
        f"Weather in {city_name}, {country_code}\n"
        f"{'─' * 35}\n"
        f"Condition   : {weather_desc}\n"
        f"Temperature : {current['temperature_2m']}°C "
        f"(feels like {current['apparent_temperature']}°C)\n"
        f"Humidity    : {current['relative_humidity_2m']}%\n"
        f"Wind Speed  : {current['wind_speed_10m']} km/h\n"
        f"Precipitation: {current.get('precipitation', 0)} mm"
    )
    return [types.TextContent(type="text", text=result)]


async def handle_get_forecast(arguments: dict) -> list[types.TextContent]:
    """Fetch and format a multi-day weather forecast."""
    city = arguments.get("city", "").strip()
    days = min(max(int(arguments.get("days", 5)), 1), 7)

    if not city:
        return [types.TextContent(type="text", text="Error: city name is required.")]

    location = await geocode(city)
    if not location:
        return [types.TextContent(
            type="text",
            text=f"Could not find city '{city}'."
        )]

    city_name    = location.get("name", city)
    country_code = location.get("country_code", "")

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            WEATHER_URL,
            params={
                "latitude":  location["latitude"],
                "longitude": location["longitude"],
                "daily": [
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "weather_code",
                    "precipitation_sum",
                    "wind_speed_10m_max"
                ],
                "temperature_unit": "celsius",
                "wind_speed_unit":  "kmh",
                "forecast_days":    days,
                "timezone":         "auto"
            }
        )
        response.raise_for_status()
        daily = response.json()["daily"]

    lines = [
        f"{days}-Day Forecast for {city_name}, {country_code}",
        "─" * 45
    ]
    for i in range(days):
        date        = daily["time"][i]
        temp_max    = daily["temperature_2m_max"][i]
        temp_min    = daily["temperature_2m_min"][i]
        code        = daily["weather_code"][i]
        precip      = daily["precipitation_sum"][i]
        wind        = daily["wind_speed_10m_max"][i]
        description = describe_weather(code)

        lines.append(
            f"\n{date}  {description}\n"
            f"  Temp   : {temp_min}°C – {temp_max}°C\n"
            f"  Rain   : {precip} mm  |  Wind: {wind} km/h"
        )

    return [types.TextContent(type="text", text="\n".join(lines))]


# ─── Entry Point ──────────────────────────────────────────────────────────────

async def main():
    """Start the MCP server using stdio transport."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
