"""
MCP Server — Live Data Tools
Exposes weather, exchange rates, and a news headline tool via the Model Context Protocol.
Run: python server.py
Then connect via any MCP-compatible client (Claude Desktop, mcp CLI, etc.)
"""
import json
from datetime import datetime, timezone
import requests
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

app = Server("live-data-server")

# ── Tool definitions ───────────────────────────────────────────────────────────

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_weather",
            description="Get current weather conditions for any city using the Open-Meteo API (free, no key required). Returns temperature, wind speed, and condition code.",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name, e.g. 'London' or 'Tokyo'"},
                },
                "required": ["city"],
            },
        ),
        Tool(
            name="get_exchange_rate",
            description="Get the current exchange rate between two currencies using the open.er-api.com free tier.",
            inputSchema={
                "type": "object",
                "properties": {
                    "base":   {"type": "string", "description": "Base currency code, e.g. 'USD'"},
                    "target": {"type": "string", "description": "Target currency code, e.g. 'EUR'"},
                },
                "required": ["base", "target"],
            },
        ),
        Tool(
            name="get_current_time",
            description="Return the current UTC date and time.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        Tool(
            name="get_ai_news_headlines",
            description="Fetch the latest AI news headlines from Anthropic's news RSS feed.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "Number of headlines to return (1–10, default 5)", "default": 5},
                },
                "required": [],
            },
        ),
    ]


# ── Tool implementations ───────────────────────────────────────────────────────

def _geocode(city: str) -> tuple[float, float]:
    """Resolve city name to lat/lon using Open-Meteo's geocoding API."""
    r = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1, "language": "en", "format": "json"},
        timeout=8,
    )
    r.raise_for_status()
    results = r.json().get("results", [])
    if not results:
        raise ValueError(f"City not found: {city}")
    return results[0]["latitude"], results[0]["longitude"]


WMO_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 51: "Light drizzle", 53: "Moderate drizzle", 61: "Slight rain",
    63: "Moderate rain", 65: "Heavy rain", 71: "Slight snow", 73: "Moderate snow",
    80: "Slight showers", 81: "Moderate showers", 95: "Thunderstorm",
}


def tool_get_weather(city: str) -> str:
    lat, lon = _geocode(city)
    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude":  lat, "longitude": lon,
            "current":   "temperature_2m,wind_speed_10m,weather_code",
            "temperature_unit": "celsius",
        },
        timeout=8,
    )
    r.raise_for_status()
    cur = r.json()["current"]
    code = cur.get("weather_code", 0)
    cond = WMO_CODES.get(code, f"WMO code {code}")
    return (
        f"Weather in {city}:\n"
        f"  Condition:   {cond}\n"
        f"  Temperature: {cur['temperature_2m']}°C\n"
        f"  Wind speed:  {cur['wind_speed_10m']} km/h\n"
        f"  As of:       {cur['time']} UTC"
    )


def tool_get_exchange_rate(base: str, target: str) -> str:
    r = requests.get(f"https://open.er-api.com/v6/latest/{base.upper()}", timeout=8)
    r.raise_for_status()
    data = r.json()
    rate = data.get("rates", {}).get(target.upper())
    if rate is None:
        return f"Currency '{target}' not found in response."
    return (
        f"Exchange rate:\n"
        f"  1 {base.upper()} = {rate:.4f} {target.upper()}\n"
        f"  Updated: {data.get('time_last_update_utc', 'unknown')}"
    )


def tool_get_current_time() -> str:
    now = datetime.now(timezone.utc)
    return f"Current UTC time: {now.strftime('%Y-%m-%d %H:%M:%S')} UTC"


def tool_get_ai_news_headlines(limit: int = 5) -> str:
    import xml.etree.ElementTree as ET
    limit = max(1, min(limit, 10))
    r = requests.get("https://www.anthropic.com/news/rss", timeout=10,
                     headers={"User-Agent": "MCP-live-data-server/1.0"})
    r.raise_for_status()
    root = ET.fromstring(r.content)
    items = root.findall(".//item")[:limit]
    lines = [f"Latest Anthropic news ({len(items)} headlines):\n"]
    for i, item in enumerate(items, 1):
        title = item.findtext("title", "").strip()
        link  = item.findtext("link", "").strip()
        lines.append(f"{i}. {title}\n   {link}")
    return "\n".join(lines)


# ── Dispatcher ─────────────────────────────────────────────────────────────────

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    try:
        if name == "get_weather":
            result = tool_get_weather(arguments["city"])
        elif name == "get_exchange_rate":
            result = tool_get_exchange_rate(arguments["base"], arguments["target"])
        elif name == "get_current_time":
            result = tool_get_current_time()
        elif name == "get_ai_news_headlines":
            result = tool_get_ai_news_headlines(arguments.get("limit", 5))
        else:
            result = f"Unknown tool: {name}"
    except Exception as e:
        result = f"Error calling {name}: {e}"

    return [TextContent(type="text", text=result)]


# ── Entry point ────────────────────────────────────────────────────────────────

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
