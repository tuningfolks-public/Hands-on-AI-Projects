# AI Agent with Tool Use

An autonomous agent that uses Claude's native tool-calling to answer multi-step questions.
The agent iterates — searching Wikipedia, fetching URLs, or computing math — until it has enough information to answer.

```bash
pip install -r requirements.txt
python main.py
```

## Tools available
| Tool | Description |
|------|-------------|
| `wikipedia_search` | Searches Wikipedia and returns article intro |
| `fetch_url` | Fetches and reads a URL (plain text, first 2000 chars) |
| `calculator` | Evaluates Python-style math expressions |

## How it works
1. User asks a question
2. Claude decides which tool(s) to call
3. Results are fed back to Claude
4. Agent loops (max 8 iterations) until `stop_reason == "end_turn"`
