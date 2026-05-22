# MCP Server — Live Data

A Model Context Protocol (MCP) server that gives Claude (or any MCP client) real-time access to live data: weather, exchange rates, current time, and AI news headlines.

All data sources are **free and require no API keys**.

```bash
pip install -r requirements.txt
python server.py   # starts stdio MCP server
```

## Tools exposed
| Tool | Description | Data source |
|------|-------------|-------------|
| `get_weather` | Current weather for any city | Open-Meteo (free) |
| `get_exchange_rate` | Live FX rate between two currencies | open.er-api.com (free) |
| `get_current_time` | Current UTC datetime | System clock |
| `get_ai_news_headlines` | Latest Anthropic news | anthropic.com RSS |

## Connecting to Claude Desktop
Add to your `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "live-data": {
      "command": "python",
      "args": ["/path/to/10-mcp-server-live-data/server.py"]
    }
  }
}
```

## Testing with mcp CLI
```bash
pip install 'mcp[cli]'
mcp dev server.py
```
