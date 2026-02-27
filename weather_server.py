"""
MCP Weather Server — Demo from "What is MCP?" YouTube Video
============================================================
A minimal MCP server that exposes a `get_weather` tool.
The AI (Claude, VS Code Copilot, Cursor, etc.) can call this tool
to retrieve weather data for any city.

In this demo, weather data is simulated. For a real implementation,
swap the simulated response with a call to OpenWeatherMap or similar.

Setup:
    pip install mcp
    python weather_server.py

Then configure your MCP host (e.g., Claude Desktop) to use this server.
"""

import asyncio
import json
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

# ── 1. Create the MCP Server ─────────────────────────────────────────────────
app = Server("weather-server")

# Simulated weather data (replace with a real API call in production)
WEATHER_DATA = {
    "london":   {"temp": 12, "condition": "Overcast",     "humidity": 78, "wind": "15 km/h NW"},
    "new york": {"temp": 8,  "condition": "Partly Cloudy","humidity": 60, "wind": "22 km/h W"},
    "tokyo":    {"temp": 18, "condition": "Clear",         "humidity": 55, "wind": "10 km/h NE"},
    "sydney":   {"temp": 26, "condition": "Sunny",         "humidity": 45, "wind": "18 km/h E"},
    "paris":    {"temp": 10, "condition": "Light Rain",    "humidity": 85, "wind": "12 km/h SW"},
}


# ── 2. Declare available tools ────────────────────────────────────────────────
@app.list_tools()
async def list_tools() -> list[types.Tool]:
    """Tell the MCP host which tools this server provides."""
    return [
        types.Tool(
            name="get_weather",
            description=(
                "Get the current weather conditions for a specified city. "
                "Returns temperature, condition, humidity, and wind speed."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "The name of the city (e.g., 'London', 'Tokyo')"
                    }
                },
                "required": ["city"]
            }
        ),
        types.Tool(
            name="list_cities",
            description="List all cities that have available weather data.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]


# ── 3. Implement tool logic ───────────────────────────────────────────────────
@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Execute the requested tool and return the result to the AI."""

    if name == "get_weather":
        city = arguments.get("city", "").strip().lower()
        data = WEATHER_DATA.get(city)

        if data:
            result = (
                f"🌍 Weather in {city.title()}:\n"
                f"🌡️  Temperature: {data['temp']}°C\n"
                f"☁️  Condition:   {data['condition']}\n"
                f"💧 Humidity:    {data['humidity']}%\n"
                f"💨 Wind:        {data['wind']}"
            )
        else:
            available = ", ".join(c.title() for c in WEATHER_DATA)
            result = (
                f"❌ No data for '{city.title()}'. "
                f"Available cities: {available}."
            )

        return [types.TextContent(type="text", text=result)]

    elif name == "list_cities":
        cities = "\n".join(f"• {c.title()}" for c in WEATHER_DATA)
        return [types.TextContent(
            type="text",
            text=f"Available cities with weather data:\n{cities}"
        )]

    else:
        return [types.TextContent(
            type="text",
            text=f"❌ Unknown tool: '{name}'"
        )]


# ── 4. Run the server ─────────────────────────────────────────────────────────
async def main():
    """Start the MCP server using stdio transport."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
