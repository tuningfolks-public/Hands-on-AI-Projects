import os, json
import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from tools import wikipedia_search, fetch_url, calculator

console = Console()
client  = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

TOOLS = [
    {
        "name": "wikipedia_search",
        "description": "Search Wikipedia for factual information on a topic. Returns the article introduction.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Search query"}},
            "required": ["query"],
        },
    },
    {
        "name": "fetch_url",
        "description": "Fetch and read the plain-text content of a URL (first 2000 characters).",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "The URL to fetch"}},
            "required": ["url"],
        },
    },
    {
        "name": "calculator",
        "description": "Evaluate a mathematical expression and return the numeric result.",
        "input_schema": {
            "type": "object",
            "properties": {"expression": {"type": "string", "description": "A Python-style math expression, e.g. '2 ** 10 + 3 * 4'"}},
            "required": ["expression"],
        },
    },
]

TOOL_FN = {
    "wikipedia_search": wikipedia_search,
    "fetch_url": fetch_url,
    "calculator": calculator,
}

MAX_ITERS = 8


def run_agent(question: str) -> str:
    messages = [{"role": "user", "content": question}]
    console.print(f"\n[bold cyan]Question:[/bold cyan] {question}\n")

    for iteration in range(1, MAX_ITERS + 1):
        console.print(Rule(f"[dim]Agent turn {iteration}[/dim]"))
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            tools=TOOLS,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            final = next(
                (b.text for b in response.content if hasattr(b, "text")), ""
            ).strip()
            console.print(f"\n[bold green]Final Answer:[/bold green]\n{final}\n")
            return final

        tool_uses = [b for b in response.content if b.type == "tool_use"]
        if not tool_uses:
            text = next((b.text for b in response.content if hasattr(b, "text")), "")
            console.print(f"\n[bold green]Final Answer:[/bold green]\n{text.strip()}\n")
            return text.strip()

        # Append assistant message
        messages.append({"role": "assistant", "content": response.content})

        # Execute tools
        tool_results = []
        for tu in tool_uses:
            console.print(f"[yellow]Tool:[/yellow] {tu.name}({json.dumps(tu.input)})")
            result = TOOL_FN[tu.name](**tu.input)
            console.print(f"[dim]Result:[/dim] {result[:200]}{'…' if len(result) > 200 else ''}")
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tu.id,
                "content": result,
            })

        messages.append({"role": "user", "content": tool_results})

    return "Agent reached maximum iterations without a final answer."


def main():
    console.print(Panel("[bold cyan]AI Agent with Tool Use[/bold cyan]\nType a question (or 'quit' to exit).\nThe agent has Wikipedia search, URL fetch, and calculator tools.", expand=False))

    sample_questions = [
        "What is the population of Japan and how many times larger is it than Australia's?",
        "Who invented the Transformer neural network architecture?",
        "What is 2 to the power of 32?",
    ]
    console.print("\n[dim]Sample questions:[/dim]")
    for i, q in enumerate(sample_questions, 1):
        console.print(f"  [dim]{i}. {q}[/dim]")
    console.print()

    while True:
        try:
            question = console.input("[bold]Q:[/bold] ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not question or question.lower() in ("quit", "exit", "q"):
            break
        run_agent(question)


if __name__ == "__main__":
    main()
