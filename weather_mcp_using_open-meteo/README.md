# Weather MCP Server — Demo Project

A custom **Model Context Protocol (MCP)** server that gives Claude real-time weather access using the free [Open-Meteo API](https://open-meteo.com/) — **no API key required**.

## Tools Provided

| Tool | Description |
|------|-------------|
| `get_weather(city)` | Current conditions: temp, humidity, wind, weather description |
| `get_forecast(city, days=5)` | Multi-day daily forecast (1–7 days) |

---

## Prerequisites

- Python 3.10 or higher
- Claude Desktop (free download from [claude.ai](https://claude.ai))

---

## Installation

### Option A — pip

```bash
# Clone / download this folder, then:
cd weather-mcp
pip install -r requirements.txt
```

### Option B — uv (recommended, much faster)

```bash
pip install uv          # install uv once
cd weather-mcp
uv init                 # creates pyproject.toml
uv add mcp httpx        # installs dependencies
```

---

## Test the Server Locally

```bash
# Verify the server starts without errors:
python server.py
# You should see it waiting for JSON-RPC input on stdin.
# Press Ctrl+C to stop.
```

---

## Connect to Claude Desktop

1. Open (or create) your Claude Desktop config file:
   - **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
   - **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

2. Add this to the config (replace the path):

```json
{
  "mcpServers": {
    "weather": {
      "command": "python",
      "args": ["/ABSOLUTE/PATH/TO/weather-mcp/server.py"]
    }
  }
}
```

   Or with **uv**:
```json
{
  "mcpServers": {
    "weather": {
      "command": "uv",
      "args": ["--directory", "/ABSOLUTE/PATH/TO/weather-mcp", "run", "server.py"]
    }
  }
}
```

3. **Restart Claude Desktop completely** (quit from menu bar, reopen).

4. Look for the 🔌 plug icon in the Claude chat toolbar — that means MCP is connected!

---

## Example Claude Prompts

```
What's the weather like in London right now?

Give me a 7-day forecast for Tokyo. Should I bring an umbrella?

Compare the weather in New York and Paris this week.

What are the top 5 cities with the best weather today?
```

---

## Project Structure

```
weather-mcp/
├── server.py           ← Main MCP server (all logic here)
├── requirements.txt    ← Python dependencies
├── claude_config.json  ← Example Claude Desktop configuration
└── README.md           ← This file
```

---

## How It Works

```
Claude Desktop
    │
    │  (JSON-RPC over stdio)
    ▼
server.py  ←──── list_tools() tells Claude what's available
    │       ←──── call_tool()  handles Claude's tool requests
    │
    ▼
Open-Meteo API  (geocoding + weather data)
    │
    ▼
Response returned to Claude → Claude answers naturally
```

---

## Extending This Server

Want to add more tools? Add another `types.Tool` to `list_tools()` and handle it in `call_tool()`:

```python
# Example: add an air quality tool
types.Tool(
    name="get_air_quality",
    description="Get current air quality index for a city",
    inputSchema={
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "City name"}
        },
        "required": ["city"]
    }
)
```

---

## Debugging Tips

- **Never use `print()`** — it breaks the stdio MCP protocol. Use file-based logging:
  ```python
  import logging
  logging.basicConfig(filename="mcp-debug.log", level=logging.DEBUG)
  ```
- Check Claude Desktop logs: `~/Library/Logs/Claude/` (macOS)
- Verify your path is **absolute**, not relative
- Always restart Claude Desktop after config changes
